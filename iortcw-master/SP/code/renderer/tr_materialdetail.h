/*
 * Map-scoped material filtering for Classic and Rend2. Include from
 * tr_surfacepack.h. Only private, decoded RGBA buffers are changed. The
 * original shader stages, UVs, model frames and on-disk assets stay intact.
 */
enum { DETAIL_STONE, DETAIL_STEEL, DETAIL_OAK, DETAIL_WOOL, DETAIL_PLAIN, DETAIL_HUD };
static signed char grainTable[4][512 * 512];
static qboolean detailReady;
static struct { char diffuse[MAX_QPATH], layer[MAX_QPATH]; } detailSkins[16];
static int numDetailSkins;

static void DetailRegisterSkin( const char *diffuse, const char *layer ) {
	if ( numDetailSkins >= ARRAY_LEN(detailSkins) || Q_stricmpn( diffuse, "models/", 7 ) ||
	     Q_stricmpn( layer, "art/", 4 ) || Q_stricmp( COM_GetExtension(layer), "png" ) ) return;
	Q_strncpyz( detailSkins[numDetailSkins].diffuse, diffuse, MAX_QPATH );
	Q_strncpyz( detailSkins[numDetailSkins].layer, layer, MAX_QPATH );
	numDetailSkins++;
}

// Preserve the original UV layout, dark recesses and shader alpha beneath
// custom artwork. Only load a plate when its model is actually requested.
static void DetailSkin( const char *name, byte *pic, int w, int h ) {
	int i, x, y, c;
	char stem[MAX_QPATH];
	COM_StripExtension( name, stem, sizeof( stem ) );
	for ( i = 0; i < numDetailSkins; ++i ) {
		surfaceLayer_t layer = { 0 };
		if ( Q_stricmp( stem, detailSkins[i].diffuse ) ) continue;
		R_LoadPNG( detailSkins[i].layer, &layer.rgba, &layer.w, &layer.h );
		if ( !layer.rgba ) return;
		if ( layer.w * h == layer.h * w ) {
			for ( y = 0; y < h; ++y ) {
				for ( x = 0; x < w; ++x, pic += 4 ) {
					float sample[4];
					SurfaceSample( &layer, (x+.5f)*layer.w/w-.5f, (y+.5f)*layer.h/h-.5f, sample );
					for ( c = 0; c < 3; ++c ) {
						pic[c] = SurfaceByte( .29f * pic[c] + .71f * sample[c] );
					}
				}
			}
			ri.Printf( PRINT_ALL, "Detail skin %s (%d x %d)\n", stem, w, h );
		}
		ri.Free( layer.rgba );
		return;
	}
}

qboolean R_HasMaterialDetail( void ) {
	return detailReady && surfacePackActive && tr.worldMapLoaded;
}

// Reject a missing or undersized atlas. High-pass each tile independently,
// retaining the source art's large-scale colour and painted light levels.
static void DetailLoad( const char *path ) {
	byte *pic = NULL;
	int w, h, x, y, mat;
	if ( Q_stricmpn( path, "art/", 4 ) || Q_stricmp( COM_GetExtension( path ), "png" ) ) return;
	R_LoadPNG( path, &pic, &w, &h );
	if ( !pic ) return;
	if ( w >= 1088 && h >= 1088 ) {
		for ( mat = 0; mat < 4; ++mat ) {
			int ox = (mat & 1) * (w / 2) + (w / 2 - 512) / 2;
			int oy = (mat >> 1) * (h / 2) + (h / 2 - 512) / 2;
			for ( y = 0; y < 512; ++y ) {
				for ( x = 0; x < 512; ++x ) {
					const byte *s = pic + 4 * ((oy+y)*w + ox+x) + 1;
					int low = s[-12] + s[12] + s[-12*w] + s[12*w];
					int mask = MIN( 8, MIN( MIN( x, 511-x ), MIN( y, 511-y ) ) );
					int g = (4 * *s - low) * mask / 32;
					grainTable[mat][y*512+x] = MAX( -48, MIN( 48, g ) );
				}
			}
		}
		detailReady = qtrue;
	}
	ri.Free( pic );
}

