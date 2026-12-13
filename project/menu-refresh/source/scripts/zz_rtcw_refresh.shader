// New UI-only materials. The sole shared-name material is the menu cursor:
// ingame.menu reloads its assetGlobalDef after main.menu, so retain that name.
// Exact vertex color preserves UI tint without renderer identity-light scaling.

refresh/courtyard
{
    nomipmaps
    nopicmip
    nocompress
    {
        clampmap ui/refresh/background.png
        rgbGen identity
        alphaGen identity
    }
}

refresh/title
{
    nomipmaps
    nopicmip
    nocompress
    {
        clampmap ui/refresh/title.png
        blendFunc GL_SRC_ALPHA GL_ONE_MINUS_SRC_ALPHA
        rgbGen exactVertex
        alphaGen vertex
    }
}

refresh/emblem
{
    nomipmaps
    nopicmip
    nocompress
    {
        clampmap ui/refresh/emblem.png
        blendFunc GL_SRC_ALPHA GL_ONE_MINUS_SRC_ALPHA
        rgbGen exactVertex
        alphaGen vertex
    }
}



ui/assets/3_cursor3
{
    nomipmaps
    nopicmip
    nocompress
    {
        clampmap ui/refresh/cursor.png
        blendFunc GL_SRC_ALPHA GL_ONE_MINUS_SRC_ALPHA
        rgbGen exactVertex
        alphaGen vertex
    }
}

// Clean geometric selection arrow; tint comes from the menu focus color.
refresh/selector
{
    nomipmaps
    nopicmip
    nocompress
    {
        clampmap ui/refresh/selector.png
        blendFunc GL_SRC_ALPHA GL_ONE_MINUS_SRC_ALPHA
        rgbGen exactVertex
        alphaGen vertex
    }
}

// Restrained lower-screen mist grade; leaves type and emblem untouched.
refresh/mistshade
{
    nomipmaps
    nopicmip
    nocompress
    {
        clampmap ui/refresh/mist-shade.png
        blendFunc GL_SRC_ALPHA GL_ONE_MINUS_SRC_ALPHA
        rgbGen exactVertex
        alphaGen vertex
    }
}

refresh/sigil-bg
{
 nomipmaps
 nopicmip
 nocompress
 {
 clampmap ui/refresh/sigil-bg.jpg
 blendFunc GL_SRC_ALPHA GL_ONE_MINUS_SRC_ALPHA
 rgbGen exactVertex
 alphaGen vertex
 
 }
}

refresh/scrim
{
 nomipmaps
 nopicmip
 nocompress
 {
 clampmap ui/refresh/scrim-left.png
 blendFunc GL_SRC_ALPHA GL_ONE_MINUS_SRC_ALPHA
 rgbGen exactVertex
 alphaGen vertex
 
 }
}

refresh/vignette
{
 nomipmaps
 nopicmip
 nocompress
 {
 clampmap ui/refresh/vignette.png
 blendFunc GL_SRC_ALPHA GL_ONE_MINUS_SRC_ALPHA
 rgbGen exactVertex
 alphaGen vertex
 
 }
}

refresh/band
{
 nomipmaps
 nopicmip
 nocompress
 {
 clampmap ui/refresh/band.png
 blendFunc GL_SRC_ALPHA GL_ONE_MINUS_SRC_ALPHA
 rgbGen exactVertex
 alphaGen vertex
 
 }
}

refresh/rule
{
 nomipmaps
 nopicmip
 nocompress
 {
 clampmap ui/refresh/rule.png
 blendFunc GL_SRC_ALPHA GL_ONE_MINUS_SRC_ALPHA
 rgbGen exactVertex
 alphaGen vertex
 
 }
}

refresh/mist_a
{
 nomipmaps
 nopicmip
 nocompress
 {
 map ui/refresh/mist.png
 blendFunc GL_SRC_ALPHA GL_ONE_MINUS_SRC_ALPHA
 rgbGen exactVertex
 alphaGen vertex
 tcMod scroll -0.0111 0.0013
 }
}

refresh/mist_b
{
 nomipmaps
 nopicmip
 nocompress
 {
 map ui/refresh/mist.png
 blendFunc GL_SRC_ALPHA GL_ONE_MINUS_SRC_ALPHA
 rgbGen exactVertex
 alphaGen vertex
 tcMod scale .73 .73
 tcMod scroll .0071 -.0008
 }
}
