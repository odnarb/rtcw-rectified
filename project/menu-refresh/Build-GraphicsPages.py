"""Regenerate the Graphics pages of system.menu and ingame_system.menu (2026-12-01).

Pages: 0 Display, 1 Quality, 2 Advanced, 4 Driver (sub-page of Advanced); 3 is Sound (untouched).
Every Graphics page has its own Apply Changes row and a notice that appears while latched
settings are pending (ui_restartPending, set by ui_main.c). The Resolution list shown in game is
supplied by ui_shared.c (Item_ApplyHacks); the list here is a fallback.

Run: python -I project/menu-refresh/Build-GraphicsPages.py   (idempotent; edits source/ui in place)
"""
import os
import re

UI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "source", "ui")
ROW0, DY = 142.222, 23.111

COMMON = """    group sigil_pages
    name {page}
    textaligny 13.8865
    textscale 0.212963
    rect 16 {y:.3f} 400 21.333
    textalignx 20.444
    textalign 0
    textfont 7
    backcolor 0 0 0 0
    forecolor 0.906 0.875 0.808 .72
    textstyle 0
    border 0
    style 0
"""
TYPES = {"multi": "ITEM_TYPE_MULTI", "yesno": "ITEM_TYPE_YESNO", "slider": "ITEM_TYPE_SLIDER", "button": "1"}


def row(page, i, kind, text, body):
    head = 'itemDef {\n    type %s\n    text "%s"\n    visible 0\n' % (TYPES[kind], text)
    return head + COMMON.format(page=page, y=ROW0 + DY * i) + "".join("\t%s\n" % b for b in body) + "}\n"


def header(page, title):
    return """itemDef {
    type ITEM_TYPE_TEXT
    forecolor 0.827 0.667 0.376 .75
    textalignx 20.444
    group sigil_pages
 decoration
    textstyle 0
    border 0
    style 0
    visible 1
    textaligny 6.6
    textalign 0
    textscale 0.138889
    textfont 9
    text "%s"
    rect 16 132 400 9
    name "%s"
}
""" % (title, page)


def nav(page, text, target, x):
    return """itemDef {
    type ITEM_TYPE_BUTTON
    group sigil_pages
    action { hide sigil_pages ; show %s ; setfocus %s }
    textstyle 0
    border 0
    style 0
    visible 1
    forecolor 0.906 0.875 0.808 0.52
    textaligny 11.24
    textalignx 20.444
    textalign 0
    textscale 0.148148
    textfont 8
    text "%s"
    rect %d 377 150 18
    name "%s"
}
""" % (target, target, text, x, page)


def notice(page):
    return """itemDef {
    type ITEM_TYPE_TEXT
    group sigil_pages
    name %s
 decoration
    visible 0
    textstyle 0
    border 0
    style 0
    textalign 0
    textalignx 20.444
    textaligny 9.5
    textscale 0.148148
    textfont 8
    forecolor 0.827 0.667 0.376 1
    rect 16 352 560 14
    text "Changes pending: choose Apply Changes to restart video and use them."
\tcvarTest "ui_restartPending"
\tshowCvar { "1" }
}
""" % page