// Catmull-Rom at quarter-texel offsets. Bound ringing on painted lettering
// and UV islands. Keep shader masks linear so there is no extra alpha halo.
static void DetailPair( byte *dst, int step, const byte *a, const byte *b, const byte *c, const byte *d ) {
	int k;
	for ( k = 0; k < 3; ++k ) {
		int lo = MAX( 0, MIN( b[k], c[k] ) - 5 );
		int hi = MIN( 255, MAX( b[k], c[k] ) + 5 );
		int left  = (111*b[k] + 29*c[k] - 9*a[k] - 3*d[k] + 64) >> 7;
		int right = (111*c[k] + 29*b[k] - 9*d[k] - 3*a[k] + 64) >> 7;
		dst[k] = MAX( lo, MIN( hi, left ) );
		dst[step+k] = MAX( lo, MIN( hi, right ) );
	}
	dst[3] = (3*b[3] + c[3] + 2) >> 2;
	dst[step+3] = (b[3] + 3*c[3] + 2) >> 2;
}

static int DetailIndex( int i, int size, qboolean clamp ) {
	return clamp ? MAX( 0, MIN( size - 1, i ) ) : (i & (size - 1));
}

static byte *DetailDouble( byte *in, int w, int h, qboolean clamp ) {
	int x, y, pitch = 8*w;
	byte *temp = ri.Z_Malloc( pitch*h ), *out;
	// b is the texel immediately left of each pair. Shift by one output
	// texel so the pixel centers coincide at every mip level.
	for ( y = 0; y < h; ++y ) {
		const byte *line = in + 4*y*w;
		byte *row = temp + y*pitch;
		for ( x = -1; x < w; ++x ) {
			byte pair[8];
			DetailPair( pair, 4, line+4*DetailIndex(x-1,w,clamp), line+4*DetailIndex(x,w,clamp),
						line+4*DetailIndex(x+1,w,clamp), line+4*DetailIndex(x+2,w,clamp) );
			if ( x >= 0 ) memcpy( row + 8*x + 4, pair, 4 );
			if ( x < w-1 ) memcpy( row + 8*x + 8, pair+4, 4 );
		}
	}
	ri.Free( in );
	out = ri.Z_Malloc( 2*pitch*h );
	for ( y = -1; y < h; ++y ) {
		const byte *a = temp + pitch*DetailIndex(y-1,h,clamp);
		const byte *b = temp + pitch*DetailIndex(y,h,clamp);
		const byte *c = temp + pitch*DetailIndex(y+1,h,clamp);
		const byte *d = temp + pitch*DetailIndex(y+2,h,clamp);
		for ( x = 0; x < pitch; x += 4 ) {
			byte pair[8];
			DetailPair( pair, 4, a+x,b+x,c+x,d+x );
			if ( y >= 0 ) memcpy( out + (2*y+1)*pitch + x, pair, 4 );
			if ( y < h-1 ) memcpy( out + (2*y+2)*pitch + x, pair+4, 4 );
		}
	}
	ri.Free( temp );
	return out;
}

static void DetailEnlarge( byte **pic, int *w, int *h, int mat, qboolean across, qboolean clamp, int limit ) {
	int x, y, k, pass;
	if ( *w < 2 || *h < 2 || *w > limit || *h > limit ) return;
	// The switch face is 64 x 125. Normalize before enlargement, avoiding
	// the loss of almost half the rows in the legacy round-down path.
	if ( (*w & (*w-1)) || (*h & (*h-1)) ) {
		surfaceLayer_t src = { *pic, *w, *h };
		*w = *h = 1;
		while ( *w < src.w ) *w *= 2;
		while ( *h < src.h ) *h *= 2;
		*pic = ri.Z_Malloc( 4 * (*w) * (*h) );
		for ( y = 0; y < *h; ++y ) {
			for ( x = 0; x < *w; ++x ) {
				float sample[4];
				SurfaceSample( &src, (x+.5f)*src.w / (*w)-.5f, (y+.5f)*src.h / (*h)-.5f, sample );
				for ( k = 0; k < 4; ++k ) (*pic)[4*(y*(*w)+x)+k] = SurfaceByte( sample[k] );
			}
		}
		ri.Free( src.rgba );
	}
	for ( pass = 0; pass < 2 && MAX( *w, *h ) <= limit/2; ++pass ) {
		*pic = DetailDouble( *pic, *w, *h, clamp );
		*w *= 2;
		*h *= 2;
	}
	if ( !pass || mat == DETAIL_PLAIN ) return;
	for ( y = 0; y < *h; ++y ) {
		byte *p = *pic + 4*y*(*w);
		for ( x = 0; x < *w; ++x, p += 4 ) {
			int g, light, delta;
			if ( mat == DETAIL_HUD ) {
				// The Sigil silhouettes are white masks. Reconstruct a
				// narrower antialiased contour at the larger sampling size.
				int opacity = ( (int)p[3] - 128 ) * 2 + 128;
				p[3] = MAX( 0, MIN( 255, opacity ) );
				continue;
			}
			g = grainTable[mat][across ? ((x&511)*512 + (y&511)) : ((y&511)*512 + (x&511))];
			light = (p[0] + 2*p[1] + p[2]) >> 2;
			// Fade into black, highlights and alpha cutouts. Microcontrast
			// is zero-mean and disappears naturally in the distance mips.
			delta = g * MIN( 80, MIN( light, 255-light ) ) * p[3] / (255 * (mat == DETAIL_WOOL ? 370 : 245));
			for ( k = 0; k < 3; ++k ) p[k] = MAX( 0, MIN( 255, p[k] + delta ) );
		}
	}
}

