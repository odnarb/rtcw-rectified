"""Sigil reader menus (2026-12-01): notebook, clipboard documents and the three books.

Reads the retail menus from game-sp/main/sp_pak1.pk3 and writes Sigil versions to source/ui:
  notebook.menu   ("notebook")  per-map notes, maps and portraits on a clean paper spread
  clipboard.menu  ("clipboard") one copy of each source text, set by the native dispatch reader
  bookv.menu / bookp.menu / bookz.menu  ("hbook1".."hbook3") readable books on the paper spread

What changes: the parchment/binder backgrounds and page-turn corner art are replaced by
  - the Sigil backdrop over the paused game (refresh_dim + mist tiles + vignette, painted by name),
  - a clean paper spread (gfx/sigil/reader/spread.png, Build-ReaderArt.py) or a brass clipboard,
  - a brass caps label above and Sigil text buttons below (font 8 buttons get the brass focus band).
What is kept: retail content (text files, notes, maps, portraits, letters), its groups,
cvarTests, show/hide scripts and actions. Maps move as a block. Books use separate note and body areas.
The first item is deliberately not named refresh_*, so the menu stays on the centred 4:3 layout (no
left-rail canvas): this works unchanged at 5:4, 4:3 and wide screens.
"""
import os, re, sys, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
PAK = os.path.join(ROOT, "game-sp", "main", "sp_pak1.pk3")
OUT = os.path.join(HERE, "source", "ui")

IVORY = "0.906 0.875 0.808"
BRASS = "0.827 0.667 0.376"

# spread: retail 600x420 at (20,30) -> scale S at (X0,Y0), centred on 640x480
S = 400.0 / 420.0
SW, SH = 600 * S, 420 * S
X0, Y0 = 320 - SW / 2, 34.0
# spread.png: 1024x512 canvas, paper 643x450 centred (Build-ReaderArt.py)
ART_W, ART_H = SW * 1024 / 643, SH * 512 / 450
ART_X, ART_Y = 320 - ART_W / 2, Y0 + SH / 2 - ART_H / 2
NAV_Y = 443.0

def f(v):
    return ("%.3f" % v).rstrip("0").rstrip(".")

def strip_comments(t):
    return re.sub(r"//[^\n]*", "", t.replace("\r", ""))

def balanced(t, start):
    """index just past the brace block that opens at or after start"""
    i = t.index("{", start) + 1
    depth = 1
    while depth:
        c = t[i]
        if c == "{": depth += 1
        elif c == "}": depth -= 1
        i += 1
    return i

def parse(text):
    t = strip_comments(text)
    m = t.index("menuDef")
    first = t.find("itemDef", m)
    header = t[m:first]
    items = []
    pos = first
    while True:
        k = t.find("itemDef", pos)
        if k < 0:
            break
        end = balanced(t, k)
        items.append(t[t.index("{", k) + 1:end - 1])
        pos = end
    def block(key):
        mm = re.search(r"\b" + key + r"\s*\{", header, re.I)
        if not mm:
            return ""
        e = balanced(header, mm.start())
        return header[mm.start():e]
    name = re.search(r'\bname\s+"?([^"\s]+)"?', header).group(1)
    rect = [float(v) for v in re.search(r"\brect\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)", header).groups()]
    return name, rect, block("onOpen"), block("onESC"), items

def field(body, key):
    mm = re.search(r"\b" + key + r"\s+(\"[^\"]*\"|\S+)", body, re.I)
    return mm.group(1).strip('"') if mm else None

def transform(body, ox, oy, s, x0, y0):
    """move/scale a content item: (x - ox) * s + x0"""
    def rect(mm):
        x, y, w, h = (float(v) for v in mm.groups())
        return "rect %s %s %s %s" % (f((x - ox) * s + x0), f((y - oy) * s + y0), f(w * s), f(h * s))
    body = re.sub(r"\brect\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)", rect, body)
    for key in ("textscale", "textalignx", "textaligny"):
        body = re.sub(r"\b(" + key + r")\s+([-\d.]+)", lambda mm: "%s %s" % (mm.group(1), f(float(mm.group(2)) * s)), body, flags=re.I)
    return body.strip("\n")

