    namespace
    {
        struct SurfaceWeight { unsigned tag{}; float amount{}; V position{}; };
        struct SurfaceVertex { V bind; SurfaceWeight weights[4]; };
        struct SurfaceFace { unsigned vertex[3]; int neighbor[3]; };
        constexpr unsigned MaxSurfaceTags = 32;
        struct Mesh
        {
            std::vector<SurfaceVertex> verts;
            std::vector<SurfaceFace> faces;
        };

        struct SurfaceData
        {
            std::array<std::array<char, 32>, MaxSurfaceTags> tags{};
            std::array<Mesh, 3> meshes;
            bool valid{};
        };

        SurfaceData LoadSurfaceData()
        {
            SurfaceData data;
            if (!BrutalAssets::Ready()) return data;
            std::ifstream input(BrutalAssets::Payload("character-decals.bin"), std::ios::binary);
            const auto read = [&](auto& value) {
                return bool(input.read(reinterpret_cast<char*>(&value), sizeof(value)));
            };
            std::array<char, 4> magic{};
            uint32_t version{}, tagCount{};
            if (!read(magic) || magic != std::array{'C', 'B', 'D', '1'} ||
                !read(version) || version != 1 || !read(tagCount) || !tagCount || tagCount > MaxSurfaceTags)
                return {};
            for (unsigned i = 0; i < tagCount; ++i)
                if (!read(data.tags[i]) || data.tags[i][0] == 0 || data.tags[i].back() != 0) return {};
            static_assert(sizeof(SurfaceVertex) == 92 && sizeof(SurfaceFace) == 24);
            for (unsigned i = 0; i < data.meshes.size(); ++i)
            {
                uint32_t lod{}, vertices{}, faces{};
                if (!read(lod) || lod != i + 2 || !read(vertices) || !read(faces) ||
                    !vertices || vertices > 4096 || !faces || faces > 8192) return {};
                auto& mesh = data.meshes[i];
                mesh.verts.resize(vertices);
                mesh.faces.resize(faces);
                for (auto& vertex : mesh.verts)
                {
                    if (!read(vertex) || !Finite(vertex.bind)) return {};
                    for (const auto& weight : vertex.weights)
                        if (weight.tag >= tagCount || !Finite(weight.position) ||
                            !std::isfinite(weight.amount) || weight.amount < 0.f || weight.amount > 1.f)
                            return {};
                }
                for (auto& face : mesh.faces)
                {
                    if (!read(face)) return {};
                    for (const auto vertex : face.vertex) if (vertex >= vertices) return {};
                    for (const auto neighbor : face.neighbor)
                        if (neighbor < -1 || neighbor >= int(faces)) return {};
                }
            }
            data.valid = input.peek() == std::char_traits<char>::eof();
            return data;
        }

        const SurfaceData& LocalSurfaces()
        {
            static const auto data = LoadSurfaceData();
            return data;
        }

        struct Corner { unsigned face; V bary; float u,v; };
        using Patch = std::vector<Corner>;
        struct Sticker
        {
            Hit hit;
            uint32_t tree{};
            Clock::time_point created;
            float size{}, angle{};
            unsigned layer{};
            bool pending{true}, diagnostic{}, rigid{};
            Wound fallback{};
            std::array<Patch,3> patches;
        };
        struct Draw { uint32_t handle{}, tick{}; unsigned lod{}; };

        std::mutex surfaceMutex, drawsMutex, outputMutex;
        std::vector<Sticker> surfaceStickers;
        std::array<Draw,SurfaceDecalLimits::Stickers> draws{};
        std::vector<Blood::WorldVertex> frameOutput;
        std::vector<int> frameEnds;
        std::atomic<bool> hasSurfaceOwners{};

        uint32_t SurfaceTag(PPCContext& ctx, uint8_t* base, unsigned index)
        {
            static uint32_t tags[MaxSurfaceTags]{};
            auto& tag = tags[index];
            if (tag) return tag;
            const auto buffer = Scratch();
            const auto intern = Guest::Lookup(InternString);
            if (!buffer || !intern) return 0;
            const auto text = buffer + 0xF100;
            const auto name = LocalSurfaces().tags[index].data();
            memcpy(base + text, name, strlen(name) + 1);
            auto call = ctx;
            call.r1.u32 = buffer + 0xE000;
            call.lr = 0;
            call.r3.u32 = text;
            intern(call,base);
            return tag = call.r3.u32;
        }

        struct Rig
        {
            Pose poses[MaxSurfaceTags]{};
            bool ready[MaxSurfaceTags]{};
        };

        bool SkinVertices(PPCContext& ctx, uint8_t* base, uint32_t entity,
                          const Mesh& mesh, std::vector<V>& skinned)
        {
            Rig rig;
            skinned.assign(mesh.verts.size(), V{});
            for (size_t i = 0; i < mesh.verts.size(); ++i)
            {
                for (const auto& weight : mesh.verts[i].weights)
                {
                    if (!weight.amount) continue;
                    auto& pose = rig.poses[weight.tag];
                    if (!rig.ready[weight.tag])
                    {
                        if (!ReadPose(ctx,base,entity,SurfaceTag(ctx,base,weight.tag),pose))
                            return false;
                        rig.ready[weight.tag] = true;
                    }
                    skinned[i] = skinned[i] +
                        (pose.origin + pose.WorldVector(weight.position)) * weight.amount;
                }
                if (!Finite(skinned[i])) return false;
            }
            return true;
        }

        template<typename Get>
        V Interpolate(const SurfaceFace& f, V bary, Get get)
        {
            return get(f.vertex[0])*bary.x + get(f.vertex[1])*bary.y + get(f.vertex[2])*bary.z;
        }

        // Closest point on a triangle, including its edges and vertices.
        V ClosestBary(V p, V a, V b, V c)
        {
            const V ab=b-a, ac=c-a, ap=p-a, bp=p-b, cp=p-c;
            const float d1=Dot(ab,ap), d2=Dot(ac,ap), d3=Dot(ab,bp), d4=Dot(ac,bp);
            if (d1<=0 && d2<=0) return {1,0,0};
            if (d3>=0 && d4<=d3) return {0,1,0};
            const float vc=d1*d4-d3*d2;
            if (vc<=0 && d1>=0 && d3<=0)
            {
                const float v=d1/(d1-d3);
                return {1-v,v,0};
            }
            const float d5=Dot(ab,cp), d6=Dot(ac,cp);
            if (d6>=0 && d5<=d6) return {0,0,1};
            const float vb=d5*d2-d1*d6;
            if (vb<=0 && d2>=0 && d6<=0)
            {
                const float w=d2/(d2-d6);
                return {1-w,0,w};
            }
            const float va=d3*d6-d5*d4;
            if (va<=0 && d4-d3>=0 && d5-d6>=0)
            {
                const float w=(d4-d3)/(d4-d3+d5-d6);
                return {0,1-w,w};
            }
            const float v=vb/(va+vb+vc), w=vc/(va+vb+vc);
            return {1-v-w,v,w};
        }

        struct Match { int face{-1}; V bary{}; };
        template<typename Get>
        Match FindFace(const Mesh& mesh, Get get, V point, V normal, float reach)
        {
            Match result;
            float best=reach*reach;
            for (size_t i=0; i<mesh.faces.size(); ++i)
            {
                const auto& f=mesh.faces[i];
                const auto a=get(f.vertex[0]), b=get(f.vertex[1]), c=get(f.vertex[2]);
                const V n=Cross(b-a,c-a);
                if (Dot(n,n)<1e-10f || Dot(Unit(n),normal)<0.2f) continue;
                const auto bary=ClosestBary(point,a,b,c);
                const auto offset=point-Interpolate(f,bary,get);
                const auto distance=Dot(offset,offset);
                if (distance>=best) continue;
                best=distance;
                result={int(i),bary};
            }
            return result;
        }

        struct Projected { V bary; float coord[3]; };
        // At most nine points after clipping a triangle by six planes.
        using Polygon = std::array<Projected,12>;

        unsigned Clip(Polygon& poly, unsigned count, int axis, float bound, float sign)
        {
            if (!count) return 0;
            Polygon out{};
            unsigned used=0;
            auto prev=poly[count-1];
            float dp=sign*(prev.coord[axis]-bound);
            for (unsigned i=0; i<count; ++i)
            {
                auto p=poly[i];
                const float d=sign*(p.coord[axis]-bound);
                if ((d>=0)!=(dp>=0))
                {
                    const float t=dp/(dp-d);
                    auto& q=out[used++];
                    q.bary=prev.bary+(p.bary-prev.bary)*t;
                    for (int j=0;j<3;++j) q.coord[j]=prev.coord[j]+(p.coord[j]-prev.coord[j])*t;
                }
                if (d>=0) out[used++]=p;
                prev=p;
                dp=d;
            }
            poly=out;
            return used;
        }

        Patch Conform(const Mesh& mesh, V anchor, V axis, float half, float angle)
        {
            auto bind=[&](unsigned i){return mesh.verts[i].bind;};
            const auto seed=FindFace(mesh,bind,anchor,axis,3.0f);
            if (seed.face<0) return {};
            const auto center=Interpolate(mesh.faces[seed.face],seed.bary,bind);
            const auto tangent=Unit(Cross(axis,std::abs(axis.z)<.9f ? V{0,0,1}:V{0,1,0}));
            const auto bitangent=Cross(axis,tangent);
            const float c=std::cos(angle), s=std::sin(angle);
            const auto right=tangent*c+bitangent*s, up=bitangent*c-tangent*s;
            const float thickness=std::max(2.0f,half*.45f);
            std::vector<uint8_t> visited(mesh.faces.size());
            std::vector<unsigned> candidates{unsigned(seed.face)};
            visited[seed.face]=1;
            Patch result;
            for (size_t next=0;next<candidates.size();++next)
            {
                const auto i=candidates[next];
                const auto& f=mesh.faces[i];
                const V a=bind(f.vertex[0]), b=bind(f.vertex[1]), c0=bind(f.vertex[2]);
                const V normal=Cross(b-a,c0-a);
                if (Dot(normal,normal)<1e-10f || Dot(Unit(normal),axis)<0.15f) continue;
                Polygon poly{};
                const V points[]{a-center,b-center,c0-center};
                constexpr V coords[]{{1,0,0},{0,1,0},{0,0,1}};
                for (int j=0;j<3;++j) poly[j]={coords[j],{Dot(points[j],right),Dot(points[j],up),Dot(points[j],axis)}};
                unsigned count=3;
                for (int j=0;j<3&&count>=3;++j)
                {
                    const float limit=j==2?thickness:half;
                    count=Clip(poly,count,j,-limit,1);
                    count=Clip(poly,count,j,limit,-1);
                }
                if (count<3) continue;
                for (int neighbor:f.neighbor)
                {
                    if (neighbor<0 || visited[neighbor]) continue;
                    visited[neighbor]=1;
                    candidates.push_back(unsigned(neighbor));
                }
                for (unsigned j=1;j+1<count;++j)
                {
                    const auto& x=poly[0]; const auto& y=poly[j]; const auto& z=poly[j+1];
                    const float area=(y.coord[0]-x.coord[0])*(z.coord[1]-x.coord[1])-
                                     (y.coord[1]-x.coord[1])*(z.coord[0]-x.coord[0]);
                    if (area<1e-7f) continue;
                    if (result.size()+3>SurfaceDecalLimits::TrianglesPerSticker*3) return {};
                    for (const auto* vertex : {&x,&y,&z})
                        result.push_back({i,vertex->bary, .5f+vertex->coord[0]/(2*half),
                            .5f+vertex->coord[1]/(2*half)});
                }
            }
            return result;
        }

        Draw LookupDraw(uint32_t handle)
        {
            std::lock_guard lock(drawsMutex);
            for (const auto& draw:draws) if (draw.handle==handle) return draw;
            return {};
        }

        void ReconcileDraws()
        {
            // Call with surfaceMutex held. A native draw never takes surfaceMutex.
            std::lock_guard lock(drawsMutex);
            for (auto& draw:draws)
            {
                if (!draw.handle) continue;
                if (std::none_of(surfaceStickers.begin(),surfaceStickers.end(),
                    [&](const Sticker& s){return !s.rigid && s.hit.handle==draw.handle;})) draw={};
            }
            for (const auto& sticker:surfaceStickers)
            {
                if (sticker.rigid) continue;
                if (std::any_of(draws.begin(),draws.end(),
                    [&](const Draw& draw){return draw.handle==sticker.hit.handle;})) continue;
                const auto vacant=std::find_if(draws.begin(),draws.end(),[](const Draw& draw){return !draw.handle;});
                if (vacant!=draws.end()) vacant->handle=sticker.hit.handle;
            }
            hasSurfaceOwners.store(std::any_of(draws.begin(),draws.end(),[](const Draw& draw){return draw.handle!=0;}));
        }
    }

    bool HasSurfaceOwners() { return hasSurfaceOwners.load(); }

    bool SurfaceRequested(uint32_t handle, unsigned role, unsigned lod, unsigned indices)
    {
        constexpr unsigned counts[]{10104,2634,918};
        return handle && role==1 && lod>=2 && lod<=4 &&
            indices==counts[lod-2] && LookupDraw(handle).handle==handle;
    }

    void ReportSurfaceDraw(uint32_t handle, unsigned tick, unsigned lod)
    {
        std::lock_guard lock(drawsMutex);
        for (auto& draw:draws)
            if (draw.handle==handle) { draw={handle,tick,lod}; break; }
    }

    void ClearSurface()
    {
        std::lock_guard state(surfaceMutex);
        surfaceStickers.clear();
        ReconcileDraws();
        std::lock_guard output(outputMutex);
        frameOutput.clear();
        frameEnds.clear();
    }

    void Capture(uint8_t* base, const Hit& hit, bool diagnostic = false)
    {
        const auto config=ReadConfig();
        if (!config.enabled) return;
        const auto living=ResolveOwner(base,hit.handle,hit.model,hit.actor);
        const auto entity=living?living:Resolve(base,hit.handle,hit.model,hit.actor);
        if (!entity) return;
        const auto tree=ReadWord(base,entity+552);
        const auto hp=int32_t(ReadWord(base,entity+776));
        const bool skinned=(inChambois || inPrivateLaison) && LocalSurfaces().valid && (base[entity]==11 || base[entity]==13)
            && Phase2FSupported(base,entity)
            && OwnsTree(base,entity,hit.handle,tree);
        if ((!diagnostic && hp>=hit.health) || (!skinned && hp<=0)) return;
        std::lock_guard lock(surfaceMutex);
        static uint32_t sequence{};
        uint32_t seed=(++sequence ^ hit.handle) * 0x9E3779B9u;
        seed^=seed>>16;
        const auto factor=config.variation ? .8f + float((seed>>8)&255)/255.f*.4f : 1.f;
        const auto size=std::clamp(config.size*factor,.5f,3.f);
        const auto angle=(float(seed&255)/255.f-.5f)*3.14159265f;
        const auto owned=[&](const Sticker& s){return s.hit.handle==hit.handle;};
        if (std::count_if(surfaceStickers.begin(),surfaceStickers.end(),owned)>=config.perCharacter)
            surfaceStickers.erase(std::find_if(surfaceStickers.begin(),surfaceStickers.end(),owned));
        if (surfaceStickers.size()>=size_t(config.total)) surfaceStickers.erase(surfaceStickers.begin());
        auto fallback=MakeWound(hit);
        fallback.localRight=fallback.localRight*size;
        fallback.localUp=fallback.localUp*size;
        surfaceStickers.push_back({hit,tree,Clock::now(),size,angle,
            seed % BloodMask::Layers,skinned,diagnostic,!skinned,fallback,{}});
        if (!skinned) BloodDiag::Log("character decal fallback h=%08X size=%.3f",hit.handle,size);
        ReconcileDraws();
        BloodDiag::Log("surface hit queued tick=%u h=%08X size=%.3f source=%s",poseTick,hit.handle,size,
                       diagnostic?"lab":"native");
    }

    void UpdateSurface(PPCContext& ctx, uint8_t* base)
    {
        const auto config=ReadConfig();
        static bool wasEnabled=false;
        if (!config.enabled)
        {
            if (wasEnabled) ClearSurface();
            wasEnabled=false;
            return;
        }
        wasEnabled=true;
        std::lock_guard lock(surfaceMutex);
        const auto now=Clock::now();
        for (auto& s:surfaceStickers)
        {
            if (!s.pending || s.diagnostic || now-s.created<std::chrono::seconds(2)) continue;
            const auto e=ResolveOwner(base,s.hit.handle,s.hit.model,s.hit.actor);
            if (!e || int32_t(ReadWord(base,e+776))<=0) continue;
            s.rigid=true;
            s.pending=false;
            BloodDiag::Log("character decal fallback h=%08X reason=no-surface",s.hit.handle);
        }
        while (surfaceStickers.size()>size_t(config.total)) surfaceStickers.erase(surfaceStickers.begin());
        std::erase_if(surfaceStickers,[&](const Sticker& s){
            const auto entity=s.rigid?ResolveOwner(base,s.hit.handle,s.hit.model,s.hit.actor):
                Resolve(base,s.hit.handle,s.hit.model,s.hit.actor);
            const auto age=now-s.created;
            const bool valid=entity && (s.rigid ? int32_t(ReadWord(base,entity+776))>0 :
                OwnsTree(base,entity,s.hit.handle,s.tree));
            const char* reason= !valid ? "owner" :
                config.seconds && age>=std::chrono::seconds(config.seconds) ? "lifetime" :
                s.pending && age>=std::chrono::seconds(2) ? "no-surface" : nullptr;
            if (reason) BloodDiag::Log("surface sticker release h=%08X reason=%s",s.hit.handle,reason);
            return reason!=nullptr;
        });
        for (size_t i=surfaceStickers.size();i>0;)
        {
            --i;
            const auto handle=surfaceStickers[i].hit.handle;
            if (std::count_if(surfaceStickers.begin()+i,surfaceStickers.end(),
                [handle](const Sticker& s){return s.hit.handle==handle;})>config.perCharacter)
                surfaceStickers.erase(surfaceStickers.begin()+i);
        }
        ReconcileDraws();
        struct Sample { uint32_t handle; unsigned lod; std::vector<V> points; bool valid; };
        std::vector<Sample> samples;
        static thread_local std::vector<Blood::WorldVertex> output;
        static thread_local std::vector<int> ends;
        output.clear();
        ends.clear();
        struct RigidSample { uint32_t entity, tag; Pose pose; bool valid; };
        std::vector<RigidSample> rigidSamples;
        for (auto& decal:surfaceStickers)
        {
            const unsigned alpha=config.seconds ? unsigned(235*std::clamp(
                float(config.seconds)-std::chrono::duration<float>(now-decal.created).count(),0.f,1.f)) : 235;
            if (decal.rigid)
            {
                const auto e=ResolveOwner(base,decal.hit.handle,decal.hit.model,decal.hit.actor);
                if (!e) continue;
                auto sample=std::find_if(rigidSamples.begin(),rigidSamples.end(),
                    [&](const RigidSample& item){return item.entity==e && item.tag==decal.hit.tag;});
                if (sample==rigidSamples.end())
                {
                    Pose pose;
                    const bool valid=ReadPose(ctx,base,e,decal.hit.tag,pose);
                    rigidSamples.push_back({e,decal.hit.tag,pose,valid});
                    sample=std::prev(rigidSamples.end());
                }
                if (!sample->valid) continue;
                const auto& pose=sample->pose;
                const auto& w=decal.fallback;
                const V p=pose.origin+pose.WorldVector(w.point), u=pose.WorldVector(w.localRight),
                        v=pose.WorldVector(w.localUp);
                const V points[]{p-u-v,p+u-v,p+u+v,p-u+v};
                constexpr unsigned uv[]{0,255,65535,255<<8};
                for (const int j:{0,1,2,0,2,3})
                    output.push_back({points[j].x,points[j].y,points[j].z,(alpha<<24)|0x0C155Bu,
                        ((BloodMask::WoundLayer+1u)<<16)|uv[j]});
                ends.push_back(int(output.size()));
                continue;
            }
            const auto draw=LookupDraw(decal.hit.handle);
            if (draw.lod<2 || draw.lod>4 || poseTick-draw.tick>12) continue;
            const auto entity=Resolve(base,decal.hit.handle,decal.hit.model,decal.hit.actor);
            if (!entity) continue;
            auto sample=std::find_if(samples.begin(),samples.end(),
                [&](const Sample& item){return item.handle==decal.hit.handle && item.lod==draw.lod;});
            const auto& mesh=LocalSurfaces().meshes[draw.lod-2];
            if (sample==samples.end())
            {
                samples.push_back({decal.hit.handle,draw.lod,{},false});
                sample=std::prev(samples.end());
                sample->valid=SkinVertices(ctx,base,entity,mesh,sample->points);
            }
            if (!sample->valid) continue;
            const auto get=[&](unsigned i){return sample->points[i];};
            if (decal.pending)
            {
                Pose tag;
                if (!ReadPose(ctx,base,entity,decal.hit.tag,tag)) continue;
                const auto point=tag.origin+tag.WorldVector(decal.hit.point);
                const auto normal=Unit(tag.WorldVector(decal.hit.normal));
                const auto hit=FindFace(mesh,get,point,normal,8.f);
                if (hit.face<0) continue;
                const auto bind=[&](unsigned i){return mesh.verts[i].bind;};
                const auto& face=mesh.faces[hit.face];
                const auto anchor=Interpolate(face,hit.bary,bind);
                const auto a=bind(face.vertex[0]), b=bind(face.vertex[1]), c=bind(face.vertex[2]);
                const auto axis=Unit(Cross(b-a,c-a));
                for (unsigned i=0;i<3;++i)
                    decal.patches[i]=Conform(LocalSurfaces().meshes[i],anchor,axis,4.f*decal.size,decal.angle);
                if (decal.patches[draw.lod-2].empty()) continue;
                decal.pending=false;
                BloodDiag::Log("surface sticker created h=%08X size=%.3f lod=%u faces=%zu/%zu/%zu source=%s",
                    draw.handle,decal.size,draw.lod,decal.patches[0].size()/3,decal.patches[1].size()/3,
                    decal.patches[2].size()/3,decal.diagnostic?"lab":"native");
            }
            const auto& patch=decal.patches[draw.lod-2];

            for (const auto& vertex:patch)
            {
                const auto p=Interpolate(mesh.faces[vertex.face],vertex.bary,get);
                const auto u=unsigned(std::clamp(vertex.u,0.f,1.f)*255.f+.5f);
                const auto v=unsigned(std::clamp(vertex.v,0.f,1.f)*255.f+.5f);
                output.push_back({p.x,p.y,p.z,(alpha<<24)|0x0C155Bu,((decal.layer+1)<<16)|(v<<8)|u});
            }
            if (!patch.empty()) ends.push_back(int(output.size()));
            if (!patch.empty() && poseTick%120==0)
                BloodDiag::Log("surface frame tick=%u h=%08X type=%u lod=%u size=%.3f vertices=%zu",
                    poseTick,draw.handle,base[entity],draw.lod,decal.size,patch.size());
        }
        std::lock_guard publish(outputMutex);
        frameOutput.swap(output);
        frameEnds.swap(ends);
    }

    int AppendSurface(Blood::WorldVertex* output, int capacity)
    {
        if (Overlay::IsOpen() || !Enabled()) return 0;
        std::lock_guard lock(outputMutex);
        const auto end=std::upper_bound(frameEnds.begin(),frameEnds.end(),capacity);
        const auto count=end==frameEnds.begin()?0:*std::prev(end);
        if (count) std::copy_n(frameOutput.begin(),count,output);
        return count;
    }
