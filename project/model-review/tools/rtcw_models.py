"""RTCW single-player model inventory + browser converter.

Read-only over the retail packs. Writes everything under project/model-review/.

    python -I project/model-review/tools/rtcw_models.py            # full run
    python -I project/model-review/tools/rtcw_models.py --no-export  # inventory only

Formats handled (layouts from iortcw-master/SP/code/qcommon/qfiles.h):
  MD3 (IDP3 v15)  - all frames decoded (xyz * 1/64)
  MDC (IDPC v2)   - base frames + compressed frames decoded like R_MDC_DecodeXyzCompressed
  MDS (MDSW v4)   - skeleton/frames/weights exported raw; the viewer skins every frame in JS
                    using the R_CalcBone / RB_SurfaceAnim math. Frame 0 is also skinned here
                    to check the result against the stored frame bounds.
Output geometry: data/models/<path>.json (meta) + .bin (little-endian typed arrays).
Textures: TGA -> PNG, JPG copied, into data/tex/<lowercase path>.
"""
import argparse
import io
import json
import math
import os
import re
import struct
import sys
import time
import zipfile
from collections import Counter, defaultdict

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.dirname(HERE)                                   # project/model-review
RTCW = os.path.dirname(os.path.dirname(OUT))                  # games/RTCW
MAIN = os.path.join(RTCW, "game-sp", "main")
PACKS = ["pak0.pk3", "sp_pak1.pk3", "sp_pak2.pk3", "sp_pak3.pk3", "sp_pak4.pk3"]  # load order; later wins
MODEL_EXT = (".md3", ".mdc", ".mds")
IMG_EXT = (".tga", ".jpg")

MDC_MAX_OFS = 127.0
MDC_DIST_SCALE = 0.05


# --------------------------------------------------------------------------- virtual FS
class VFS:
    def __init__(self, main_dir, packs):
        self.zips = {}
        self.files = {}         # lower path -> (pack, real name)
        self.shadowed = defaultdict(list)  # lower path -> earlier packs it overrides
        for p in packs:
            z = zipfile.ZipFile(os.path.join(main_dir, p), "r")
            self.zips[p] = z
            for n in z.namelist():
                if n.endswith("/"):
                    continue
                k = n.lower()
                if k in self.files:
                    self.shadowed[k].append(self.files[k][0])
                self.files[k] = (p, n)

    def has(self, path):
        return path.lower() in self.files

    def info(self, path):
        return self.files.get(path.lower())

    def read(self, path):
        p, n = self.files[path.lower()]
        return self.zips[p].read(n)


def strip_ext(p):
    """COM_StripExtension: drop any extension (models also reference .psd names)."""
    return os.path.splitext(p)[0]


def shader_key(name):
    """Shader lookup key, as FindShaderInShaderText: the hash folds '\' to '/', but the final check is a
    plain Q_stricmp, so separators must match literally (retail barrel_c uses backslashes on both sides)."""
    return strip_ext(name.strip().lower())


def resolve_image(vfs, name):
    """Engine-style image lookup: exact, then alternate extension (tga<->jpg)."""
    if not name:
        return None, None
    name = name.replace("\\", "/").strip()
    base = strip_ext(name)
    tried = []
    for cand in [name, base + ".tga", base + ".jpg"]:
        if cand in tried:
            continue
        tried.append(cand)
        if vfs.has(cand):
            how = "exact" if cand.lower() == name.lower() else "fallback-" + cand.rsplit(".", 1)[-1].lower()
            return cand, how
    return None, None


# --------------------------------------------------------------------------- shaders
def tokenize(text):
    text = re.sub(r"/\*.*?\*/", " ", text, flags=re.S)
    toks = []
    for line in text.splitlines():
        line = line.split("//", 1)[0]
        for t in re.findall(r'"[^"]*"|\{|\}|[^\s{}]+', line):
            toks.append(t.strip('"'))
        toks.append("\n")
    return toks


def parse_shader_file(text):
    toks = tokenize(text)
    i, n, out = 0, len(toks), []
    while i < n:
        t = toks[i]
        if t == "\n":
            i += 1
            continue
        name = t
        i += 1
        while i < n and toks[i] == "\n":
            i += 1
        if i >= n or toks[i] != "{":
            continue
        i += 1
        depth, stage, sh = 1, None, {"name": name, "stages": [], "params": []}
        line = []
        while i < n and depth > 0:
            t = toks[i]
            i += 1
            if t == "{":
                depth += 1
                stage = {"lines": []}
                continue
            if t == "}":
                if line:
                    (stage["lines"] if stage is not None else sh["params"]).append(line)
                    line = []
                depth -= 1
                if depth == 1 and stage is not None:
                    sh["stages"].append(stage)
                    stage = None
                continue
            if t == "\n":
                if line:
                    (stage["lines"] if stage is not None else sh["params"]).append(line)
                line = []
                continue
            line.append(t)
        out.append(sh)
    return out