def item(lines):
    return "itemDef {\n" + "\n".join(" " + l for l in lines if l) + "\n}\n"

def backdrop(dim):
    return "".join([
        item(["name reader_base", "rect 0 0 0 0", "visible 1", "decoration"]),  # first item: keeps the centred layout
        item(["name refresh_dim", "rect 0 0 640 480", "style WINDOW_STYLE_FILLED", "backcolor 0 0 0 %s" % dim, "visible 1", "decoration"]),
        item(["name refresh_tile_a", "style WINDOW_STYLE_SHADER", "rect 0 0 640 480", 'background "refresh/mist_a"', "forecolor 1 1 1 0.22", "visible 1", "decoration"]),
        item(["name refresh_tile_b", "style WINDOW_STYLE_SHADER", "rect 0 0 640 480", 'background "refresh/mist_b"', "forecolor 1 1 1 0.1", "visible 1", "decoration"]),
        item(["name refresh_stretch_vignette", "style WINDOW_STYLE_SHADER", "rect 0 0 640 480", 'background "refresh/vignette"', "forecolor 1 1 1 1", "visible 1", "decoration"]),
    ])

def reader_heading():
    # Uses live page state and the briefing cache rather than hard-coded mission names.
    return item(["name reader_label", "rect 34 0 572 34", "ownerdraw 994", "visible 1", "decoration"])

def label(text, y=14.0):
    return item(["name reader_label", "type ITEM_TYPE_TEXT", "rect 0 %s 640 14" % f(y), "textalign 1", "textalignx 320", "textaligny 10.36",
                 "textfont 9", "textscale 0.222222", "forecolor %s 1" % BRASS, 'text "%s"' % text, "visible 1", "decoration"])

def hint(text, y):
    return item(["name reader_hint", "type ITEM_TYPE_TEXT", "rect 0 %s 640 14.222" % f(y), "textalign 1", "textalignx 320", "textaligny 9.631",
                 "textfont 7", "textscale 0.166667", "forecolor %s 0.55" % IVORY, 'text "%s"' % text, "visible 1", "decoration"])

def button(name, text, x, w, action, group=None, visible="1", y=NAV_Y):
    text = {"reader_prev": "<  PREVIOUS", "reader_next": "NEXT  >"}.get(name, text)
    return item(["name %s" % name, "group %s" % group if group else "", "type ITEM_TYPE_BUTTON", "rect %s %s %s 26.667" % (f(x), f(y), f(w)),
                 "textalign 1", "textalignx %s" % f(w / 2), "textaligny 17.1", "textfont 8", "textscale 0.247",
                 "forecolor %s 0.85" % IVORY, 'text "%s"' % text, "style 0", "border 0", "visible %s" % visible, "action %s" % action])

def spread(height=SH):
    return item(["name reader_spread", "style WINDOW_STYLE_SHADER", "rect %s %s %s %s" % (f(ART_X), f(Y0 + (SH - ART_H) * .5 * height / SH), f(ART_W), f(ART_H * height / SH)),
                 'background "sigil/reader_spread"', "forecolor 1 1 1 1", "visible 1", "decoration"])

def header(name, on_open, on_esc, extra=()):
    lines = ['name "%s"' % name, "visible 0", "fullscreen 0", "rect 0 0 640 480", "focusColor 1 .949 .835 1",
             "disableColor %s .22" % IVORY, "style 0", "border 0"]
    if on_open: lines.append(on_open)
    if on_esc: lines.append(on_esc)
    lines += list(extra)
    return "menuDef {\n" + "\n".join(" " + l for l in lines) + "\n"

def write(fname, comment, menu_text):
    text = '#include "ui/menudef.h"\n// ' + comment + "\n// Generated by project/menu-refresh/Build-ReaderMenus.py from the retail " + fname + ".\n{\n" + menu_text + "}\n}\n"
    open(os.path.join(OUT, fname), "w", newline="\r\n").write(text)

