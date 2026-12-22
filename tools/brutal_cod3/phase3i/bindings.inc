// Called just after the native D3D draw. Never assign to the replacement capture.
thread_local const RenderState::DrawCommand* activeObservation{};

unsigned long long Digest(const void* data, size_t size)
{
    auto p = static_cast<const unsigned char*>(data);
    unsigned long long h=14695981039346656037ull;
    while(size--) h=(h ^ *p++)*1099511628211ull;
    return h;
}

// Sample mip zero (all faces) once per observed view. Never hash driver padding.
// IDs are diagnostic only. They are never used as resource ownership tokens.
void SampleTexture(FILE* f, ID3D11ShaderResourceView* view)
{
    static uintptr_t seen[128]{};
    static unsigned used=0;
    const auto id=reinterpret_cast<uintptr_t>(view);
    for(unsigned i=0;i<used;i++) if(seen[i]==id) return;
    if(!view || used>=128) return;
    seen[used++]=id;
    ComPtr<ID3D11Resource> res;
    ComPtr<ID3D11Texture2D> texture, staging;
    view->GetResource(&res);
    if(!res || FAILED(res.As(&texture))) return;
    D3D11_TEXTURE2D_DESC d{};
    texture->GetDesc(&d);
    if(d.SampleDesc.Count!=1 || d.Width>2048 || d.Height>2048 || d.ArraySize>6) return;
    unsigned unit=0,block=1;
    const unsigned fmt=d.Format;
    if(fmt>=70 && fmt<=84){
        block=4;
        unit=(fmt<=72 || (fmt>=79 && fmt<=81))?8:16;
    } else if((fmt>=27 && fmt<=32) || (fmt>=87 && fmt<=93)) unit=4;
    else if(fmt==61) unit=1;
    fprintf(f,"[%ux%ux%u,f%u",d.Width,d.Height,d.ArraySize,fmt);
    if(unit){
        const unsigned mips=d.MipLevels, faces=d.ArraySize;
        d.Usage=D3D11_USAGE_STAGING;
        d.CPUAccessFlags=D3D11_CPU_ACCESS_READ;
        d.BindFlags=d.MiscFlags=0;
        d.ArraySize=d.MipLevels=1;
        if(SUCCEEDED(g_device->CreateTexture2D(&d,nullptr,&staging))){
            for(unsigned face=0;face<faces;face++){
                g_context->CopySubresourceRegion(staging.Get(),0,0,0,0,texture.Get(),face*mips,nullptr);
                D3D11_MAPPED_SUBRESOURCE map{};
                if(FAILED(g_context->Map(staging.Get(),0,D3D11_MAP_READ,0,&map))) break;
                unsigned long long h=14695981039346656037ull;
                const unsigned bytes=((d.Width+block-1)/block)*unit;
                if(bytes<=map.RowPitch){
                    for(unsigned y=0;y<(d.Height+block-1)/block;y++){
                        auto row=static_cast<const unsigned char*>(map.pData)+y*map.RowPitch;
                        h=(h^Digest(row,bytes))*1099511628211ull;
                    }
                    fprintf(f,",%llx",h);
                }
                g_context->Unmap(staging.Get(),0);
            }
        }
    }
    fprintf(f,"]");
}

void RecordBindings(const RenderState::DrawCommand& cmd)
{
    const auto& a=observed;
    if(!a.handle || !cmd.indexed || cmd.indexCount!=a.indices || !cmd.bufferCount ||
       !cmd.buffers[0].view || a.mode!=4 || !a.mask) return;
    static FILE* f=fopen("i1-bindings.log","w");
    if(!f) return;
    static unsigned samples=0;
    if(samples++ >= 40000) return;
    fprintf(f,"tick=%u h=%08X part=%u lod=%u n=%u mesh=%08X sub=%08X slot=%08X decl=%llx params=%u mat=%llx vs=%llx ps=%llx views=%u",
        a.tick,a.handle,a.part,a.lod,a.indices,a.mesh,a.submesh,a.slot,
        Digest(a.declaration,a.declarationWords*4),a.materialParameters,
        Digest(a.material,a.materialParameters*160), (unsigned long long)cmd.vertexShader,
        (unsigned long long)cmd.pixelShader,cmd.textureCount);
    for(unsigned i=0;i<cmd.textureCount;i++){
        const auto& t=cmd.textures[i];
        ComPtr<ID3D11ShaderResourceView> view;
        ComPtr<ID3D11SamplerState> sampler;
        if(t.stage==0){
            g_context->PSGetShaderResources(t.slot,1,&view);
            g_context->PSGetSamplers(t.samplerSlot,1,&sampler);
        } else {
            g_context->VSGetShaderResources(t.slot,1,&view);
            g_context->VSGetSamplers(t.samplerSlot,1,&sampler);
        }
        D3D11_SAMPLER_DESC sd{};
        D3D11_SHADER_RESOURCE_VIEW_DESC vd{};
        if(sampler) sampler->GetDesc(&sd);
        if(view) view->GetDesc(&vd);
        fprintf(f," %c%u:%p/%u/s%u:%llx/%d",t.stage?'v':'p',t.slot,view.Get(),
            unsigned(vd.Format),t.samplerSlot,Digest(&sd,sizeof sd),
            int(view && sampler && view.Get()==t.view && sampler.Get()==t.sampler));
        SampleTexture(f,view.Get());
    }
    fprintf(f,"\n");
    if(samples<12 || samples%64==0) fflush(f);
}