def summarize_shader(sh):
    """Pick the representative texture and the material flags the viewer cares about."""
    cull = "front"
    deform = []
    surfaceparms = []
    for p in sh["params"]:
        k = p[0].lower()
        if k == "cull" and len(p) > 1:
            v = p[1].lower()
            cull = "none" if v in ("none", "disable", "twosided") else ("back" if v in ("back", "backside", "backsided") else "front")
        elif k == "deformvertexes":
            deform.append(" ".join(p[1:]))
        elif k == "surfaceparm" and len(p) > 1:
            surfaceparms.append(p[1].lower())
    stages = []
    for st in sh["stages"]:
        s = {"map": None, "blend": None, "alphaFunc": None, "tcGen": None, "anim": False, "tcMod": []}
        for l in st["lines"]:
            k = l[0].lower()
            if k in ("map", "clampmap") and len(l) > 1:
                s["map"] = l[1]
            elif k == "animmap" and len(l) > 2:
                s["map"] = l[2]
                s["anim"] = True
            elif k == "videomap" and len(l) > 1:
                s["map"] = "$video:" + l[1]
            elif k == "blendfunc":
                s["blend"] = " ".join(x.lower() for x in l[1:])
            elif k == "alphafunc" and len(l) > 1:
                s["alphaFunc"] = l[1].lower()
            elif k == "tcgen" and len(l) > 1:
                s["tcGen"] = l[1].lower()
            elif k == "tcmod":
                s["tcMod"].append(" ".join(l[1:]))
        stages.append(s)
    # representative = first real image stage that is not an environment map; else first real image stage
    real = [s for s in stages if s["map"] and not s["map"].startswith("$")]
    pick = next((s for s in real if s["tcGen"] not in ("environment",)), real[0] if real else None)
    mode = "opaque"
    if pick:
        b = pick["blend"] or ""
        if pick["alphaFunc"]:
            mode = "alphatest"
        elif b in ("add", "gl_one gl_one"):
            mode = "additive"
        elif b in ("blend", "gl_src_alpha gl_one_minus_src_alpha"):
            mode = "blend"
        elif "gl_one" in b and "gl_one" == b.split()[-1]:
            mode = "additive"
        elif b.startswith("filter") or "gl_dst_color" in b or "gl_zero gl_src_color" in b:
            mode = "filter"
    return {
        "cull": cull,
        "deform": deform,
        "surfaceparms": surfaceparms,
        "stageMaps": [s["map"] for s in stages if s["map"]],
        "map": pick["map"] if pick else None,
        "blendMode": mode,
        "animated": bool(pick and (pick["anim"] or pick["tcMod"])),
        "tcMod": pick["tcMod"] if pick else [],
    }


def load_shaders(vfs):
    shaders, dups, files = {}, Counter(), []
    for k in sorted(vfs.files):
        if k.startswith("scripts/") and k.endswith(".shader"):
            files.append(k)
            pack, real = vfs.info(k)
            for sh in parse_shader_file(vfs.read(k).decode("latin-1")):
                key = shader_key(sh["name"])
                if key in shaders:
                    dups[key] += 1
                    continue  # first definition wins (alphabetical file order)
                s = summarize_shader(sh)
                s.update({"file": real, "pack": pack})
                shaders[key] = s
    return shaders, dups, files


def resolve_material(vfs, shaders, name):
    """Return a dict describing how a surface's shader/texture name resolves."""
    raw = (name or "").strip()
    name = raw.replace("\\", "/")  # file system lookups fold separators (FS_FilenameCompare)
    r = {"name": raw, "via": None, "shaderFile": None, "image": None, "imagePack": None,
         "resolvedHow": None, "resolved": False, "blendMode": "opaque", "cull": "front", "note": None}
    if not name:
        r["note"] = "empty shader name"
        return r
    sh = shaders.get(shader_key(raw))
    if sh:
        r["via"] = "shader"
        r["shaderFile"] = sh["file"]
        r["blendMode"] = sh["blendMode"]
        r["cull"] = sh["cull"]
        r["deform"] = sh["deform"]
        r["animated"] = sh["animated"]
        r["stageMaps"] = sh["stageMaps"]
        m = sh["map"]
        if not m:
            r["note"] = "shader has no image stage" if not sh["stageMaps"] else "shader uses only " + ", ".join(sh["stageMaps"])
            r["resolved"] = bool(sh["stageMaps"])  # $whiteimage etc. are engine images
            return r
        img, how = resolve_image(vfs, m)
        r["shaderMap"] = m
    else:
        r["via"] = "image"
        img, how = resolve_image(vfs, name)
    if img:
        r["image"] = vfs.info(img)[1]
        r["imagePack"] = vfs.info(img)[0]
        r["resolvedHow"] = how
        r["resolved"] = True
    else:
        r["note"] = "no shader and no .tga/.jpg found" if r["via"] == "image" else "shader map not found"
    return r


# --------------------------------------------------------------------------- skins
def parse_skin(text):
    surfs, attach, extra = {}, {}, []
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("//"):
            continue
        if "," not in line:
            extra.append(line)
            continue
        k, v = line.split(",", 1)
        k = k.strip().strip('"').lower()
        v = v.strip().strip('"').strip()
        if k.startswith("md3_"):
            attach[k] = v
        elif k.startswith("tag_"):
            continue
        else:
            surfs[k] = v
    return {"surfaces": surfs, "attachments": attach, "other": extra}


