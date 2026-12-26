"""Prepare stock-compatible native registry aliases in a private local archive."""

from collections import defaultdict
from hashlib import file_digest
from pathlib import Path
import struct


import apkf
import fli
import iibs
import kapf
import repack


# Profile fields:
#   lod_banks: {lod: (body_bank, head_bank)}
#   registries: ((bank, kind), ...) kind 0 = bundle/XMPI registry,
#               1 = model registry, 2 = IIBS (looked up by APKF type tag;
#               pool names truncate to 27 chars so extensions are unreliable)
#   moves: (("bundle", lod, kind, home) | ("file", bank, name, home) |
#           ("registry", bank, home), ...) complete connected groups moved
#           to the home bank to free space in a nearly-full touched bank
#   iibs_counts: optional exact stock (MESH, MESHFILE) category counts
REGISTRY_TAGS = {0: 0x08B92B39, 1: 0x0043AA29, 2: 0x00000DEB}
PROFILES = {
    "chambois": {
        "hash": "857a2e147032a53ea5a27a9d8cf65fb21059ed1b01d6ae0bae8b2ad9b97f9706",
        "blocks": (5, 7, 8, 9),
        "lod_banks": {2: (7, 7), 3: (8, 8), 4: (9, 9)},
        "registries": ((5, 0), (7, 1), (7, 2)),
        "moves": (("bundle", 3, "body", 9), ("bundle", 3, "head", 9),
                  ("bundle", 2, "head", 9),
                  ("file", 7, "c_dixon_s_ng_lod3.xemesh", 9)),
    },
    "laison": {
        "hash": "c25ae30bef70bbd8567e778c33b3942c8572f1a26a7d430b202eeebda500ad1f",
        "blocks": (3, 5, 7, 10, 12),
        "lod_banks": {2: (10, 10), 3: (12, 12), 4: (12, 12)},
        "registries": ((7, 0), (3, 1), (5, 2)),
        "moves": (("bundle", 2, "head", 12), ("registry", 3, 10)),
        "iibs_counts": (148, 76),
    },
    "blkbrn": {
        "hash": "45682eaac33b191236bf7c6bd8d2a92a31fdeb25f1f46c4eb74f79f0c3d7b7bd",
        "blocks": (0, 1, 2, 3, 4, 5),
        "lod_banks": {2: (3, 3), 3: (4, 4), 4: (4, 4)},
        "registries": ((2, 0), (1, 1), (0, 2)),
        "moves": (("bundle", 2, "body", 5),
                  ("bundle", 4, "head", 3), ("bundle", 4, "body", 3),
                  ("registry", 1, 5),
                  ("file", 0, "c_pnzgren_ng_body_text", 5),
                  ("file", 0, "c_uspriv_ng_body_text", 5),
                  ("file", 0, "c_pnzgren_ng_head_text", 5),
                  ("file", 0, "3 - default.bazooka_project", 5),
                  ("file", 2, "c_helmet_sk", 5)),
        "iibs_counts": (100, 59),
    },
    "falaise": {
        "hash": "73ea44244167f29481eb5f00a20e478afe0046fd720d6c83eb35827682590de9",
        "blocks": (6, 7, 8, 9, 10),
        "lod_banks": {2: (9, 9), 3: (9, 10), 4: (10, 10)},
        "registries": ((6, 0), (7, 1), (8, 2)),
        "moves": (("bundle", 2, "head", 10), ("bundle", 3, "body", 10),
                  ("bundle", 4, "head", 9),
                  ("registry", 7, 10),
                  ("file", 6, "c_helmet_sk_lod", 10)),
        "iibs_counts": (109, 67),
    },
    "stbert": {
        "hash": "a852ebd7de541822add27e41f175c8be05ec435a5cda1bdce422ead7428bddab",
        "blocks": (0, 3, 5, 8, 10, 11),
        "lod_banks": {2: (8, 8), 3: (10, 10), 4: (10, 5)},
        "registries": ((5, 0), (0, 1), (3, 2)),
        "moves": (("bundle", 3, "head", 11),
                  ("bundle", 4, "head", 11), ("registry", 0, 11),
                  ("bundle", 2, "head", 11),
                  ("file", 10, "w_ge_scope_s", 11)),
        "iibs_counts": (165, 79),
    },
    "crssrds": {
        "hash": "e424405382c4d62c1fcc95063f316412bf4fa00eecae7a89aa67450a5287f5b3",
        "blocks": (5, 6, 9, 10, 11),
        "lod_banks": {2: (9, 9), 3: (10, 10), 4: (11, 11)},
        "registries": ((6, 0), (5, 1), (5, 2)),
        "moves": (("bundle", 2, "body", 11), ("bundle", 3, "body", 11),
                  ("bundle", 3, "head", 11),
                  ("file", 5, "c_uspriv_x_ng_lod2_body.c_u", 11),
                  ("file", 5, "c_pnzgren_ng_lod3_helm2.c_p", 11)),
        "iibs_counts": (111, 71),
    },
    "mace2": {
        "hash": "1ba1e7fc0bdea66960d413f23ab0cb3abea3b895d550e0324e24e3e925275e79",
        "blocks": (0, 1, 2, 3, 4),
        "lod_banks": {2: (3, 3), 3: (4, 4), 4: (4, 4)},
        "registries": ((2, 0), (0, 1), (4, 2)),
        "bundle_label": "c_pnzgren_m_ng_Lod{lod}_{kind}_1",
        "slots": {"c_pnzgren1_m_lod2_multi4_1": "brutal_pnzgren_lod2_1",
                  "c_pnzgren1_m_lod2_multi4_2": "brutal_pnzgren_lod2_2",
                  "c_pnzgren1_m_lod2_multi4_3": "brutal_pnzgren_lod2_3",
                  "c_pnzgren1_m_lod2_multi4_4": "brutal_pnzgren_lod2_4",
                  "c_pnzgren1_m_lod2_multi4_1_head": "brutal_pnzgren_head1"},
        "moves": (("bundle", 2, "body", 4), ("registry", 0, 4),
                  ("file", 1, "c_helmet_sk", 4)),
        "grow_banks": (4,),
        "iibs_counts": (95, 57),
    },
    "island": {
        "hash": "4f849f4379b393421be4ad31c7e5f0f4d25105f2524247bba5abce53ccc89019",
        "blocks": (4, 6, 8, 9, 10),
        "lod_banks": {2: (8, 6), 3: (9, 9), 4: (10, 10)},
        "registries": ((6, 0), (4, 1), (4, 2)),
        "bundle_label": "c_fallsh_i_ng_{kind}1_lod{lod}",
        "slots": {f"c_fallsh1_i_lod2_multi2_{index}": f"brutal_pnzgren_lod2_{index}"
                  for index in range(1, 4)} |
                 {f"c_fallsh1_i_lod2_multi2_{index}_head": f"brutal_pnzgren_head{index}"
                  for index in range(1, 4)},
        "moves": (("bundle", 2, "body", 10), ("bundle", 2, "head", 8),
                  ("registry", 4, 10),
                  ("file", 9, "c_dixon_camo_c", 10),
                  ("file", 9, "c_dixon_camo_s", 10)),
        "iibs_counts": (81, 57),
    },
    "fuelplnt": {
        "hash": "d5f89edc19784b10306a30530d8bb6217f570aaad386778e12f29e97d5c8fb4e",
        "blocks": (5, 6, 8, 9, 12, 13, 14),
        "lod_banks": {2: (12, 8), 3: (13, 13), 4: (13, 13)},
        "registries": ((9, 0), (5, 1), (6, 2)),
        "bundle_label": "c_wrmcht2_ng_Lod{lod}_{kind}_1",
        "slots": {f"c_wrmcht2_lod2_multi3_{index}": f"brutal_pnzgren_lod2_{index}"
                  for index in range(1, 5)} |
                 {f"c_wrmcht2_lod2_multi3_{index}_head": f"brutal_pnzgren_head{index}"
                  for index in range(1, 5)},
        "moves": (("bundle", 2, "body", 14), ("bundle", 2, "head", 14),
                  ("bundle", 3, "head", 12),
                  ("registry", 5, 14), ("registry", 6, 14)),
        "iibs_counts": (83, 69),
    },
    "nightd": {
        "hash": "483404a43bf605851798a0ff6a23b7dccce2a100585cbe28e28582b4285fdf5e",
        "blocks": (5, 8, 9, 12, 13, 14),
        "lod_banks": {2: (12, 8), 3: (13, 9), 4: (13, 14)},
        "registries": ((9, 0), (8, 1), (5, 2)),
        "bundle_label": "c_wrmcht_ng_Lod{lod}_{kind}_1",
        "slots": {f"c_wrmcht1_lod2_multi2_{index}": f"brutal_pnzgren_lod2_{index}"
                  for index in range(1, 4)} |
                 {f"c_wrmcht1_lod2_multi2_{index}_head": f"brutal_pnzgren_head{index}"
                  for index in range(1, 4)},
        "moves": (("bundle", 2, "head", 14), ("bundle", 3, "head", 14),
                  ("file", 12, "sp_jeepmap_mask", 14),
                  ("file", 12, "c_brtinf_ng_lod3_head.c_brt", 14),
                  ("registry", 8, 14), ("registry", 5, 14)),
        "grow_banks": (14,),
        "iibs_counts": (79, 65),
    },
    "forest": {
        "hash": "2705f14ace00b4042de83675e345aa95d80b3f749a6debd2dab14703eda63155",
        "blocks": (0, 4, 6, 9, 10, 11),
        "lod_banks": {2: (9, 10), 3: (10, 11), 4: (11, 11)},
        "registries": ((6, 0), (0, 1), (4, 2)),
        "bundle_label": "c_wrmcht_ng_Lod{lod}_{kind}_1",
        "slots": {f"c_wrmcht1_lod2_multi3_{index}": f"brutal_pnzgren_lod2_{index}"
                  for index in range(1, 5)} |
                 {f"c_wrmcht1_lod2_multi3_{index}_head": f"brutal_pnzgren_head{index}"
                  for index in range(1, 5)},
        "moves": (("bundle", 2, "body", 11), ("bundle", 3, "body", 11),
                  ("registry", 0, 11), ("registry", 4, 11)),
        "iibs_counts": (117, 87),
    },
    "hostage": {
        "hash": "1306614f333e4182a6bcedffc119f074331ad5b9b01279c43b35ae7513e8f57c",
        "blocks": (2, 5, 8, 9, 11, 12, 13),
        "lod_banks": {2: (11, 12), 3: (12, 13), 4: (9, 2)},
        "registries": ((8, 0), (5, 1), (5, 2)),
        "bundle_label": "c_wrmcht2_ng_Lod{lod}_{kind}_1",
        "slots": {"c_wrmcht2_lod2_multi1_1": "brutal_pnzgren_lod2_1",
                  "c_wrmcht2_lod2_multi1_1_head": "brutal_pnzgren_head1"},
        "moves": (("bundle", 2, "body", 13), ("bundle", 2, "head", 13),
                  ("bundle", 3, "body", 13), ("bundle", 3, "head", 13),
                  ("bundle", 4, "body", 13), ("bundle", 4, "head", 13)),
        "iibs_counts": (86, 65),
    },
}
HEAD = "c_pnzgren1_lod2_multi4_1_head"
SLOTS = {f"c_pnzgren1_lod2_multi4_{index}": f"brutal_pnzgren_lod2_{index}" for index in range(1, 5)}
SLOTS[HEAD] = "brutal_pnzgren_head1"