def build(vid_action, rec_action, ownerdraw_item):
    out = []
    g = "action { uiScript glCustom }"

    def apply(p, i):
        return row(p, i, "button", "Apply Changes", ['action { play "sound/misc/kcaction.wav" ; %s }' % vid_action])

    p = "sigil_page_0"
    out.append(header(p, "GRAPHICS  /  DISPLAY"))
    out.append(row(p, 0, "multi", "Resolution", ['cvar "r_mode"',
               'cvarFloatList { "Desktop (native)" -2 "1920x1080  16:9" 26 "2560x1440  16:9" 30 "Custom (config)" -1 }']))
    out.append(row(p, 1, "multi", "Display Mode", ['cvar "r_fullscreen"', 'cvarFloatList { "Fullscreen" 1 "Windowed" 0 }']))
    out.append(row(p, 2, "multi", "HUD Layout", ['cvar "cg_fixedAspect"',
               'cvarFloatList { "Widescreen" 2 "4:3 Centered" 1 "Stretched" 0 }']))
    out.append(row(p, 3, "yesno", "Vertical Sync", ['cvar "r_swapInterval"']))
    out.append(row(p, 4, "slider", "Brightness", ['cvarfloat "r_gamma" 1 0.5 3']))
    # The renderer leaves the requested mode intact when the desktop is smaller.
    out.append("""itemDef {
    type ITEM_TYPE_TEXT
    group sigil_pages
    name sigil_page_0
    decoration
    visible 0
    rect 16 257.777 400 21.333
    textalignx 20.444
    textaligny 13.8865
    textscale 0.175
    textfont 8
    forecolor 0.827 0.667 0.376 1
    cvar "r_windowFit"
}
""")
    out.append(apply(p, 6))
    out.append(notice(p))
    out.append(nav(p, "<  PREVIOUS", "sigil_page_3", 16))
    out.append(nav(p, "MORE  >   1/4", "sigil_page_1", 170))

    p = "sigil_page_1"
    out.append(header(p, "GRAPHICS  /  QUALITY"))
    out.append(row(p, 0, "multi", "Quality Preset", ['cvar "ui_glCustom"',
               'cvarFloatList { "High (Rend2)" 0 "Normal" 1 "Fast" 2 "Fastest" 3 "Custom" 4 }',
               'action { uiScript update "ui_glCustom" }']))
    out.append(row(p, 1, "multi", "Texture Detail", ['cvar "r_picmip"', 'cvarFloatList { "High" 0 "Medium" 1 "Low" 2 }', g]))
    out.append(row(p, 2, "multi", "Character Detail", ['cvar "r_picmip2"',
               'cvarFloatList { "Extra" 0 "High" 1 "Normal" 2 "Low" 3 }', g]))
    out.append(row(p, 3, "multi", "Texture Filtering", ['cvar "r_texturemode"',
               'cvarStrList { "Trilinear", "GL_LINEAR_MIPMAP_LINEAR", "Bilinear", "GL_LINEAR_MIPMAP_NEAREST" }', g]))
    out.append(row(p, 4, "yesno", "Anisotropic Filtering", ['cvar "r_ext_texture_filter_anisotropic"', g]))
    out.append(row(p, 5, "multi", "Anti-Aliasing", ['cvar "r_ext_multisample"', 'cvarFloatList { "Off" 0 "2x" 2 "4x" 4 }', g]))
    out.append(row(p, 6, "multi", "Lighting", ['cvar "r_vertexlight"', 'cvarFloatList { "Lightmaps" 0 "Vertex (fast)" 1 }', g]))
    out.append(row(p, 7, "multi", "Model Detail", ['cvar "r_lodbias"', 'cvarFloatList { "High" 0 "Medium" 1 "Low" 2 }',
               'action { uiScript glCustom ; uiScript update "r_lodbias" }']))
    out.append(apply(p, 8))
    out.append(notice(p))
    out.append(nav(p, "<  PREVIOUS", "sigil_page_0", 16))
    out.append(nav(p, "MORE  >   2/4", "sigil_page_2", 170))

    p = "sigil_page_2"
    out.append(header(p, "GRAPHICS  /  ADVANCED"))
    out.append(row(p, 0, "yesno", "Dynamic Lights", ['cvar "r_dynamiclight"', g]))
    out.append(row(p, 1, "yesno", "Texture Compression", ['cvar "r_ext_compressed_textures"', g]))
    out.append(row(p, 2, "multi", "Color Depth", ['cvar "r_colorbits"', 'cvarFloatList { "Desktop" 0 "16-bit" 16 "32-bit" 32 }',
               'action { uiScript glCustom ; uiScript update "r_colorbits" }']))
    out.append(row(p, 3, "multi", "Texture Depth", ['cvar "r_texturebits"', 'cvarFloatList { "Default" 0 "16-bit" 16 "32-bit" 32 }', g]))
    out.append(row(p, 4, "yesno", "GL Extensions", ['cvar "r_allowExtensions"', g]))
    out.append(row(p, 5, "button", "Set Recommended Settings", ['action { play "sound/misc/kcaction.wav" ; %s }' % rec_action]))
    out.append(row(p, 6, "button", "Driver Information", ["action { hide sigil_pages ; show sigil_page_4 ; setfocus sigil_page_4 }"]))
    out.append(apply(p, 8))
    out.append(notice(p))
    out.append(nav(p, "<  PREVIOUS", "sigil_page_1", 16))
    out.append(nav(p, "MORE  >   3/4", "sigil_page_3", 170))

    p = "sigil_page_4"
    out.append(header(p, "GRAPHICS  /  DRIVER"))
    out.append(ownerdraw_item)
    out.append(nav(p, "<  BACK", "sigil_page_2", 16))
    return "".join(out)


def graphics_bounds(s):
    # The Graphics *page* header (not the GRAPHICS tab button) sits at rect 16 132.
    m = re.search(r'text "GRAPHICS[^"]*"\n    rect 16 132 ', s)
    if not m:
        raise SystemExit("Graphics page header not found")
    a = s.rfind("itemDef", 0, m.start())
    b = s.index('text "SOUND"\n    rect 16 132')
    b = s.rfind("itemDef", 0, b)
    return a, b


def main():
    targets = [
        ("system.menu", "open vid_restart_popmenu", "open rec_restart_popmenu"),
        ("ingame_system.menu", "close ingame_system ; open in_vid_restart_popmenu",
         "close ingame_system ; open in_rec_restart_popmenu"),
    ]
    for name, vid, rec in targets:
        path = os.path.join(UI, name)
        s = open(path, encoding="latin-1").read()
        a, b = graphics_bounds(s)
        old = s[a:b]
        blocks = ["itemDef {" + x for x in old.split("itemDef {")[1:]]
        od = next(x for x in blocks if "ownerdraw UI_GLINFO" in x)
        od = od.rstrip() + "\n"
        od = re.sub(r"name\s+\"?sigil_page_\d\"?", "name sigil_page_4", od)
        s = s[:a] + build(vid, rec, od) + s[b:]
        with open(path, "w", encoding="latin-1", newline="\n") as fh:
            fh.write(s)
        print(name, "rewritten; graphics block", len(old), "->", len(build(vid, rec, od)), "chars")


if __name__ == "__main__":
    main()