# --------------------------------------------------------------------------- model parsers
def cstr(b):
    return b.split(b"\0", 1)[0].decode("latin-1")


class ParseError(Exception):
    pass


def parse_md3(data):
    if data[:4] != b"IDP3":
        raise ParseError("bad ident %r" % data[:4])
    (ver,) = struct.unpack_from("<i", data, 4)
    name = cstr(data[8:72])
    flags, nF, nT, nS, nSk, oF, oT, oS, oE = struct.unpack_from("<9i", data, 72)
    frames = []
    for f in range(nF):
        v = struct.unpack_from("<10f16s", data, oF + f * 56)
        frames.append({"mins": v[0:3], "maxs": v[3:6], "name": cstr(v[10])})
    tags = [cstr(data[oT + t * 112: oT + t * 112 + 64]) for t in range(nT)] if nF else []
    surfs = []
    o = oS
    for s in range(nS):
        ident = data[o:o + 4]
        sname = cstr(data[o + 4:o + 68])
        sflags, snF, nSh, nV, nTr, oTr, oSh, oSt, oXyz, oEnd = struct.unpack_from("<10i", data, o + 68)
        shaders = [cstr(data[o + oSh + i * 68: o + oSh + i * 68 + 64]) for i in range(nSh)]
        idx = np.frombuffer(data, "<i4", nTr * 3, o + oTr).reshape(-1, 3)
        st = np.frombuffer(data, "<f4", nV * 2, o + oSt).reshape(-1, 2)
        xyzn = np.frombuffer(data, "<i2", snF * nV * 4, o + oXyz).reshape(snF, nV, 4)
        pos = xyzn[:, :, :3].astype(np.float32) / 64.0
        surfs.append({"name": sname, "shaders": shaders, "numVerts": nV, "numTris": nTr,
                      "indices": idx, "uv": st, "pos": pos})
        o += oEnd
    return {"format": "md3", "version": ver, "name": name, "numFrames": nF, "frames": frames,
            "tags": tags, "surfaces": surfs}


def parse_mdc(data):
    if data[:4] != b"IDPC":
        raise ParseError("bad ident %r" % data[:4])
    (ver,) = struct.unpack_from("<i", data, 4)
    name = cstr(data[8:72])
    flags, nF, nT, nS, nSk, oF, oTN, oT, oS, oE = struct.unpack_from("<10i", data, 72)
    frames = []
    for f in range(nF):
        v = struct.unpack_from("<10f16s", data, oF + f * 56)
        frames.append({"mins": v[0:3], "maxs": v[3:6], "name": cstr(v[10])})
    tags = [cstr(data[oTN + t * 64: oTN + t * 64 + 64]) for t in range(nT)]
    surfs = []
    o = oS
    for s in range(nS):
        sname = cstr(data[o + 4:o + 68])
        (sflags, nComp, nBase, nSh, nV, nTr, oTr, oSh, oSt, oXyz, oXyzC, oFB, oFC, oEnd) = \
            struct.unpack_from("<14i", data, o + 68)
        shaders = [cstr(data[o + oSh + i * 68: o + oSh + i * 68 + 64]) for i in range(nSh)]
        idx = np.frombuffer(data, "<i4", nTr * 3, o + oTr).reshape(-1, 3)
        st = np.frombuffer(data, "<f4", nV * 2, o + oSt).reshape(-1, 2)
        base = np.frombuffer(data, "<i2", nBase * nV * 4, o + oXyz).reshape(nBase, nV, 4)[:, :, :3].astype(np.float32) / 64.0
        comp = np.frombuffer(data, "<u4", nComp * nV, o + oXyzC).reshape(nComp, nV) if nComp else None
        fb = np.frombuffer(data, "<i2", nF, o + oFB)
        fc = np.frombuffer(data, "<i2", nF, o + oFC)
        pos = np.empty((nF, nV, 3), np.float32)
        for f in range(nF):
            p = base[fb[f]].copy()
            if fc[f] >= 0:
                c = comp[fc[f]]
                ofs = np.stack([(c & 255), (c >> 8) & 255, (c >> 16) & 255], 1).astype(np.float32)
                p += (ofs - MDC_MAX_OFS) * MDC_DIST_SCALE
            pos[f] = p
        surfs.append({"name": sname, "shaders": shaders, "numVerts": nV, "numTris": nTr,
                      "indices": idx, "uv": st, "pos": pos, "numBaseFrames": nBase, "numCompFrames": nComp})
        o += oEnd
    return {"format": "mdc", "version": ver, "name": name, "numFrames": nF, "frames": frames,
            "tags": tags, "surfaces": surfs}


