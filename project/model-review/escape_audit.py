"""Run python -B project/model-review/escape_audit.py from RTCW. Writes metadata only."""
from collections import Counter
from io import BytesIO
import json
from pathlib import Path
import re
import struct

from PIL import Image
from tools import rtcw_models as retail


HERE = Path(__file__).resolve().parent
GAME = HERE.parents[1] / "iortcw-master/SP/code/game"


def audit():
    vfs = retail.VFS(retail.MAIN, retail.PACKS)
    shaders, duplicates, _ = retail.load_shaders(vfs)
    models = sorted(p for p in vfs.files if p.endswith(retail.MODEL_EXT))
    bsp = vfs.read("maps/escape1.bsp")
    offset, size = struct.unpack_from("<II", bsp, 8)
    entities = [dict(re.findall(r'"([^"]+)"\s+"([^"]*)"', block))
                for block in re.findall(r"\{([^{}]*)\}", bsp[offset:offset+size].decode("latin1"))]
    counts = Counter(e["classname"] for e in entities)
    images, materials, variants, issues = {}, {}, [], set()

    def material(name):
        key = retail.shader_key(name)
        if key in materials:
            return key
        info = retail.resolve_material(vfs, shaders, name)
        primary = (info["image"] or "").lower() or None
        stages = info.get("stageMaps", [name])
        if not info["resolved"]:
            issues.add("Unresolved material " + name)
        resolved = []
        for stage in stages:
            if stage.startswith("$"):
                continue
            path, _ = retail.resolve_image(vfs, stage)
            if not path:
                issues.add("Missing stage " + stage + " in " + key)
                continue
            path = path.lower()
            resolved.append(path)
            if path not in images:
                with Image.open(BytesIO(vfs.read(path))) as im:
                    images[path] = dict(size=im.size, mode=im.mode, pack=vfs.info(path)[0])
        materials[key] = dict(image=primary, shaderFile=info["shaderFile"], stages=stages,
                              images=resolved, blend=info["blendMode"], cull=info["cull"],
                              animated=info.get("animated", False), duplicate=key in duplicates)
        return key

    def add(ref, source, count=None, skin=None):
        path = retail.resolve_model_ref(vfs, ref)
        if not path:
            issues.add("Missing model " + ref)
            return
        model = retail.PARSERS[Path(path).suffix.lower()](vfs.read(path))
        triangles = sum(s["numTris"] for s in model["surfaces"])
        if skin:
            names = load_skin(skin)["surfaces"].values()
        else:
            names = [s for surf in model["surfaces"] for s in surf["shaders"]]
        keys = sorted({material(n) for n in names if n})
        variants.append(dict(path=path.lower(), source=source, placements=count, skin=skin,
                             triangles=triangles, frames=model["numFrames"], materials=keys))

    def load_skin(path):
        return retail.parse_skin(vfs.read(path).decode("latin1"))

    # cg_players.c CG_RegisterClientHeadname and CG_RegisterAcc. Skin files can
    # select a different model and even name another skin instead of a mesh.
    soldiers = Counter()
    for e in entities:
        if e["classname"] == "ai_soldier":
            folder, _, body = e["skin"].lower().partition("/")
            soldiers[folder, "body", body or "default"] += 1
            soldiers[folder, "head", e.get("head", "default").lower()] += 1
    for (folder, part, variant), count in sorted(soldiers.items()):
        base = f"models/players/{folder}/"
        skin = base + f"{part}_{variant}.skin"
        links = load_skin(skin)["attachments"]
        mesh = links.pop("md3_part", "body.mds" if part == "body" else "head.md3")
        add(base + mesh, part, count, skin)
        for slot, acc in sorted(links.items()):
            ref = base + acc.lower()
            subskin = None
            if not ref.endswith(".md3"):
                if vfs.has(ref + ".skin"):
                    subskin = ref + ".skin"
                    mesh = load_skin(subskin)["attachments"].get("md3_part")
                    ref = base + "acc/" + mesh if mesh else ref + ".md3"
                else:
                    ref += ".md3"
            add(ref, skin + "#" + slot, count, subskin)

    # g_misc.c SP_misc_model frees these entries. Audit actual baked shaders in
    # escape1-art/coverage.py instead of guessing from the uncompiled mesh.
    explicit = Counter((e["classname"], e[k]) for e in entities if e["classname"] != "misc_model"
                       for k in ("model", "model2") if e.get(k, "").startswith("models/"))
    for (cls, ref), count in sorted(explicit.items()):
        add(ref, cls, count)
    # g_props.c and g_alarm.c
    for cls, ref in {"props_chair_side": "furniture/chair/sidechair3",
                     "props_chair_hiback": "furniture/chair/hiback5",
                     "alarm_box": "mapobjects/electronics/alarmbox"}.items():
        if counts[cls]:
            add("models/" + ref + ".md3", cls, counts[cls])

    items = (GAME / "bg_misc.c").read_text(encoding="latin1")
    for cls in sorted(counts):
        if not cls.startswith(("item_", "ammo_", "key_")):
            continue
        count = sum(e["classname"] == cls and not e.get("model") for e in entities)
        entry = re.search(r'^\s*"' + re.escape(cls) + r'",[^{}]*\{([^}]*)\}', items, re.M)
        refs = re.findall(r'"(models/[^"]+\.md3)"', entry[1]) if entry else []
        if not refs:
            issues.add("Missing item " + cls)
        for ref in refs:
            add(ref, cls, count)

    ai = vfs.read("maps/escape1.ai").decode("latin1")
    weapons = set(re.findall(r"(?im)^\s*(?:give|select)weapon\s+weapon_(\w+)", ai))
    weapons.update(cls[7:] for cls in counts if cls.startswith("weapon_"))
    if counts["ammo_grenades"]:
        weapons.add("grenade")
        add("models/ammo/grenade1.md3", "cg_weapons.c thrown grenade")
    if "mp40" in weapons:
        for mesh in ("m_shell", "m_shell_1", "sm_shell"):
            add(f"models/weapons2/shells/{mesh}.md3", "cg_main.c ejected brass and LOD")
    for weapon in sorted(weapons):
        family = {"mauserrifle": "mauser"}.get(weapon, weapon)
        prefix = "models/weapons2/" + family + "/"
        for path in models:
            if path.startswith(prefix) and re.match(r"(?:v_|pu_)?" + family + r"[_.]", path[len(prefix):]):
                add(path, "weapon family " + family)

    return dict(
        scope=[
            "Escape1 retail candidates only. Uses five retail PK3s and SP game sources.",
            "Excludes installed overrides, loose Rend2 materials, global effects, debris and runtime-only spawns.",
            "Counts include cinematics and alternative states. Weapon families include optional parts and LODs.",
            "Skin declarations can include unused surfaces. Stage maps retain only the first animMap frame.",
            "Verify shader duplicates, animated stages, alpha and shared paths before changing images.",
            "Preserve attachment tags, animation frames, pivots, bounds, UV seams and MDS weights.",
        ],
        bakedMiscModelPlacements=counts["misc_model"], soldiers=counts["ai_soldier"],
        uniqueModels=len({v["path"] for v in variants}), variants=variants,
        materials=materials, images=images, issues=sorted(issues))


if __name__ == "__main__":
    data = audit()
    print(data["uniqueModels"], len(data["images"]), data["issues"])
    HERE.joinpath("escape_audit.json").write_text(
        json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf8", newline="\n")
