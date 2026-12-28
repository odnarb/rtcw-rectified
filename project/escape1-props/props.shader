// A shared material atlas keeps the hardware, castings and bone in one batch.
e1props/finish
{
    nopicmip
    nocompress
    {
        map models/e1props/atlas.png
        rgbGen lightingDiffuse
    }
    {
        map models/e1props/atlas.png
        blendFunc GL_SRC_ALPHA GL_ONE
        rgbGen identity
        alphaGen const 0.065
    }
}

e1props/shade
{
    polygonOffset
    {
        map $whiteimage
        blendFunc GL_SRC_ALPHA GL_ONE_MINUS_SRC_ALPHA
        rgbGen const ( 0.012 0.008 0.006 )
        alphaGen const 0.2
    }
}

// Scoped to Escape by cgame while all replacements are present.
e1props/hidden
{
    {
        map $whiteimage
        blendFunc GL_ZERO GL_ONE
        rgbGen identity
    }
}

e1props/bone
{
    nopicmip
    nocompress
    {
        map models/e1props/bone.png
        rgbGen lightingDiffuse
    }
    {
        map models/e1props/bone.png
        blendFunc GL_SRC_ALPHA GL_ONE
        rgbGen identity
        alphaGen const 0.085
    }
}