def angle_vectors(pitch, yaw, roll):
    """Vectorised AngleVectors -> (forward, right, up); degrees in, arrays out."""
    p, y, r = (np.radians(a) for a in (pitch, yaw, roll))
    sp, cp, sy, cy, sr, cr = np.sin(p), np.cos(p), np.sin(y), np.cos(y), np.sin(r), np.cos(r)
    fwd = np.stack([cp * cy, cp * sy, -sp], -1)
    right = np.stack([-sr * sp * cy + cr * sy, -sr * sp * sy - cr * cy, -sr * cp], -1)
    up = np.stack([cr * sp * cy + sr * sy, cr * sp * sy - sr * cy, cr * cp], -1)
    return fwd, right, up


def parse_mds(data):
    if data[:4] != b"MDSW":
        raise ParseError("bad ident %r" % data[:4])
    (ver,) = struct.unpack_from("<i", data, 4)
    name = cstr(data[8:72])
    lodScale, lodBias = struct.unpack_from("<2f", data, 72)
    nF, nB, oF, oB, torsoParent, nS, oS, nT, oT, oE = struct.unpack_from("<10i", data, 80)
    bones = []
    for b in range(nB):
        bn = cstr(data[oB + b * 80: oB + b * 80 + 64])
        parent, tw, pdist, bflags = struct.unpack_from("<iffi", data, oB + b * 80 + 64)
        bones.append({"name": bn, "parent": parent, "torsoWeight": tw, "parentDist": pdist, "flags": bflags})
    fsize = 52 + nB * 12
    frames, frame_hdr, frame_bones = [], np.empty((nF, 13), np.float32), np.empty((nF, nB, 6), np.int16)
    for f in range(nF):
        base = oF + f * fsize
        frame_hdr[f] = np.frombuffer(data, "<f4", 13, base)
        frame_bones[f] = np.frombuffer(data, "<i2", nB * 6, base + 52).reshape(nB, 6)
        frames.append({"mins": tuple(frame_hdr[f, 0:3]), "maxs": tuple(frame_hdr[f, 3:6]), "name": ""})
    tags = []
    for t in range(nT):
        tn = cstr(data[oT + t * 72: oT + t * 72 + 64])
        tw, bi = struct.unpack_from("<fi", data, oT + t * 72 + 64)
        tags.append({"name": tn, "bone": bi})
    surfs = []
    o = oS
    for s in range(nS):
        sname = cstr(data[o + 4:o + 68])
        shader = cstr(data[o + 68:o + 132])
        (shIdx, minLod, ofsHeader, nV, oV, nTr, oTr, oCollapse, nBR, oBR, oEnd) = struct.unpack_from("<11i", data, o + 132)
        idx = np.frombuffer(data, "<i4", nTr * 3, o + oTr).reshape(-1, 3)
        uv = np.empty((nV, 2), np.float32)
        wcount = np.empty(nV, np.int32)
        wbone, wweight, woffset = [], [], []
        p = o + oV
        for v in range(nV):
            nx, ny, nz, s_, t_, nw, fixedParent, fixedDist = struct.unpack_from("<5fiif", data, p)
            uv[v] = (s_, t_)
            wcount[v] = nw
            p += 32
            for w in range(nw):
                bi, bw, ox, oy, oz = struct.unpack_from("<if3f", data, p)
                wbone.append(bi); wweight.append(bw); woffset.append((ox, oy, oz))
                p += 20
        boneRefs = list(np.frombuffer(data, "<i4", nBR, o + oBR))
        surfs.append({"name": sname, "shaders": [shader], "numVerts": nV, "numTris": nTr, "indices": idx,
                      "uv": uv, "wcount": wcount, "wbone": np.array(wbone, np.int32),
                      "wweight": np.array(wweight, np.float32), "woffset": np.array(woffset, np.float32).reshape(-1, 3),
                      "minLod": minLod, "boneRefs": [int(x) for x in boneRefs]})
        o += oEnd
    return {"format": "mds", "version": ver, "name": name, "numFrames": nF, "frames": frames,
            "tags": [t["name"] for t in tags], "tagBones": tags, "surfaces": surfs, "bones": bones,
            "torsoParent": torsoParent, "frameHdr": frame_hdr, "frameBones": frame_bones,
            "lodScale": lodScale, "lodBias": lodBias}


def mds_bones_for_frame(m, f):
    """R_CalcBone with torso frame == legs frame and identity torso axis (viewer pose)."""
    nB = len(m["bones"])
    fb = m["frameBones"][f].astype(np.float64) * (360.0 / 65536)
    mats = np.zeros((nB, 3, 3))
    trans = np.zeros((nB, 3))
    done = [False] * nB

    def calc(b):
        if done[b]:
            return
        par = m["bones"][b]["parent"]
        if par >= 0:
            calc(par)
        a = fb[b]
        fwd, right, up = angle_vectors(a[0], a[1], a[2])
        mats[b] = np.stack([fwd, -right, up])  # AnglesToAxis: axis[1] = -right
        if par >= 0:
            v, _, _ = angle_vectors(a[4], a[5], 0.0)  # shorts: angles[0..3] (3 = pad), ofsAngles[4..5]
            trans[b] = trans[par] + m["bones"][b]["parentDist"] * v
        else:
            trans[b] = m["frameHdr"][f, 10:13]
        done[b] = True

    for b in range(nB):
        calc(b)
    return mats, trans