def word(data, at):
    return struct.unpack_from(">I", data, at)[0]


def put(data, at, value):
    struct.pack_into(">I", data, at, value)


def append(data, payload, align=4):
    data.extend(bytes(-len(data) % align))
    start = len(data)
    data.extend(payload)
    return start


def extend_registry(data, aliases, bundle_names, mesh_names=None):
    """Keep stock IDs and bind data. Give XMPI aliases independent mesh links."""
    mesh_registry = mesh_names is not None
    pointers = fli.pointers(data)
    base = pointers[12]
    directory = pointers[20]
    count = word(data, 16)
    labels = {slot: (kapf.cstr(data, pointers[base + 8 * slot]),
                     word(data, base + 8 * slot + 4), pointers[base + 8 * slot])
              for slot in range(word(data, 8)) if base + 8 * slot in pointers}
    original_labels = dict(labels)
    old_records = {name: (index, name_at) for name, index, name_at in labels.values()}
    records = [pointers[directory + 4 * index] for index in range(count)]
    end = word(data, 24)
    out = bytearray(data[:end])
    new_names = {name: append(out, name.encode("ascii") + b"\0")
                 for name in aliases.values()}
    new_records = records.copy()
    for stock, name in aliases.items():
        index, old_name_at = old_records[stock]
        start = records[index]
        stop = start + 64 if mesh_registry else records[index + 1] if index + 1 < count else end
        clone = append(out, data[start:stop], 16)
        new_records.append(clone)
        for loc, target in list(pointers.items()):
            if not start <= loc < stop:
                continue
            if target == old_name_at:
                target = new_names[name]
            elif start <= target < stop:
                target = clone + target - start
            elif not mesh_registry and stock in SLOTS and loc - start in (0x54, 0x64, 0x74):
                target = new_names[bundle_names[kapf.cstr(data, target)]]
            pointers[clone + loc - start] = target
        if mesh_registry:
            # XMPI +36 holds names. The native loader fills the +44 draw table
            # from them. Sharing either table would draw the stock mesh.
            count_names = word(data, start + 32)
            count_draws = word(data, start + 40)
            names_source = pointers[start + 36]
            draws_source = pointers[start + 44]
            name_slots = [i for i in range(count_names) if names_source + 4 * i in pointers]
            if count_names != 92 or count_draws != 92 or name_slots != [0]:
                raise ValueError(f"{stock}: unexpected XMPI render table layout")
            if any(data[draws_source:draws_source + count_draws * 4]):
                raise ValueError(f"{stock}: XMPI draw table is not uninitialized")
            mesh_label = append(out, mesh_names[stock].encode("ascii") + b"\0")
            names_new = append(out, bytes(count_names * 4))
            draws_new = append(out, bytes(count_draws * 4))
            pointers.update({clone + 36: names_new, clone + 44: draws_new, names_new: mesh_label})
        slot = 0
        while slot in labels:
            label = labels[slot][0]
            if name == label:
                raise ValueError(f"duplicate model label {name}")
            slot = 2 * slot + (1 if name < label else 2)
        labels[slot] = (name, len(new_records) - 1, new_names[name])

    slots = (1 << max(labels).bit_length()) - 1
    table = append(out, bytes(slots * 8))
    for slot, (_, index, name_at) in labels.items():
        pointers[table + 8 * slot] = name_at
        put(out, table + 8 * slot + 4, index)
    record_table = append(out, bytes(4 * len(new_records)))
    pointers.update({record_table + i * 4: at for i, at in enumerate(new_records)})
    pointers.update({12: table, 20: record_table})
    for pos, value in ((8, slots), (16, len(new_records)), (24, len(out))):
        put(out, pos, value)

    bits, _ = fli.chain_bits(data)
    width = 31 - bits
    ordered = sorted(pointers)
    roots = [ordered[0]]
    for i, loc in enumerate(ordered):
        delta = pointers[loc] - loc
        step = ordered[i + 1] - loc if i + 1 < len(ordered) else 0
        if 0 < step < (1 << bits) and -(1 << (width - 1)) <= delta < (1 << (width - 1)):
            put(out, loc, (step << width) | (delta & ((1 << width) - 1)))
        else:
            put(out, loc, 0x80000000 | (delta & 0x7FFFFFFF))
            if step:
                roots.append(loc + step)
    tail = len(out)
    out.extend(struct.pack(f">2II{len(roots)}I", len(roots) + 1, tail + 8, bits, *roots))
    decoded = fli.pointers(out)
    if decoded != pointers:
        raise ValueError("model registry fix-up verification failed")
    for slot, (_, index, name_at) in original_labels.items():
        if decoded[table + 8 * slot] != name_at or word(out, table + 8 * slot + 4) != index:
            raise ValueError("original model lookup changed")
    if [decoded[record_table + 4 * index] for index in range(count)] != records:
        raise ValueError("original descriptor address changed")
    return bytes(out)