static int DetailKind( const char *name ) {
	if ( strstr( name, "wood" ) || strstr( name, "sho_box" ) || strstr( name, "board_" ) ||
	     strstr( name, "pine_trunk" ) || strstr( name, "/barrel/" ) ) return DETAIL_OAK;
	if ( strstr( name, "bedlinen" ) || strstr( name, "curtain" ) || strstr( name, "/flag" ) ||
	     strstr( name, "_body" ) || strstr( name, "_legs" ) || strstr( name, "/o_cap" ) ) return DETAIL_WOOL;
	if ( strstr( name, "hand" ) || strstr( name, "arm2" ) || strstr( name, "head" ) ||
	     strstr( name, "blink" ) || strstr( name, "glass" ) || strstr( name, "env" ) ) return DETAIL_PLAIN;
	if ( strstr( name, "metal" ) || strstr( name, "panel" ) || strstr( name, "generator" ) ||
	     strstr( name, "lockers" ) || strstr( name, "/stove" ) || strstr( name, "/knight/" ) ||
	     strstr( name, "/weapons2/" ) || strstr( name, "/ammo/" ) || strstr( name, "helmut" ) ) return DETAIL_STEEL;
	if ( strstr( name, "/rock/" ) || strstr( name, "/stone/" ) || strstr( name, "/town_wall/" ) ) return DETAIL_STONE;
	return DETAIL_PLAIN;
}

void R_DetailDiffuse( const char *path, byte **pic, int *w, int *h, imgFlags_t *flags ) {
	char name[MAX_QPATH];
	int limit, i;
	qboolean model, hud, clamp;
	if ( !R_HasMaterialDetail() ) return;
	Q_strncpyz( name, path, sizeof( name ) );
	Q_strlwr( name );
	for ( i = 0; name[i]; ++i ) if ( name[i] == '\\' ) name[i] = '/';
	model = !strncmp( name, "models/", 7 );
	hud = !strncmp( name, "gfx/hud/sigil/w_", 16 );
	if ( !model && !hud && strncmp( name, "textures/", 9 ) ) return;
	if ( !strncmp( name, "models/e1props/", 15 ) ) return;
	*flags &= ~IMGFLAG_PICMIP;
	// Preserve authored animation frames, glow, reflective lookup, cloud,
	// particle and flare data. Upscale diffuse inputs, never the shader itself.
	if ( strstr( name, "/sfx/" ) || strstr( name, "/effects/" ) || strstr( name, "/lights/" ) ||
	     strstr( name, "/skies/" ) || strstr( name, "/liquids/" ) || strstr( name, "/weaphits/" ) ||
	     strstr( name, ".blend" ) || strstr( name, "flare" ) || strstr( name, "flash" ) ||
	     strstr( name, "torch_ember" ) || strstr( name, "/ember" ) || strstr( name, "_env" ) ||
	     strstr( name, "/rocket/rockfl" ) || strstr( name, "/rock/haze" ) ) return;
	limit = model && (strstr( name, "/players/" ) || strstr( name, "/weapons2/" )) ? 1024 : 512;
	if ( MAX( *w, *h ) == 512 && !hud ) limit = 1024;
	clamp = hud || (*flags & IMGFLAG_CLAMPTOEDGE);
	DetailEnlarge( pic, w, h, hud ? DETAIL_HUD : DetailKind(name), qfalse, clamp, limit );
	if ( model ) DetailSkin( name, *pic, *w, *h );
}
