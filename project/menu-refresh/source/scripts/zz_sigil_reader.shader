// Sigil reader menus (notebook, clipboard, books): paper spread and document shadow.
// Art from project/menu-refresh/Build-ReaderArt.py.

sigil/reader_spread
{
    nomipmaps
    nopicmip
    nocompress
    {
        clampmap gfx/sigil/reader/spread.png
        blendFunc GL_SRC_ALPHA GL_ONE_MINUS_SRC_ALPHA
        rgbGen exactVertex
        alphaGen vertex
    }
}

sigil/reader_shadow
{
    nomipmaps
    nopicmip
    nocompress
    {
        clampmap gfx/sigil/reader/shadow.png
        blendFunc GL_SRC_ALPHA GL_ONE_MINUS_SRC_ALPHA
        rgbGen exactVertex
        alphaGen vertex
    }
}
