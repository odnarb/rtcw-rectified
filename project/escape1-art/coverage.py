"""Audit the original Escape1 BSP and its opaque architecture textures in pak0."""

import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import re
import struct
from zipfile import ZipFile


HERE = Path(__file__).resolve().parent
FAMILIES = {
    "castle_wall", "castle_floor", "castle_wood", "cathedrale_wall",
    "metal_misc", "snow", "town_wood", "wood", "castle_door", "chat",
}
# Review these opaque reliefs individually. Leave wax and effect shaders alone.
RELIEFS = {f"textures/castle_props/{n}" for n in (
    "castle_c07", "castle_c11_a", "castle_c17", "castle_c20", "trim_c06"
)}
MAP = "maps/escape1.bsp"


def dimensions(path, data):
    if path.lower().endswith(".tga"):
        return struct.unpack_from("<HH", data, 12)
    # Width and height in a JPEG start-of-frame segment follow precision.
    pos = 2
    while data[pos:pos + 1] == b"\xff":
        marker = data[pos + 1]
        length = int.from_bytes(data[pos + 2:pos + 4], "big")
        if marker in (0xC0, 0xC1, 0xC2):
            h, w = struct.unpack_from(">HH", data, pos + 5)
            return w, h
        if length < 2 or marker == 0xDA:
            break
        pos += 2 + length
    raise ValueError(f"Unknown image header for {path}")


def diffuse_stages(pack, names):
    """Validate explicit retail shaders rather than inferring filenames from aliases."""
    stages = {}
    for path in pack.namelist():
        if not path.lower().startswith("scripts/") or not path.lower().endswith(".shader"):
            continue
        src = pack.read(path).decode("latin1").lower()
        src = re.sub(r"/\*[\s\S]*?\*/|//[^\r\n]*", "", src)
        for name, body in re.findall(r"(?m)^\s*(\S+)\s*\{((?:[^{}]|\{[^{}]*\})*)\}", src):
            if name not in names:
                continue
            match = re.fullmatch(
                r"(?:qer_editorimage \S+ )?surfaceparm \w+steps "
                r"\{ map \$lightmap rgbgen identity \} "
                r"\{ map (\S+)\.tga blendfunc gl_dst_color gl_zero rgbgen identity \}",
                " ".join(body.split()),
            )
            if not match or name in stages:
                raise ValueError(f"Review nonstandard or duplicate shader {name} in {path}")
            stages[name] = (match[1], path)
    return stages


def audit(pack):
    files = {p.lower(): p for p in pack.namelist()}
    bsp = pack.read(files[MAP])
    if struct.unpack_from("<4si", bsp) != (b"IBSP", 47):
        raise ValueError("Expected an RTCW IBSP 47 map")

    def lump(index):
        offset, length = struct.unpack_from("<ii", bsp, 8 + index * 8)
        return memoryview(bsp)[offset:offset + length]

    # qcommon/qfiles.h: dshader_t, dsurface_t, dmodel_t. Skip collision-only
    # shaders and select by lightmap reference, not by directory alone.
    shaders = [s.split(b"\0", 1)[0].decode("ascii").lower()
               for (s,) in struct.iter_unpack("<64s8x", lump(1))]
    surfaces = [(shaders[i], page) for i, page in struct.iter_unpack("<i24xi72x", lump(13))]
    counts = Counter(name for name, page in surfaces if page >= 0)
    chosen = {n for n in counts if n.startswith("textures/") and n.split("/")[1] in FAMILIES}
    chosen.update(RELIEFS.intersection(counts))
    stages = diffuse_stages(pack, chosen)
    selected = set()
    pages = defaultdict(set)
    for i, (name, page) in enumerate(surfaces):
        if name in chosen and page >= 0:
            selected.add(i)
            pages[name].add(page)

    materials = []
    for name in sorted(chosen):
        base, script = stages.get(name, (name, None))
        # The engine falls back from a named .tga to a .jpg of the same stem.
        path = files.get(base + ".tga") or files[base + ".jpg"]
        width, height = dimensions(path, pack.read(path))
        materials.append(dict(name=name, diffuse=path, width=width, height=height,
                              category=name.split("/")[1], shader_file=script,
                              surface_count=counts[name], lightmaps=sorted(pages[name]),
                              source_pack=Path(pack.filename).name))

    # A single world surface can be referenced by multiple leaves and areas.
    areas = defaultdict(set)
    references = [i for (i,) in struct.iter_unpack("<i", lump(5))]
    for cluster, area, first, size in struct.iter_unpack("<ii24xii8x", lump(4)):
        if cluster >= 0 and size:
            areas[area].update(references[first:first + size])
    start, size = struct.unpack_from("<ii", lump(7), 24)
    summary = dict(
        map=MAP, bsp_sha256=hashlib.sha256(bsp).hexdigest(),
        shader_records=len(shaders), drawn_materials=len({n for n, _ in surfaces}),
        lightmapped_materials=len(counts), lightmapped_surfaces=sum(counts.values()),
        total_surfaces=len(surfaces), covered_surfaces=len(selected), materials=len(chosen),
        surface_percent=round(100 * len(selected) / len(surfaces), 3),
        world_surfaces=size, covered_world_surfaces=len(selected.intersection(range(start, start + size))),
        lightmap_pages=len(lump(14)) // (128 * 128 * 3),
        covered_lightmap_pages=len(set().union(*pages.values())),
        nonempty_areas=len(areas), covered_areas=sum(bool(ids & selected) for ids in areas.values()),
        basis="Unique BSP draw surfaces by selected lightmapped shader, not screen area or runtime models.",
    )
    return {"summary": summary, "materials": materials}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pak", type=Path, default=HERE.parents[1] / "game-sp/main/pak0.pk3")
    parser.add_argument("--output", type=Path, default=HERE / "coverage.json")
    args = parser.parse_args()
    with ZipFile(args.pak) as source:
        report = audit(source)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report["summary"], indent=2))
