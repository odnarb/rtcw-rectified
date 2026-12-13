import os, sys
out = sys.argv[1]

backdrop = '''itemDef {
 name refresh_cover
 style WINDOW_STYLE_SHADER
 rect 0 0 640 360
 background "refresh/sigil-bg"
 forecolor 1 1 1 1
 visible 1
 decoration
}
itemDef {
 name refresh_dim
 rect 0 0 640 480
 style WINDOW_STYLE_FILLED
 backcolor 0 0 0 0.55
 visible 1
 decoration
}
itemDef {
 name refresh_tile_a
 style WINDOW_STYLE_SHADER
 rect 0 0 640 480
 background "refresh/mist_a"
 forecolor 1 1 1 0.33
 visible 1
 decoration
}
itemDef {
 name refresh_tile_b
 style WINDOW_STYLE_SHADER
 rect 0 0 640 480
 background "refresh/mist_b"
 forecolor 1 1 1 0.15
 visible 1
 decoration
}
itemDef {
 name refresh_stretch_scrim
 style WINDOW_STYLE_SHADER
 rect 0 0 640 480
 background "refresh/scrim"
 forecolor 1 1 1 1
 visible 1
 decoration
}
itemDef {
 name refresh_stretch_vignette
 style WINDOW_STYLE_SHADER
 rect 0 0 640 480
 background "refresh/vignette"
 forecolor 1 1 1 1
 visible 1
 decoration
}
itemDef {
 name refresh_crown
 style WINDOW_STYLE_SHADER
 rect 9.80783 18.6355 123.426 61.7129
 background "refresh/emblem"
 forecolor 1 1 1 1
 visible 1
 decoration
}
// mission, part title, objectives and orders from the retail text files (ui_main.c, ownerdraw 990)
itemDef {
 name sigil_brief_rail
 rect 16 111.111 364.444 296
 ownerdraw 990
 visible 1
 decoration
}
// retail dossier levelshot as a card, wide screens only (ownerdraw 993)
itemDef {
 name sigil_wide_dossier
 group refresh_right
 rect 342.222 111.111 231.111 270
 ownerdraw 993
 visible 1
 decoration
}
'''

briefing = '''#include "ui/menudef.h"
// Sigil mission briefing: shown while the level loads (retail: parchment dossier).
{
menuDef {
 name "briefing"
 rect 0 0 640 480
 fullScreen MENU_FALSE
 visible MENU_FALSE
 style WINDOW_STYLE_EMPTY
''' + backdrop + '''// loading bar with map name and percentage (ownerdraw 991)
itemDef {
 name sigil_brief_loadbar
 rect 16 431.111 0 12
 ownerdraw 991
 visible 1
 decoration
}
}
}
'''

pregame = '''#include "ui/menudef.h"
// Sigil mission briefing, ready state: waits for the player (retail: forward arrow).
// Enter / Space (keys 13 / 32) and a click anywhere run the retail playerstart script.
{
menuDef {
 name "pregame"
 rect 0 0 640 480
 fullScreen MENU_TRUE
 visible MENU_TRUE
 style WINDOW_STYLE_EMPTY
 execKeyInt 13 { uiScript playerstart }
 execKeyInt 32 { uiScript playerstart }
''' + backdrop + '''// "Enter  BEGIN MISSION" (ownerdraw 992)
itemDef {
 name sigil_brief_begin
 rect 16 422.222 260 16
 ownerdraw 992
 visible 1
 decoration
}
// click anywhere to begin
itemDef {
 name sigil_brief_start
 type ITEM_TYPE_BUTTON
 rect -400 0 1440 480
 style WINDOW_STYLE_EMPTY
 visible 1
 action { uiScript playerstart }
}
}
}
'''
for name, text in (("briefing.menu", briefing), ("pregame.menu", pregame)):
    open(os.path.join(out, name), "w", newline="\n").write(text)
print("ok")
