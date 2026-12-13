"""Add a "HUD Style" row (cg_hudStyle: Sigil 1 / Classic 0) to the View page of Options and in-game Options
(2026-12-01). Copies the existing "Cursor Hints" row, places it on the next free row (y 327.111) and inserts it
before the page's PREVIOUS button so keyboard order stays top to bottom. Idempotent."""
import os, re

UI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "source", "ui")

def block_at(t, idx):
    """itemDef block (start, end) that contains idx"""
    s = t.rfind("itemDef", 0, idx)
    i = t.index("{", s) + 1
    depth = 1
    while depth:
        depth += {"{": 1, "}": -1}.get(t[i], 0)
        i += 1
    return s, i

for name in ("options.menu", "ingame_options.menu"):
    p = os.path.join(UI, name)
    t = open(p, "rb").read().decode("latin-1")
    if '"cg_hudStyle"' in t:
        print(name, "already has HUD Style")
        continue
    nl = "\r\n" if "\r\n" in t else "\n"
    s, e = block_at(t, t.index('text "Cursor Hints"'))
    row = t[s:e]
    page = re.search(r"\bname\s+(sigil_page_\d+)", row).group(1)
    row = row.replace('text "Cursor Hints"', 'text "HUD Style"')
    row = re.sub(r"\brect\s+16\s+[\d.]+\s+400\s+21\.333", "rect 16 327.111 400 21.333", row)
    row = re.sub(r'cvar\s+"cg_cursorHints"', 'cvar "cg_hudStyle"', row)
    row = re.sub(r"cvarFloatList\s*\{[^}]*\}", 'cvarFloatList { "Sigil" 1 "Classic" 0 }', row)
    # insert before this page's PREVIOUS button
    k = [m.start() for m in re.finditer(r'text\s+"<  PREVIOUS"', t)]
    target = None
    for ki in k:
        bs, be = block_at(t, ki)
        if page in t[bs:be]:
            target = bs
    assert target is not None, name
    t = t[:target] + row + nl + t[target:]
    open(p, "wb").write(t.encode("latin-1"))
    print(name, "added HUD Style on", page)
