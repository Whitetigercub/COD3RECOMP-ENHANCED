"""Compare Chambois archive structure and native MESHFILE/MESH catalog snapshots."""

import argparse
from collections import defaultdict
import json
from pathlib import Path
import re
import struct
import sys


MLTI = 0x49544C4D
CATEGORIES = {2: "MESHFILE", 3: "MESH"}
CATALOG_ROW = re.compile(r"(2|3) (\d+) ([0-9A-Fa-f]{8}) (\S.*)")


def directory_dispatches(archive, packs):
    """Audit the member records reached by the original directory's MLTI dispatch."""
    entries = [{(f["type"] << 16 | f["entry"]): f for f in pack.files} for pack in packs]
    definitions = []
    for pack in packs:
        table = defaultdict(list)
        for file in pack.files:
            tag = pack.types[file["type"]]["tag"]
            record = pack.d[file["record"]:file["record"] + 32]
            table[(tag, record)].append(file)
        definitions.append(table)

    dispatches = defaultdict(list)
    failures = []
    for bundle, _, _, bank, entry in archive.files():
        file = entries[bank].get(entry)
        if file is None:
            failures.append(f"{bundle}: unresolved directory bank {bank} entry {entry:08x}")
            continue
        pack = packs[bank]
        if pack.types[file["type"]]["tag"] != MLTI:
            continue
        cpu = pack.cpu(file)
        try:
            count, table_ptr = struct.unpack_from(">2I", cpu)
            table = pack.target(table_ptr)
            if count > 64 or table is None or not file["at"] <= table <= file["at"] + len(cpu) - 12 * count:
                raise ValueError("invalid MLTI member type table")
            for entry_index in range(count):
                tag, members, list_ptr = struct.unpack_from(">3I", pack.d, table + 12 * entry_index)
                member_list = pack.target(list_ptr)
                if members > 65536 or member_list is None or not (
                        file["at"] <= member_list <= file["at"] + len(cpu) - 8 * members):
                    raise ValueError("invalid MLTI member list")
                for member in range(members):
                    name_ptr, payload_ptr = struct.unpack_from(">2I", pack.d, member_list + 8 * member)
                    name = pack.target(name_ptr)
                    payload = pack.target(payload_ptr)
                    if name is None or name < pack.names or name + 32 > pack.header + 0x14:
                        raise ValueError("invalid member name record")
                    record = pack.d[name:name + 32]
                    candidates = definitions[bank].get((tag, record), [])
                    label = record[4:].split(b"\0", 1)[0].decode("latin-1")
                    if not candidates:
                        failures.append(f"{bundle}: unresolvable {apkf.tag_text(tag)} member {label}")
                        continue
                    if len(candidates) != 1 or candidates[0]["at"] != payload:
                        failures.append(f"{bundle}: ambiguous or inconsistent {apkf.tag_text(tag)} member {label}")
                    # The engine uses the first matching type/name record for the callback.
                    dispatches[(bank, tag, candidates[0]["at"], label)].append(bundle)
        except (ValueError, struct.error) as error:
            failures.append(f"{bundle}: {error}")
    duplicates = [
        {"bank": bank, "type": apkf.tag_text(tag), "payload": payload, "name": label, "bundles": bundles}
        for (bank, tag, payload, label), bundles in dispatches.items()
        if len(bundles) > 1
    ]
    return len(dispatches), duplicates, failures


def read_categories(packs):
    indexes = [pack.cpu(f) for pack in packs for f in pack.files if f["name"].endswith(".xenon.i")]
    if len(indexes) != 1:
        raise ValueError(f"expected one character IIBS index, got {len(indexes)}")
    categories, _ = iibs.read(indexes[0])
    return {category: categories[name] for category, name in CATEGORIES.items()}


def read_catalog(path):
    result = {}
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        match = CATALOG_ROW.fullmatch(line)
        if not match:
            raise ValueError(f"{path}:{line_number}: invalid native catalog row")
        category, index, value, name = match.groups()
        key = (int(category), int(index))
        if key in result:
            raise ValueError(f"{path}:{line_number}: duplicate native catalog row {key}")
        result[key] = (name, int(value, 16))
    return result


def category_rows(categories):
    return {(category, i): name for category, names in categories.items() for i, name in enumerate(names)}