def connected(source, keys):
    group = set(keys)
    while True:
        edges = set().union(*(source.links[key] for key in group))
        incoming = {key for key, links in source.links.items() if links & group}
        if edges | incoming <= group:
            return group
        group |= edges | incoming


def pack_resources(sources, keys, clones, replacements, modified, home, material_names):
    """Lay out complete pointer groups and retain each stock reference by identity."""
    ref = sources[home]
    parts = dict(ref.parts)
    parts["types"] = list(ref.parts["types"])
    parts["pool"] = [ref.parts["pool"][0], *ref.parts["pool"]]
    parts["regions"] = [dict(region, name=region["name"] + 1) for region in ref.parts["regions"]]
    types = {repack.type_key(entry): i for i, entry in enumerate(parts["types"])}
    pool_at = {home: 1}
    alias_names = {}
    rows = []
    for number, index, clone in sorted(keys, key=lambda key: (key[0] != home, key)):
        src = sources[number]
        record = src.parts["files"][index]
        if number not in pool_at:
            pool_at[number] = len(parts["pool"])
            parts["pool"].extend(src.parts["pool"])
        kind = src.parts["types"][record["type"]]
        signature = repack.type_key(kind)
        if signature not in types:
            types[signature] = len(parts["types"])
            parts["types"].append(kind)
        if clone:
            if (number, index) in material_names:
                label = material_names[(number, index)]
            else:
                mesh_name, bundle_name, mesh_index = clones[(number, index)]
                label = mesh_name if mesh_index == index else bundle_name.lower() + ".xemesh"
                if mesh_index == index:
                    record = modified[number].parts["files"][index]
            alias_names[(number, index)] = len(parts["pool"])
            parts["pool"].append((apkf.name_hash(label), label.encode().ljust(28, b"\0")))
        else:
            label = None
        cpu = replacements.get((number, index), record["cpu"])
        rows.append(((number, index, clone),
                     dict(type=types[signature], name=alias_names[(number, index)] if clone else
                          pool_at[number] + record["name"], cpu=bytearray(cpu),
                          sizes=[len(cpu), *record["sizes"][1:]], gpu=record["gpu"]), label))
    rows.sort(key=lambda row: row[1]["type"])
    parts["pool"][0] = parts["pool"][rows[0][1]["name"]]
    rows[0][1]["name"] = 0
    parts.update(files=[row[1] for row in rows], fixups=[], imports=[])
    trial = apkf.read(apkf.compose(parts))
    positions = {key: f["at"] - trial.image for (key, _, _), f in zip(rows, trial.files, strict=True)}
    cloned_name_records = {
        (number, sources[number].parts["files"][index]["name"]): record
        for (number, index), record in alias_names.items()
    }
    for (number, index, clone), file, _ in rows:
        src = sources[number]
        start = positions[(number, index, clone)]
        if (number, index) in replacements and (src.fixups[index] or src.imports[index]):
            raise ValueError("replaced registry has external fix-ups")
        for offset, value in src.fixups[index]:
            if value >> 26 == 0:
                target, delta = src.owner(4 * value)
                use_clone = clone and (number, target, True) in positions
                value = (positions[(number, target, use_clone)] + delta) // 4
            elif value >> 26 == 63:
                name = (value & 0x3FFFFFF) // 8
                duplicate = cloned_name_records.get((number, name)) if clone else None
                value = 0xFC000000 | 8 * (pool_at[number] + name if duplicate is None else duplicate)
            else:
                raise ValueError("unknown APKF fix-up basis")
            put(file["cpu"], 4 * offset, value)
            parts["fixups"].append(start // 4 + offset)
        for offset, tag, name in src.imports[index]:
            parts["imports"].append((start // 4 + offset, tag, 32 * pool_at[number] + name))
    # Confirm relocations point back to the same resource and offset, with only explicit clone edges.
    output = apkf.compose(parts)
    reread = apkf.read(output)
    if reread.tail_lists() != (parts["fixups"], parts["imports"]):
        raise ValueError("APKF tail did not round-trip")
    where = {}
    for (key, row, label), file in zip(rows, reread.files, strict=True):
        if reread.cpu(file) != row["cpu"] or reread.gpu(file) != row["gpu"]:
            raise ValueError("APKF resource did not round-trip")
        where[key] = (home, file["type"] << 16 | file["entry"], label)
    return output, where


def verify_stock(sources, section, where, replacements, modified):
    """Verify stock bytes, imports and fix-up targets independently after serialization."""
    loaded = {number: repack.Source(number, section["blocks"][number]) for number in sources}
    tables = {number: {f["type"] << 16 | f["entry"]: index
                       for index, f in enumerate(src.p.files)}
              for number, src in loaded.items()}
    for (number, index, clone), (home, entry, _) in where.items():
        stock = sources[number]
        new = loaded[home]
        new_index = tables[home][entry]
        key = (number, index)
        mesh_clone = clone and stock.p.types[stock.p.files[index]["type"]]["tag"] == 0x4853454D
        payload = modified[number] if mesh_clone else stock
        before = bytearray(replacements.get(key, payload.p.cpu(payload.p.files[index])))
        after = bytearray(new.p.cpu(new.p.files[new_index]))
        if new.p.gpu(new.p.files[new_index]) != payload.p.gpu(payload.p.files[index]):
            raise ValueError(f"{key}: GPU bytes changed")
        for (old_offset, old_value), (new_offset, new_value) in zip(
                stock.fixups[index], new.fixups[new_index], strict=True):
            if old_offset != new_offset or old_value >> 26 != new_value >> 26:
                raise ValueError(f"{key}: fix-up shape changed")
            if old_value >> 26 == 0:
                old_target, old_rel = stock.owner(old_value * 4)
                new_target, new_rel = new.owner(new_value * 4)
                target_key = (number, old_target, clone and (number, old_target, True) in where)
                target_home, target_entry, _ = where[target_key]
                if (home, new_target, new_rel) != (target_home, tables[target_home][target_entry], old_rel):
                    raise ValueError(f"{key}: resource dependency changed")
            elif not clone:
                if stock.p.name_at((old_value & 0x3FFFFFF) * 4) != new.p.name_at((new_value & 0x3FFFFFF) * 4):
                    raise ValueError(f"{key}: stock name reference changed")
            put(before, old_offset * 4, new_value)
        old_imports = [(off, tag, stock.p.name_at(name)) for off, tag, name in stock.imports[index]]
        new_imports = [(off, tag, new.p.name_at(name)) for off, tag, name in new.imports[new_index]]
        if before != after or old_imports != new_imports:
            raise ValueError(f"{key}: CPU payload or imports changed")


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def compose_archive(stock, parts, changed):
    """Keep the original on-disk encoding and metadata of untouched banks."""
    header = bytearray(kapf.compose(parts)[:kapf.PAGE])
    block_table = struct.unpack_from("<I", header, 0x40)[0]
    original_table = stock.sections[0][3]
    blocks = stock.blocks()
    result = header
    with Path(stock.f.name).open("rb") as src:
        for i, block in enumerate(parts["sections"][0]["blocks"]):
            output_at = len(result)
            src.seek(original_table + 32 * i)
            record = bytearray(src.read(32))
            if i in changed:
                data = block["data"]
                struct.pack_into("<I", record, 4, len(data))
                struct.pack_into("<I", record, 16, 0)
            else:
                offset, used, _, _, stored = blocks[i][:5]
                src.seek(offset)
                data = src.read(stored or used)
            struct.pack_into("<I", record, 0, output_at)
            result[block_table + 32 * i:block_table + 32 * (i + 1)] = record
            result.extend(data)
            result.extend(bytes(-len(result) % kapf.PAGE))
    return result


def build(stock, output, campaign):
    profile = PROFILES[campaign]
    if digest(stock) != profile["hash"]:
        raise ValueError(f"Unsupported stock character archive for {campaign}")
    if output.exists():
        raise ValueError("Alias archive output must be a new private file")
    stock_archive = kapf.Archive(stock)
    if len(stock_archive.sections) != 1:
        raise ValueError("Expected a single-section character archive")
    parts = kapf.decompose(stock_archive)
    section = parts["sections"][0]
    touched = profile["blocks"]
    sources = {i: repack.Source(i, section["blocks"][i]) for i in touched}
    modified = sources
    bundle_names, clones, inventory = {}, {}, []
    move = {}
    material_names = {}
    bundles = {}
    for lod, (body_bank, head_bank) in profile["lod_banks"].items():
      for kind, prefix, i in (("body", "b", body_bank), ("head", "h", head_bank)):
        src = sources[i]
        stock_bundle = profile.get("bundle_label", "c_pnzgren_ng_Lod{lod}_{kind}_1").format(lod=lod, kind=kind)
        bundle = next(j for j, f in enumerate(src.p.files)
                      if f["name"] == (stock_bundle.lower() + ".xemesh")[:27])
        mesh, = [j for j in src.links[bundle]
                 if src.p.types[src.p.files[j]["type"]]["tag"] == 0x4853454D]
        new_bundle = f"brutal_pnz_{prefix}{lod}"
        new_mesh = f"br_mesh_{prefix}{lod}.{new_bundle}"
        bundle_names[stock_bundle] = new_bundle
        bundles[(lod, kind)] = (i, bundle)
        for j in (bundle, mesh):
            clones[(i, j)] = (new_mesh, new_bundle, mesh)
        # A directory-dispatched MLTI initializes each listed MAT in place.
        # Reuse of a stock MAT would pass an already resolved shader as a name.
        for dependency in sorted(src.links[bundle] | src.links[mesh]):
            dependency_type = src.p.types[src.p.files[dependency]["type"]]["name"]
            if dependency_type != "MAT":
                continue
            key = (i, dependency)
            if key in material_names:
                raise ValueError(f"{key}: material is shared between alias dispatch lists")
            material_names[key] = f"f1_{prefix}{lod}_mat_{dependency}"
        inventory.append({"lod": lod, "slot": kind, "stock_bundle": stock_bundle,
                          "damaged_bundle": new_bundle, "damaged_mesh": new_mesh})
    for spec in profile.get("moves", ()):
        if spec[0] == "bundle":
            _, lod, kind, home = spec
            i, bundle = bundles[(lod, kind)]
            group = connected(sources[i], [bundle])
            for key in group:
                move[(i, key)] = home
        elif spec[0] == "file":
            _, i, name, home = spec
            index, = [j for j, f in enumerate(sources[i].p.files) if f["name"] == name]
            for key in connected(sources[i], [index]):
                move[(i, key)] = home

    replacements = {}
    for registry_kind, (i, kind_tag) in enumerate(profile["registries"]):
        src = sources[i]
        index, = [j for j, f in enumerate(src.p.files)
                  if src.p.types[f["type"]]["tag"] == REGISTRY_TAGS[kind_tag]]
        data = src.parts["files"][index]["cpu"]
        if registry_kind == 2:
            categories, bits = iibs.read(data)
            if "iibs_counts" in profile and (len(categories["MESH"]), len(categories["MESHFILE"])) != profile["iibs_counts"]:
                raise ValueError(f"Incompatible {campaign} registry counts")
            categories["MESHFILE"].extend(bundle_names.values())
            categories["MESH"].extend(item["damaged_mesh"] for item in inventory)
            # Stock objects may hold numeric IIBS identities. Preserve stock name-list
            # order and append the aliases. The lookup tree still sorts by name hash.
            updated = iibs.write(categories, bits, sort_names=False)
            parsed, _ = iibs.read(updated)
            if parsed != categories:
                raise ValueError("reconstructed IIBS changed numeric resource identities")
        else:
            aliases = bundle_names if registry_kind == 0 else {**bundle_names, **profile.get("slots", SLOTS)}
            mesh_names = {item["stock_bundle"]: item["damaged_mesh"] for item in inventory} if registry_kind == 0 else None
            updated = extend_registry(data, aliases, bundle_names, mesh_names=mesh_names)
        replacements[(i, index)] = updated
    for spec in profile.get("moves", ()):
        if spec[0] == "registry":
            _, bank, home = spec
            for i, index in replacements:
                if i == bank:
                    for key in connected(sources[i], [index]):
                        move[(i, key)] = home

    plans = defaultdict(list)
    for i, src in sources.items():
        for j in range(len(src.p.files)):
            home = move.get((i, j), i)
            plans[home].append((i, j, False))
            if (i, j) in clones or (i, j) in material_names:
                plans[home].append((i, j, True))
    where = {}
    for i, plan in plans.items():
        block, addresses = pack_resources(sources, plan, clones, replacements, modified, i, material_names)
        entry = section["blocks"][i]
        print(f"MAIN {i}: {len(entry['data'])} -> {len(block)} / {entry['bank']}", flush=True)
        if len(block) > entry["bank"] and i not in profile.get("grow_banks", ()):
            raise ValueError(f"MAIN block {i} would exceed the original bank limit")
        entry["data"] = block
        where.update(addresses)

    verify_stock(sources, section, where, replacements, modified)
    entries, added = [], []
    for name, path, size, block, index in section["entries"]:
        if block in sources:
            j, = [j for j, f in enumerate(sources[block].p.files)
                  if f["type"] << 16 | f["entry"] == index]
            key = (block, j)
            location, index, _ = where[(*key, False)]
            if key in clones and (*key, True) in where:
                new_block, new_index, label = where[(*key, True)]
                label = clones[key][1] + ".xemesh"
                new_path = path[:len(path) - len(name)] + label
                added.append((label, new_path, size, new_block, new_index))
            if key in replacements:
                size = (size & 0xFF000000) | len(replacements[key])
            block = location
        entries.append((name, path, size, block, index))
    if len(added) != 6:
        raise ValueError("expected six new archive directory entries")
    # Native XMPI initialization resolves MESH names immediately. Dispatch
    # aliases alongside the stock .xemesh entries, before loading XMPI.
    mesh_end = 1 + max(index for index, entry in enumerate(entries)
                       if entry[0].lower().endswith(".xemesh"))
    section["entries"] = entries[:mesh_end] + added + entries[mesh_end:]
    output.write_bytes(compose_archive(stock_archive, parts, touched))
    reread = kapf.Archive(output)
    if reread.files() != section["entries"] or any(
        reread.block(i) != item["data"] for i, item in enumerate(section["blocks"])
    ):
        raise ValueError("archive failed structural reread")
    return {"archive_sha256": digest(output), "models": SLOTS, "bundles": inventory,
            "cloned_materials": list(material_names.values())}