def mds_skin_frame(m, surf, f, bones=None):
    mats, trans = bones or mds_bones_for_frame(m, f)
    out = np.zeros((surf["numVerts"], 3))
    wi = 0
    for v in range(surf["numVerts"]):
        for _ in range(surf["wcount"][v]):
            b = surf["wbone"][wi]
            out[v] += surf["wweight"][wi] * (mats[b] @ surf["woffset"][wi] + trans[b])
            wi += 1
    return out.astype(np.float32)


PARSERS = {".md3": parse_md3, ".mdc": parse_mdc, ".mds": parse_mds}


# --------------------------------------------------------------------------- categorisation
def categorize(path):
    p = path.lower()
    parts = p.split("/")
    sub = parts[2] if len(parts) > 3 else ""
    if p.startswith("models/players/"):
        return "characters", sub
    if p.startswith("models/weapons2/"):
        return "weapons", sub
    if p.startswith("models/mapobjects/"):
        return "mapobjects", sub
    if p.startswith(("models/powerups/", "models/ammo/")):
        return "items", parts[1] + ("/" + sub if sub else "")
    if p.startswith(("models/gibs/", "models/shards/")):
        return "gibs-debris", parts[1]
    if p.startswith("models/furniture/"):
        return "furniture", sub
    if p.startswith("models/flags/"):
        return "flags", ""
    return "other", parts[1] if len(parts) > 1 else ""


def menu_model_refs(vfs):
    """asset_model references from ui/*.menu files in the effective set."""
    refs = defaultdict(set)
    for k in vfs.files:
        if k.startswith("ui/") and k.endswith(".menu"):
            txt = vfs.read(k).decode("latin-1")
            for m in re.finditer(r'asset_model\s+"?([^"\s]+)"?', txt, re.I):
                refs[m.group(1).replace("\\", "/")].add(vfs.info(k)[1])
    return refs


def resolve_model_ref(vfs, ref):
    """Engine model lookup: for .md3 requests try .mdc first, then .md3."""
    base, ext = os.path.splitext(ref)
    cands = [base + ".mdc", base + ".md3"] if ext.lower() == ".md3" else [ref]
    for c in cands:
        if vfs.has(c):
            return vfs.info(c)[1]
    return None


# --------------------------------------------------------------------------- export helpers
class BinWriter:
    def __init__(self):
        self.buf = io.BytesIO()

    def add(self, arr, dtype):
        a = np.ascontiguousarray(arr, dtype=dtype)
        pad = (-self.buf.tell()) % 4
        self.buf.write(b"\0" * pad)
        off = self.buf.tell()
        self.buf.write(a.tobytes())
        return {"offset": off, "count": int(a.size), "type": np.dtype(dtype).name}


def safe_rel(path):
    return path.lower().replace(":", "_")


def export_texture(vfs, img_path, done, stats):
    """Returns (web path relative to OUT, width, height, hasAlpha) or None."""
    key = img_path.lower()
    if key in done:
        return done[key]
    raw = vfs.read(img_path)
    base = os.path.splitext(safe_rel(img_path))[0]
    try:
        im = Image.open(io.BytesIO(raw))
        im.load()
        w, h = im.size
        alpha = im.mode in ("RGBA", "LA") or "transparency" in im.info
        if img_path.lower().endswith(".jpg"):
            rel = "data/tex/" + base + ".jpg"
            dst = os.path.join(OUT, rel)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            with open(dst, "wb") as fh:
                fh.write(raw)
        else:
            rel = "data/tex/" + base + ".png"
            dst = os.path.join(OUT, rel)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            if im.mode not in ("RGB", "RGBA"):
                im = im.convert("RGBA" if alpha else "RGB")
            im.save(dst, optimize=False)
        res = {"url": rel, "w": w, "h": h, "alpha": bool(alpha), "mode": im.mode}
        stats["textures"] += 1
    except Exception as e:  # noqa: BLE001
        res = {"url": None, "error": "%s: %s" % (type(e).__name__, e)}
        stats["textureErrors"].append({"image": img_path, "error": res["error"]})
    done[key] = res
    return res


def bounds_check(pos, frame):
    if max(abs(x) for x in list(frame["mins"]) + list(frame["maxs"])) >= 9999 or             any(lo > hi for lo, hi in zip(frame["mins"], frame["maxs"])):
        return None  # placeholder bounds (+/-99999, or inverted 128/-128); nothing to compare against
    mn, mx = pos.reshape(-1, 3).min(0), pos.reshape(-1, 3).max(0)
    return float(max(np.abs(mn - np.array(frame["mins"])).max(), np.abs(mx - np.array(frame["maxs"])).max()))


