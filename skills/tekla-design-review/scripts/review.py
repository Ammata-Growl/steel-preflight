# /// script
# requires-python = ">=3.12,<3.13"
# dependencies = ["ifcopenshell==0.9.0.post1", "ezdxf==1.4.5", "numpy==2.2.6", "manifold3d==4.0.0", "rarfile==4.2"]
# ///
"""Read-only screening of steel IFC geometry and survey DXF records."""
import argparse
import io
import itertools
import json
import math
import os
import re
import shutil
import tempfile
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

import ezdxf
import ifcopenshell as ifc
import ifcopenshell.geom as geom
import ifcopenshell.util.element as element
import ifcopenshell.util.shape as shape
import manifold3d as mf
import numpy as np
import rarfile


def survey(path, report):
    try:
        doc = ezdxf.readfile(path)
    except ValueError:
        raw = path.read_bytes()
        head, end, rest = raw.partition(b"ENDSEC")
        if not end or b"HEADER" not in head or b"1.#INF00" not in head:
            raise
        report["header_infinite_values"] = head.count(b"1.#INF00")
        buf = head.replace(b"1.#INF00", b"0.0") + end + rest
        doc = ezdxf.read(io.StringIO(buf.decode("cp1252")))
    report["insunits"] = doc.units
    records, groups, locations = [], defaultdict(list), defaultdict(list)
    for e in doc.modelspace():
        if e.dxftype() == "POINT":
            xyz = e.dxf.location
        elif e.dxftype() == "INSERT" and e.dxf.layer.upper() == "POINT":
            xyz = e.dxf.insert
        elif e.dxftype() == "TEXT" and e.dxf.layer.upper() in ("POINTID", "PT_ID"):
            if records:
                records[-1][1].append(e.dxf.text.strip())
            continue
        else:
            continue
        if not all(math.isfinite(v) for v in xyz):
            raise ValueError("Non-finite point coordinates")
        records.append((tuple(xyz), []))
    for number, (xyz, labels) in enumerate(records, 1):
        locations[xyz].append(number)
        if len(labels) == 1 and labels[0]:
            groups[labels[0]].append((number, xyz))
    report["records"] = len(records)
    report["unassigned"] = len(records) - sum(map(len, groups.values()))
    report["identical_xyz_records"] = [v for v in locations.values() if len(v) > 1]
    report["label_method"] = "One following PointId or PT_ID text before next point. Verify against source."
    repeated = []
    for label, rows in groups.items():
        if len(rows) < 2:
            continue
        item = {"label": label, "count": len(rows)}
        if len(rows) <= 100:
            item["pairs"] = [
                {"records": [i, j], "xy": round(math.dist(a[:2], b[:2]), 9),
                 "abs_z": round(abs(a[2] - b[2]), 9), "xyz": [a, b]}
                for (i, a), (j, b) in itertools.combinations(rows, 2)
            ]
        else:
            item["skipped"] = "More than 100 occurrences of this label"
        repeated.append(item)
    report["repeated_labels"] = repeated
    if not records:
        report["warning"] = "No supported survey points. Drawing content was not checked."