def build_notebook(z):
    name, rect, on_open, on_esc, items = parse(z.read("ui/notebook.menu").decode("latin-1"))
    drop = {"background", "button_prev", "button_last", "button_close", "button_next"}
    flip = 'play "sound/notebook/book_pageflip.wav"; hide debrief;'
    out = [backdrop("0.78"), spread(376), reader_heading()]
    kept = 0
    for b in items:
        if field(b, "name") in drop or '"escape1"' in b:  # Native spreads use the full briefing.
            continue
        ox = 20 + (9 if re.match(r"check\d", field(b, "name") or "") else 0)  # objective ticks clear the text
        body = transform(b, ox, 30, S, X0, Y0)
        # Keep the line width and type size. Reserve a safe band below the controls.
        def inset(m):
            x, y, w, h = map(float, m.groups())
            return "rect %s %s %s %s" % (f(x), f(Y0 + (y - Y0) * .94), f(w), f(h * .94))
        body = re.sub(r"\brect\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)", inset, body)
        # Retail never shipped the handwriting font (no handwritingFont asset is registered), so this text
        # was invisible. Use the Sigil body face (font 6, Source Sans 3 Medium) in dark ink instead.
        body = re.sub(r"\btextfont\s+UI_FONT_HANDWRITING", "textfont 6", body)
        body = re.sub(r"\bforecolor\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)",
                      lambda mm: "forecolor %s %s %s %s" % (mm.group(1), mm.group(2), mm.group(3), f(max(float(mm.group(4)), 0.88))), body) \
            if "textfont 6" in body else body
        # A number of map images were focusable despite having no button action.
        if not re.search(r"\bdecoration\b", body, re.I):
            body += "\n decoration"
        out.append("itemDef {\n" + body + "\n}\n")
        kept += 1
    for page in (1, 2):
        out.append(item(["name escape_notes", "group page%d" % page, "rect 0 34 640 376",
                         'cvarTest "mapname"', 'showcvar { "escape1" }', 'ownerdraw 997', "visible 0", "decoration"]))
    out += [item(["name reader_insert", "group page2", "rect 0 34 640 376", "ownerdraw 995", "visible 0", "decoration"]),
            button("reader_prev", "PREVIOUS", X0, 150, '{ %s showpage "-1" }' % flip, y=420),
            button("reader_close", "CLOSE", 320 - 75, 150, '{ play "sound/notebook/book_close.wav"; close notebook }', y=420),
            button("reader_next", "NEXT", X0 + SW - 150, 150, "{ %s showpage 1 }" % flip, y=420)]
    write("notebook.menu", "Sigil notebook: per-map notes, maps and portraits on a clean paper spread over the paused game. Left/Right turn pages.",
          header(name, on_open, on_esc) + "".join(out))
    return kept