# --------------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-export", action="store_true")
    ap.add_argument("--only", help="substring filter on model path (debug)")
    args = ap.parse_args()
    t0 = time.time()

    vfs = VFS(MAIN, PACKS)
    shaders, dupShaders, shaderFiles = load_shaders(vfs)
    menu_refs = menu_model_refs(vfs)
    menu_resolved = {}
    for ref, menus in menu_refs.items():
        menu_resolved[ref] = {"resolved": resolve_model_ref(vfs, ref), "menus": sorted(menus)}
    ui_models = {v["resolved"].lower(): ref for ref, v in menu_resolved.items() if v["resolved"]}

    # skins grouped per folder
    skins_by_dir = defaultdict(dict)
    for k, (p, real) in vfs.files.items():
        if k.endswith(".skin"):
            skins_by_dir[os.path.dirname(k)][os.path.basename(k)] = (real, p)

    models = sorted((real for k, (p, real) in vfs.files.items() if k.endswith(MODEL_EXT)), key=str.lower)
    if args.only:
        models = [m for m in models if args.only.lower() in m.lower()]

    inventory, parse_errors = [], []
    tex_done, stats = {}, {"textures": 0, "textureErrors": [], "bytes": 0}
    unresolved = []
    mds_checks = []

    for mi, path in enumerate(models):
        pack, real = vfs.info(path)
        ext = os.path.splitext(path)[1].lower()
        cat, sub = categorize(path)
        entry = {"path": real, "pack": pack, "format": ext[1:], "category": cat, "subcategory": sub,
                 "size": vfs.zips[pack].getinfo(real).file_size,
                 "overrides": vfs.shadowed.get(path.lower(), [])}
        if path.lower() in ui_models:
            entry["category"] = "ui"
            entry["subcategory"] = "main menu" if any("main.menu" in m.lower() for m in menu_resolved[ui_models[path.lower()]]["menus"]) else "menus"
            entry["menuRef"] = ui_models[path.lower()]
            entry["menus"] = menu_resolved[ui_models[path.lower()]]["menus"]
        try:
            m = PARSERS[ext](vfs.read(path))
        except Exception as e:  # noqa: BLE001
            entry["error"] = "%s: %s" % (type(e).__name__, e)
            parse_errors.append({"path": real, "error": entry["error"]})
            inventory.append(entry)
            continue

        entry.update({"name": m["name"], "version": m["version"], "numFrames": m["numFrames"],
                      "tags": m["tags"], "numSurfaces": len(m["surfaces"]),
                      "numVerts": int(sum(s["numVerts"] for s in m["surfaces"])),
                      "numTris": int(sum(s["numTris"] for s in m["surfaces"]))})
        if m["frames"]:
            entry["bounds"] = [list(map(float, m["frames"][0]["mins"])), list(map(float, m["frames"][0]["maxs"]))]
            names = [f["name"] for f in m["frames"] if f["name"]]
            if names:
                entry["frameNames"] = sorted(set(names))[:12]
        if ext == ".mds":
            entry["numBones"] = len(m["bones"])
            entry["torsoParent"] = m["torsoParent"]

        # skins in the same folder: <modelbase>_*.skin
        d = os.path.dirname(path.lower())
        mbase = os.path.splitext(os.path.basename(path.lower()))[0]
        my_skins = {fn: v for fn, v in skins_by_dir.get(d, {}).items() if fn.startswith(mbase + "_")}
        skins = {}
        for fn in sorted(my_skins):
            sreal, spack = my_skins[fn]
            sk = parse_skin(vfs.read(sreal).decode("latin-1"))
            skins[fn[len(mbase) + 1:-5]] = {"file": sreal, "pack": spack, **sk}

        surfaces = []
        for s in m["surfaces"]:
            mats = [resolve_material(vfs, shaders, sh) for sh in s["shaders"]]
            se = {"name": s["name"], "numVerts": s["numVerts"], "numTris": s["numTris"], "shaders": mats}
            if ext == ".mdc":
                se["numBaseFrames"] = s["numBaseFrames"]
                se["numCompFrames"] = s["numCompFrames"]
            if ext == ".mds":
                se["minLod"] = s["minLod"]
                se["numBoneRefs"] = len(s["boneRefs"])
            # skin overrides
            sko = {}
            for sname, sk in skins.items():
                if s["name"].lower() in sk["surfaces"]:
                    sko[sname] = resolve_material(vfs, shaders, sk["surfaces"][s["name"].lower()])
            if sko:
                se["skins"] = sko
            surfaces.append(se)
            # unresolved bookkeeping: a surface counts as missing only if neither its own shader nor
            # its default skin resolves (characters rely on skins; their embedded names are often stale)
            own_ok = all(x["resolved"] for x in mats) if mats else False
            def_skin = sko.get("default") or (next(iter(sko.values())) if sko else None)
            if not own_ok:
                unresolved.append({"model": real, "surface": s["name"], "ref": ", ".join(x["name"] for x in mats) or "(none)",
                                   "coveredBySkin": bool(def_skin and def_skin["resolved"]),
                                   "note": "; ".join(x["note"] or "" for x in mats)})
            for sname, r in sko.items():
                if not r["resolved"]:
                    unresolved.append({"model": real, "surface": s["name"], "ref": r["name"], "skin": sname,
                                       "coveredBySkin": False, "note": r["note"]})
        entry["surfaces"] = surfaces
        if skins:
            entry["skins"] = {k: {"file": v["file"], "pack": v["pack"], "attachments": v["attachments"],
                                  "other": v["other"]} for k, v in skins.items()}
        own = [x for s in surfaces for x in s["shaders"]]
        entry["texturesResolved"] = all(x["resolved"] for x in own) if own else False
        if skins:
            dk = "default" if "default" in skins else sorted(skins)[0]
            entry["defaultSkin"] = dk
            entry["skinResolved"] = all(s.get("skins", {}).get(dk, {"resolved": True})["resolved"] for s in surfaces)
        entry["effectiveResolved"] = all(
            (s.get("skins", {}).get(entry.get("defaultSkin")) or {"resolved": all(x["resolved"] for x in s["shaders"])})["resolved"]
            for s in surfaces)

        # ---- validation of decoded geometry against stored frame bounds
        if ext in (".md3", ".mdc") and m["numFrames"]:
            errs = []
            for f in sorted(set([0, m["numFrames"] // 2, m["numFrames"] - 1])):
                allp = np.concatenate([s["pos"][f] for s in m["surfaces"]]) if m["surfaces"] else np.zeros((1, 3))
                errs.append(bounds_check(allp, m["frames"][f]))
            errs = [e for e in errs if e is not None]
            entry["boundsError"] = round(max(errs), 4) if errs else None
        if ext == ".mds" and m["numFrames"]:
            bones0 = mds_bones_for_frame(m, 0)
            allp = np.concatenate([mds_skin_frame(m, s, 0, bones0) for s in m["surfaces"]])
            be = bounds_check(allp, m["frames"][0])
            entry["boundsError"] = None if be is None else round(be, 4)
            mds_checks.append((real, entry["boundsError"]))

        # ---- export
        if not args.no_export:
            bw = BinWriter()
            meta = {"path": real, "format": ext[1:], "numFrames": m["numFrames"], "surfaces": []}
            for s, se in zip(m["surfaces"], surfaces):
                idx = s["indices"][:, [0, 2, 1]]  # Quake winding (CW front) -> glTF/three (CCW front)
                sm = {"name": s["name"], "numVerts": s["numVerts"],
                      "index": bw.add(idx, "<u4" if s["numVerts"] > 65535 else "<u2"),
                      "uv": bw.add(s["uv"], "<f4")}
                if ext == ".mds":
                    sm["wcount"] = bw.add(s["wcount"], "<u1")
                    sm["wbone"] = bw.add(s["wbone"], "<u1")
                    sm["wweight"] = bw.add(s["wweight"], "<f4")
                    sm["woffset"] = bw.add(s["woffset"], "<f4")
                else:
                    sm["pos"] = bw.add(s["pos"], "<f4")
                # materials: own + skins, with exported texture urls
                def tex_of(r):
                    if r and r.get("image"):
                        t = export_texture(vfs, r["image"], tex_done, stats)
                        return {**r, "tex": t}
                    return r
                sm["materials"] = [tex_of(r) for r in se["shaders"]]
                if se.get("skins"):
                    sm["skins"] = {k: tex_of(v) for k, v in se["skins"].items()}
                meta["surfaces"].append(sm)
            if ext == ".mds":
                meta["bones"] = [{"name": b["name"], "parent": b["parent"], "parentDist": b["parentDist"],
                                  "flags": b["flags"], "torsoWeight": b["torsoWeight"]} for b in m["bones"]]
                meta["frameParentOffset"] = bw.add(m["frameHdr"][:, 10:13], "<f4")
                meta["frameBones"] = bw.add(m["frameBones"][:, :, [0, 1, 2, 4, 5]], "<i2")  # pitch yaw roll ofsPitch ofsYaw
                meta["tagBones"] = m["tagBones"]
            meta["frameBounds"] = [[list(map(float, f["mins"])), list(map(float, f["maxs"]))] for f in m["frames"]]
            if entry.get("skins"):
                meta["defaultSkin"] = entry["defaultSkin"]
            rel = "data/models/" + safe_rel(real)
            dst = os.path.join(OUT, rel)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            data = bw.buf.getvalue()
            with open(dst + ".bin", "wb") as fh:
                fh.write(data)
            meta["bin"] = os.path.basename(dst) + ".bin"
            with open(dst + ".json", "w", encoding="utf-8") as fh:
                json.dump(meta, fh, separators=(",", ":"))
            entry["data"] = rel + ".json"
            entry["binBytes"] = len(data)
            stats["bytes"] += len(data)
        inventory.append(entry)
        if mi % 50 == 0:
            print("[%4d/%d] %s  (%.0fs)" % (mi, len(models), real, time.time() - t0), flush=True)

    # ---- write inventory + summary
    fmt_counts = Counter(e["format"] for e in inventory)
    cat_counts = Counter(e["category"] for e in inventory)
    cat_fmt = Counter((e["category"], e["format"]) for e in inventory)
    inv = {
        "generated": time.strftime("%Y-%m-%d %H:%M:%S"),
        "packs": PACKS,
        "packNote": "retail packs only, in engine load order; later pack wins for the same lowercase virtual path. "
                    "game-sp/main/sp_z_menu_refresh.pk3 (menu refresh mod) and loose scripts/*.mtr (Rend2) are not included.",
        "counts": {"models": len(inventory), "byFormat": dict(fmt_counts), "byCategory": dict(cat_counts),
                   "shaders": len(shaders), "shaderFiles": len(shaderFiles), "duplicateShaderNames": len(dupShaders),
                   "texturesExported": stats["textures"], "geometryBytes": stats["bytes"]},
        "menuModelRefs": menu_resolved,
        "parseErrors": parse_errors,
        "textureErrors": stats["textureErrors"],
        "unresolved": unresolved,
        "models": inventory,
    }
    with open(os.path.join(OUT, "inventory.json"), "w", encoding="utf-8") as fh:
        json.dump(inv, fh, indent=1)
    write_summary(inv, cat_fmt, mds_checks)
    print("done: %d models, %d textures, %.1f MB geometry, %.0fs" % (
        len(inventory), stats["textures"], stats["bytes"] / 1e6, time.time() - t0))


def write_summary(inv, cat_fmt, mds_checks):
    c = inv["counts"]
    L = []
    L.append("# RTCW SP model inventory\n")
    L.append("Generated %s by `tools/rtcw_models.py` from the retail packs (%s). %s\n" % (
        inv["generated"], ", ".join(inv["packs"]), inv["packNote"]))
    L.append("## Counts\n")
    L.append("- Models: **%d** (%s)" % (c["models"], ", ".join("%s %d" % kv for kv in sorted(c["byFormat"].items()))))
    L.append("- Shader scripts: %d files, %d shader names (%d duplicate names; first definition used)" % (
        c["shaderFiles"], c["shaders"], c["duplicateShaderNames"]))
    L.append("- Textures exported for the viewer: %d; geometry: %.1f MB\n" % (c["texturesExported"], c["geometryBytes"] / 1e6))
    L.append("| Category | md3 | mdc | mds | total |\n|---|---:|---:|---:|---:|")
    for cat in sorted(c["byCategory"]):
        L.append("| %s | %d | %d | %d | %d |" % (cat, cat_fmt[(cat, "md3")], cat_fmt[(cat, "mdc")], cat_fmt[(cat, "mds")], c["byCategory"][cat]))
    models = inv["models"]
    L.append("\n## Texture resolution\n")
    ok = sum(1 for m in models if m.get("effectiveResolved"))
    L.append("- Models whose effective textures all resolve (own shader, or default skin where one exists): **%d / %d**" % (ok, len(models)))
    fb = Counter()
    for m in models:
        for s in m.get("surfaces", []):
            for r in s["shaders"] + list(s.get("skins", {}).values()):
                if r.get("resolvedHow"):
                    fb[(r["via"], r["resolvedHow"])] += 1
    L.append("- Resolution paths (surface references): " + ", ".join("%s/%s %d" % (a, b, n) for (a, b), n in sorted(fb.items())))
    L.append("  - `fallback-jpg` means the model asks for `.tga` but the pack only has `.jpg` (the engine does the same swap).")
    unr = inv["unresolved"]
    hard = [u for u in unr if not u["coveredBySkin"]]
    soft = [u for u in unr if u["coveredBySkin"]]
    L.append("- Unresolved references: %d that matter, plus %d embedded names that are stale but replaced by a resolving skin.\n" % (len(hard), len(soft)))
    if hard:
        L.append("| Model | Surface | Skin | Reference | Note |\n|---|---|---|---|---|")
        for u in hard:
            L.append("| `%s` | %s | %s | `%s` | %s |" % (u["model"], u["surface"], u.get("skin", ""), u["ref"], u["note"]))
    L.append("\n## Main-menu model references\n")
    for ref, v in sorted(inv["menuModelRefs"].items()):
        L.append("- `%s` -> `%s` (%s)" % (ref, v["resolved"] or "NOT FOUND", ", ".join(v["menus"])))
    L.append("\n## Parsing\n")
    if inv["parseErrors"]:
        for e in inv["parseErrors"]:
            L.append("- `%s`: %s" % (e["path"], e["error"]))
    else:
        L.append("- Every model file parsed (MD3 v15, MDC v2, MDS v4).")
    if inv["textureErrors"]:
        for e in inv["textureErrors"]:
            L.append("- Texture `%s`: %s" % (e["image"], e["error"]))
    chk = [(m["boundsError"], m["path"]) for m in models if m.get("boundsError") is not None]
    nob = [m["path"] for m in models if "boundsError" in m and m["boundsError"] is None]
    good = sum(1 for e, _ in chk if e < 0.1)
    L.append("- Decode check: decoded vertices compared with each file's stored frame bounds (MD3/MDC: first, middle, "
             "last frame; MDS: frame 0 skinned with the engine bone math). %d / %d within 0.1 unit; %d files store "
             "placeholder bounds (+/-99999 or inverted 128/-128) and cannot be checked." % (good, len(chk), len(nob)))
    L.append("- Outliers (game units): " + ", ".join("`%s` %.2f" % (p, e) for e, p in sorted(chk, reverse=True) if e >= 0.25))
    with open(os.path.join(OUT, "inventory-summary.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(L) + "\n")


if __name__ == "__main__":
    sys.exit(main())