def steel(path, report, mm):
    model = ifc.open(str(path))
    classes = ("IfcBeam", "IfcColumn", "IfcPlate")
    objs = [obj for kind in classes for obj in model.by_type(kind)]
    report["schema"] = model.schema
    report["counts"] = dict(Counter(x.is_a() for x in objs))
    report["fasteners_excluded"] = len(model.by_type("IfcMechanicalFastener"))
    report["export_flags"] = re.findall(
        r"Option \[(?:Assemblies|Bolts|Welds):[^\]]+\]",
        str(model.header.file_description.description), re.I)
    parts = {}
    for obj in objs:
        ps = element.get_psets(obj)
        ref = next((str(p["Reference"]) for k, p in ps.items()
                    if k.startswith("Pset_") and p.get("Reference")), "")
        parts[obj.id()] = {"guid": obj.GlobalId, "class": obj.is_a(), "reference": ref}
    report["question_mark_references"] = {
        k: v for k, v in parts.items() if "?" in v["reference"]}
    report["screen_mm"] = mm
    if not objs:
        report["warning"] = "No supported steel object classes. No intersections checked."
        return
    settings = geom.settings()
    settings.set("use-world-coords", True)
    tree = geom.tree(backend="opencascade.trianglebvh")
    it = geom.iterator(settings, model, 2, include=objs)
    meshes = {}
    if it.initialize():
        while True:
            sh = it.get()
            v = shape.get_vertices(sh.geometry)
            f = shape.get_faces(sh.geometry)
            if len(f) and np.isfinite(v).all():
                meshes[sh.id] = (np.array(v * 1000, order="C"),
                                 np.array(f, dtype=np.uint64, order="C"))
                tree.add_element(sh)
            if not it.next():
                break
    tested = [obj for obj in objs if obj.id() in meshes]
    report["geometry_checked"] = len(tested)
    report["skipped_ids"] = sorted(parts.keys() - meshes.keys())
    if not tested:
        report["warning"] = "No usable geometry. No intersections checked."
        return
    hits = tree.clash_intersection_many(tested, tested, tolerance=mm / 1000, check_all=True)
    pairs = sorted({tuple(sorted((h.a.id(), h.b.id()))) for h in hits})
    solids = {}
    results = []
    for pair in pairs:
        row = {"ids": pair}
        try:
            for i in pair:
                if i not in solids:
                    solids[i] = mf.Manifold(mf.Mesh64(*meshes[i]))
                if solids[i].status() != mf.Error.NoError:
                    raise ValueError("Invalid solid")
            shared = solids[pair[0]] ^ solids[pair[1]]
            volume = shared.volume()
            if shared.status() != mf.Error.NoError or not math.isfinite(volume) or volume < 0:
                raise ValueError("Invalid intersection")
            row["approx_mm3"] = round(volume, 4)
        except (ValueError, RuntimeError, TypeError) as exc:
            row["volume_unavailable"] = str(exc)
        results.append(row)
    report["candidates"] = len(pairs)
    report["positive_volume"] = sum(r.get("approx_mm3", 0) > 0 for r in results)
    report["parts"] = {k: parts[k] for k in sorted(set(itertools.chain.from_iterable(pairs)))}
    report["pairs"] = sorted(results, key=lambda r: -r.get("approx_mm3", -1))


def inspect(path, name, out, mm):
    record = {"source": name}
    out.append(record)
    try:
        if path.suffix.lower() == ".ifc":
            steel(path, record, mm)
        else:
            survey(path, record)
    except Exception as exc:
        record["error"] = f"{type(exc).__name__}: {exc}"


def read_archive(path, out, mm):
    opener = zipfile.ZipFile
    if path.suffix.lower() == ".rar":
        exe = Path(os.environ.get("ProgramFiles", "C:/Program Files")) / "WinRAR/UnRAR.exe"
        if os.name == "nt" and exe.is_file():
            rarfile.UNRAR_TOOL = str(exe)
        opener = rarfile.RarFile
    with opener(path) as arc, tempfile.TemporaryDirectory() as tmp:
        files = [x for x in arc.infolist() if not x.is_dir()]
        entries = [x for x in files if x.filename.lower().endswith((".ifc", ".dxf"))]
        if not entries:
            raise ValueError("No IFC or DXF files found")
        if len(entries) > 100 or sum(x.file_size for x in entries) > 1_000_000_000:
            raise ValueError("Select up to 100 IFC/DXF files under 1 GB total")
        out.append({"archive": path.name, "other_entries_skipped": len(files) - len(entries)})
        for i, entry in enumerate(entries):
            # Never use an archive-supplied name as a destination path.
            dest = Path(tmp) / (str(i) + entry.filename[-4:].lower())
            name = f"{path.name} / {entry.filename}"
            try:
                if getattr(entry, "file_redir", None) or getattr(entry, "is_symlink", lambda: False)():
                    raise ValueError("Link skipped")
                with arc.open(entry) as src, dest.open("xb") as dst:
                    shutil.copyfileobj(src, dst)
                inspect(dest, name, out, mm)
            except Exception as exc:
                out.append({"source": name, "error": str(exc)})


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("files", nargs="+", type=Path)
    p.add_argument("--screen-mm", type=float, default=1.0)
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    if not math.isfinite(args.screen_mm) or args.screen_mm <= 0:
        p.error("Screening setting must be positive and finite")
    if args.out.suffix.lower() != ".json" or args.out.exists():
        p.error("Choose an unused .json output path")
    out = []
    for path in args.files:
        try:
            if path.suffix.lower() in (".ifc", ".dxf"):
                inspect(path, path.name, out, args.screen_mm)
            elif path.suffix.lower() in (".zip", ".rar"):
                read_archive(path, out, args.screen_mm)
            else:
                raise ValueError("Unsupported input. Supply IFC, DXF, ZIP or RAR.")
        except Exception as exc:
            out.append({"source": path.name, "error": str(exc)})
    with args.out.open("x", encoding="utf-8") as f:
        json.dump(out, f, indent=2, allow_nan=False)
    for item in out:
        print(json.dumps({k: v for k, v in item.items() if not isinstance(v, (dict, list))}))
    return 1 if any("error" in x for x in out) else 0


if __name__ == "__main__":
    raise SystemExit(main())