def build_book(z, fname):
    name, rect, on_open, on_esc, items = parse(z.read("ui/" + fname).decode("latin-1"))
    out = [backdrop("0.78"), spread(), reader_heading()]
    kept = 0
    for b in items:
        n = field(b, "name") or ""
        grp = field(b, "group")
        vis = field(b, "visible") or "1"
        if n == "background" or (name == "hbook3" and grp == "page3"):  # unreachable placeholders
            continue
        if re.match(r"b_(next|prev)\d+$", n):
            nxt = n.startswith("b_next")
            act = re.search(r"\baction\s*\{[^}]*\}", b).group(0)[len("action"):].strip()
            if not re.search(r"\bshow\s+page\d+", act):  # retail final Next only plays a sound
                continue
            x = X0 + SW - 150 if nxt else X0
            out.append(button("reader_" + ("next" if nxt else "prev"), "NEXT" if nxt else "PREVIOUS", x, 150, act, grp, vis))
            continue
        path = field(b, "textfile")
        if path and name in ("hbook2", "hbook3"):
            # Retail handwriting isn't registered. Keep the journal and main report
            # as live text files, giving each leaf the same usable line length.
            x = (66 if name == "hbook3" else 80) + (0 if n.endswith("a") else 286)
            common = ["name " + n, "group " + grp, "visible " + vis, "decoration"]
            if name == "hbook2" and field(b, "textfont") == "UI_FONT_HANDWRITING":
                # The report's red annotations are padded with blank lines to
                # overprint a different font. Set them apart at the foot of the
                # corresponding leaf, preserving every line and paragraph break.
                notes = z.read(path).decode("ascii").strip()
                if '"' in notes:
                    raise ValueError("Unescaped menu quote in " + path)
                blocks = re.split(r"\n\s*\n", notes)
                rows = [block.splitlines() for block in blocks]
                height = 10.5 * sum(map(len, rows)) + 4 * (len(rows) - 1)
                y = 417 - height
                out.append(item(common + ["style WINDOW_STYLE_FILLED", "backcolor .45 .14 .09 .65",
                                          "rect %s %s 1 %s" % (x, f(y), f(height))]))
                for lines in rows:
                    for line in lines:
                        out.append(item(common + ["type ITEM_TYPE_TEXT", "textfont 7", "textscale .18",
                                                  "rect %s %s 214 10.5" % (x + 7, f(y)), "textaligny 8",
                                                  "forecolor .38 .10 .06 1", 'text "%s"' % line.strip()]))
                        y += 10.5
                    y += 4
            else:
                # Keep the report's 25-line leaf at a 12-unit line advance or
                # less, leaving room for both notes on the third spread.
                y, scale = (64, ".19") if name == "hbook3" else (56, ".17")
                out.append(item(common + ["type ITEM_TYPE_TEXT", "rect %s %s 222 354" % (x, y),
                                          'textfile "%s"' % path, "textfont 6", "textscale " + scale,
                                          "forecolor .12 .10 .08 .96", "autowrapped"]))
        else:
            out.append("itemDef {\n" + transform(b, 20, 30, S, X0, Y0) + "\n}\n")
        kept += 1
    out += [button("reader_close", "CLOSE", 320 - 75, 150, '{ play "sound/notebook/book_close.wav"; close %s }' % name)]
    write(fname, "Sigil book reader: the book's pages on a clean paper spread over the game.", header(name, on_open, on_esc) + "".join(out))
    return kept

def build_clipboard(z):
    name, rect, on_open, on_esc, items = parse(z.read("ui/clipboard.menu").decode("latin-1"))
    # Hidden source records keep the shipped group keys and original text. The
    # reader resolves cg_clipboardName directly, avoiding the double print pass.
    out = [backdrop("0.78"),
           item(["name reader_board", "style WINDOW_STYLE_SHADER", "rect 110 14 420 420",
                 'background "sigil/reader_board"', "forecolor 1 1 1 1", "visible 1", "decoration"])]
    files = set()
    for b in items:
        path = field(b, "textfile")
        key = field(b, "group") or field(b, "name")
        if not path or (key, path) in files:
            continue
        files.add((key, path))
        kind = "training" if "/training" in path else "dispatch"
        if path.endswith("kobra_checkb.txt"):
            kind = "steps"
        elif "letter1" in next((a for a in items if field(a, "group") == key and field(a, "background")), ""):
            kind = "letter"
        out.append(item(["name " + key, "group " + kind, "rect 0 0 0 0",
                         'textfile "%s"' % path, "visible 0", "decoration"]))
    out += [item(["name reader_document", "rect 110 14 420 420", "ownerdraw 996", "visible 1", "decoration"]),
            hint("PRESS ANY KEY TO CLOSE", 442)]
    write("clipboard.menu", "Dispatch reader. Native text layout uses the original clipboard keys and files.",
          header(name, 'onOpen { play "sound/clipboard/pickup.wav" }', on_esc) + "".join(out))
    return len(files)

if __name__ == "__main__":
    z = zipfile.ZipFile(PAK)
    print("notebook items kept", build_notebook(z))
    print("clipboard items kept", build_clipboard(z))
    for fn in ("bookv.menu", "bookp.menu", "bookz.menu"):
        print(fn, "items kept", build_book(z, fn))