def compare_catalogs(stock_index, candidate_index, stock, candidate):
    errors = []
    for label, expected, actual in (("stock", stock_index, stock), ("candidate", candidate_index, candidate)):
        names = {key: name for key, (name, _) in actual.items()}
        if names != expected:
            errors.append(f"{label} native catalog does not match its archive IIBS index")
    stats = {}
    for category, label in CATEGORIES.items():
        stock_rows = {key: value for key, value in stock.items() if key[0] == category}
        candidate_rows = {key: value for key, value in candidate.items() if key[0] == category}
        stock_bound = {value for _, value in stock_rows.values() if value}
        stock_names_in_candidate = {candidate_rows[key][1] for key in stock_rows
                                    if key in candidate_rows and candidate_rows[key][1]}
        added = {key: value for key, value in candidate_rows.items() if key not in stock_rows}
        addresses = set()
        for key, (name, pointer) in stock_rows.items():
            if key not in candidate_rows:
                errors.append(f"candidate native {label} row {key[1]} missing: {name}")
            elif bool(pointer) != bool(candidate_rows[key][1]):
                errors.append(f"candidate native {label} row {key[1]} changed binding presence: {name}")
        for key, (name, pointer) in added.items():
            if not pointer:
                errors.append(f"added native {label} row {key[1]} unbound: {name}")
            elif pointer in stock_names_in_candidate or pointer in addresses:
                errors.append(f"added native {label} row {key[1]} is not independent: {name}")
            addresses.add(pointer)
        stats[label] = {"stock_rows": len(stock_rows), "stock_bound_addresses": len(stock_bound),
                        "candidate_stock_bound_addresses": len(stock_names_in_candidate),
                        "added": [{"index": key[1], "name": name, "address": f"{pointer:08X}"}
                                  for key, (name, pointer) in sorted(added.items())]}
    return stats, errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    checkout = Path(__file__).resolve().parents[2]
    parser.add_argument("--kapf-tools", type=Path, default=checkout / "tools/kapf")
    parser.add_argument("--stock-catalog", type=Path)
    parser.add_argument("--candidate-catalog", type=Path)
    parser.add_argument("--min-new-per-category", type=int, default=0)
    parser.add_argument("--allow-duplicate", action="append", default=[], metavar="TAG",
                        help="report and permit repeated MLTI dispatch for this resource type")
    parser.add_argument("stock", type=Path)
    parser.add_argument("candidate", type=Path)
    args = parser.parse_args()
    if (args.stock_catalog is None) != (args.candidate_catalog is None):
        parser.error("provide both native catalogs or neither")
    if args.min_new_per_category < 0:
        parser.error("--min-new-per-category must be nonnegative")
    sys.path.insert(0, str(args.kapf_tools.resolve()))
    global apkf, iibs, kapf
    import apkf
    import iibs
    import kapf

    stock, candidate = [kapf.Archive(path) for path in (args.stock, args.candidate)]
    stock_packs, candidate_packs = [[apkf.read(a.block(j)) for j in range(len(a.blocks()))]
                                    for a in (stock, candidate)]
    stock_cats, candidate_cats = map(read_categories, (stock_packs, candidate_packs))
    dispatch_report = {}
    errors = []
    for label, archive, packs in (("stock", stock, stock_packs), ("candidate", candidate, candidate_packs)):
        count, duplicates, failures = directory_dispatches(archive, packs)
        dispatch_report[label] = {"member_locations": count, "duplicates": duplicates, "errors": failures}
        errors.extend(f"{label}: {error}" for error in failures)
        if label == "candidate":
            allowed = set(args.allow_duplicate)
            errors.extend(f"candidate repeats {row['type']} callback for {row['name']} in bank {row['bank']}"
                          for row in duplicates if row["type"] not in allowed)

    archive_index = {}
    for category, label in CATEGORIES.items():
        before, after = stock_cats[category], candidate_cats[category]
        if after[:len(before)] != before:
            errors.append(f"candidate archive changed stock {label} indices")
        added = after[len(before):]
        if len(added) < args.min_new_per_category:
            errors.append(f"candidate archive adds fewer than {args.min_new_per_category} {label} rows")
        if len(set(after)) != len(after):
            errors.append(f"candidate archive contains duplicate {label} names")
        archive_index[label] = {"stock_rows": len(before), "candidate_rows": len(after), "added": added}

    report = {"directory_dispatch": dispatch_report, "archive_index": archive_index}
    if args.stock_catalog:
        live, problems = compare_catalogs(category_rows(stock_cats), category_rows(candidate_cats),
                                         read_catalog(args.stock_catalog), read_catalog(args.candidate_catalog))
        report["native_catalog"] = live
        errors.extend(problems)
    report["errors"] = errors
    print(json.dumps(report, indent=2))
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
