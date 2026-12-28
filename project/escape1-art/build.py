"""Build a map-local art pack using the installed BSP only as an input to the audit."""
from pathlib import Path
from zipfile import ZIP_STORED, ZipFile, ZipInfo
import argparse
import json
import runpy

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
SOURCE = HERE / "source/art/escape1"
HERO = {
    "castle_c46_on_grid": ("masonry", "block"),
    "castle_c46_a": ("slate", "floor"),
    "wood_m12a": ("timber", "beam"),
    "s_cathedrale_c06": ("frost", "frost"),
    "door_c17": ("oakdoor", "door"),
    "s_castle_m03_step_2a": ("paving", "paving"),
    "carpet_c11": ("runner", "runner"),
    # The BSP rotates this plank tile on the prison doors. Keep its horizontal UV grain.
    "wood_m06a": ("cellboards", "beam"),
    "ametal_m03": ("iron", "forged"),
    "castle_c46_om_1": ("arch", "block"),
    "castle_c46_om_2": ("jambs", "block"),
    "castle_c47": ("cornice", "block"),
    "castle_m03": ("courses", "block"),
    "castle_m04": ("pier", "block"),
    "castle_grid_c19m": ("corridor", "paving"),
    "castle_m03_stepdm": ("flags", "paving"),
    "castle_c22a": ("vault", "block"),
    "castle_c31": ("ashlar", "block"),
    "castle_c20": ("fresco", "block"),
}


def layer(material, fixtures):
    name = material["name"].rsplit("/", 1)[1]
    if material["name"] in fixtures:
        style = fixtures[material["name"]]
        return ("timber" if style in {"grain", "crossgrain"} else "slate"), style
    if name in HERO:
        return HERO[name]
    if material["category"] == "castle_props":
        return "slate", "engraving"
    if "wood" in material["category"] or "cwood" in name or material["category"] in {"castle_door", "castle_floor"}:
        across = name in {"floor_c10_a", "wood_m06a", "cwood_c10"} or material["width"] > material["height"]
        return "timber", "crossgrain" if across else "grain"
    if material["category"] == "metal_misc":
        return "slate", "iron"
    return "slate", "snow" if material["category"] == "snow" else "stone"


def build(target):
    coverage = runpy.run_path(str(HERE / "coverage.py"))
    with ZipFile(PROJECT.parent / "game-sp/main/pak0.pk3") as retail:
        report = coverage["audit"](retail)
    if report != json.loads((HERE / "coverage.json").read_text(encoding="utf-8")):
        raise ValueError("The installed map differs from the reviewed coverage report")
    data = report["summary"]
    records = ["surfacepack1 {shader_records} {total_surfaces} {lightmap_pages}".format(**data)]
    # Opt in to the shared material pass before evaluating the surface layers.
    # A separate pack with no atlas keeps the original renderer behavior.
    atlas = "art/escape1/microdetail.png"
    files = {atlas: (SOURCE / "microdetail.png").read_bytes()}
    records.append("detail " + atlas)
    files["art/escape1/receiver.png"] = (SOURCE / "receiver.png").read_bytes()
    records.append("skin models/weapons2/mp40/gun11 art/escape1/receiver.png")
    assignments = {item["name"]: layer(item, coverage["FIXTURES"]) for item in report["materials"]}
    plates = dict.fromkeys(plate for plate, _ in assignments.values())
    if set(plates) != {plate for plate, _ in HERO.values()}:
        raise ValueError("The BSP and the authored texture list disagree")
    for name in plates:
        path = f"art/escape1/{name}.png"
        files[path] = (SOURCE / (name + ".png")).read_bytes()
        records.append("layer " + path)
        for item in report["materials"]:
            plate, style = assignments[item["name"]]
            if plate == name:
                records.append(f"map {item['name']} {item['diffuse']} {style}")
    if sum(s.startswith("map ") for s in records) != data["materials"]:
        raise ValueError("Missing surface assignments")
    files["maps/escape1.materials"] = ("\n".join(records) + "\n").encode("ascii")
    target = target.resolve()
    if (PROJECT / "test-runtime").resolve() not in target.parents:
        raise ValueError("Choose a staging path in project/test-runtime")
    tmp = target.with_suffix(".tmp")
    with ZipFile(tmp, "w", compression=ZIP_STORED) as pack:
        for path, payload in files.items():
            pack.writestr(ZipInfo(path), payload)
    with ZipFile(tmp) as pack:
        if pack.testzip() or {p: pack.read(p) for p in pack.namelist()} != files:
            raise ValueError("Art pack verification failed")
    tmp.replace(target)
    print(f"Verified {target} with {len(files)} entries, {data['materials']} materials")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out", type=Path, default=PROJECT / "test-runtime/field-journal/main/sp_z_escape1_art.pk3")
    build(cli.parse_args().out)
