/*
 * Optional world material layers, shared by Classic and Rend2. Included by
 * tr_bsp.c after its private world declaration. Only the renderer's copy of
 * the shader table changes. Collision, save data and retail assets stay intact.
 */
static qboolean surfacePackActive;

typedef struct {
	byte *rgba;
	int w, h;
} surfaceLayer_t;

static byte SurfaceByte( float value ) {
	return value <= 0 ? 0 : ( value >= 255 ? 255 : (byte)( value + 0.5f ) );
}

qboolean R_LoadingSurfacePack( void ) {
	return surfacePackActive && tr.worldMapLoaded && !tr.world;
}

// Wrap the diffuse map at texel centers, including the floor's alpha channel.
static void SurfaceSample( const surfaceLayer_t *img, float x, float y, float *rgba ) {
	int i = (int)floorf( x ), j = (int)floorf( y ), c;
	float u = x - i, v = y - j;
	int a = ( i + img->w ) % img->w, b = ( a + 1 ) % img->w;
	const byte *r0 = img->rgba + 4 * ( ( j + img->h ) % img->h ) * img->w;
	const byte *r1 = img->rgba + 4 * ( ( j + 1 ) % img->h ) * img->w;
	for ( c = 0; c < 4; c++ ) {
		rgba[c] = ( 1 - v ) * ( r0[a*4+c] + u * ( r0[b*4+c] - r0[a*4+c] ) ) +
			v * ( r1[a*4+c] + u * ( r1[b*4+c] - r1[a*4+c] ) );
	}
}

#include "tr_materialdetail.h"

#ifdef SURFACEPACK_REND2
static float SurfaceLuma( const byte *c ) {
	return ( c[0] + 2 * c[1] + c[2] ) * 0.25f;
}

// Rend2 associates _n and _s with the diffuse name. Derive a low-amplitude
// tangent-space relief from wrapped neighbors. Avoid glossy stone and wood.
static void SurfaceResponse( const char *name, const byte *pixels, int w, int h, qboolean metal, qboolean wood ) {
	char path[MAX_QPATH];
	byte *map;
	int x, y, i, flags = IMGFLAG_MIPMAP | IMGFLAG_NOLIGHTSCALE;
	if ( !r_normalMapping->integer && !r_specularMapping->integer ) {
		return;
	}
	map = ri.Z_Malloc( w * h * 4 );
	if ( r_normalMapping->integer ) {
		float strength = metal ? 0.003f : ( wood ? 0.005f : 0.007f );
		for ( y = 0; y < h; y++ ) {
			for ( x = 0; x < w; x++ ) {
				float sx = SurfaceLuma( pixels + 4 * ( y*w + ( (x-1) & (w-1) ) ) ) -
					SurfaceLuma( pixels + 4 * ( y*w + ( (x+1) & (w-1) ) ) );
				float sy = SurfaceLuma( pixels + 4 * ( ( (y+1) & (h-1) )*w + x ) ) -
					SurfaceLuma( pixels + 4 * ( ( (y-1) & (h-1) )*w + x ) );
				float z = 127.0f / sqrtf( 1.0f + ( sx*sx + sy*sy ) * strength*strength );
				i = 4 * ( y*w + x );
				map[i] = SurfaceByte( 128 + sx * strength * z );
				map[i+1] = SurfaceByte( 128 + sy * strength * z );
				map[i+2] = SurfaceByte( 128 + z );
				map[i+3] = 255;
			}
		}
		Com_sprintf( path, sizeof( path ), "%s_n", name );
		R_CreateImage( path, map, w, h, IMGTYPE_NORMAL, flags, 0 );
	}
	if ( r_specularMapping->integer ) {
		for ( i = 0; i < w*h*4; i += 4 ) {
			float light = SurfaceLuma( pixels + i );
			map[i] = map[i+1] = map[i+2] = SurfaceByte( metal ? 24 + light * 0.34f : 5 + light * 0.055f );
			map[i+3] = metal ? 112 : ( wood ? 48 : 32 );
		}
		Com_sprintf( path, sizeof( path ), "%s_s", name );
		R_CreateImage( path, map, w, h, IMGTYPE_COLORALPHA, flags, 0 );
	}
	ri.Free( map );
}
#endif

// Evaluate the two-layer material once during map loading. Upload with ordinary
// mipmaps for distance filtering, independent of the legacy low-detail presets.
static qboolean SurfaceMaterial( const char *name, const char *source, const char *style, const surfaceLayer_t *tile ) {
	surfaceLayer_t base = { 0 };
	int x, y, w, h, scale;
	byte *pixels;
	qboolean block = !strcmp( style, "block" ), frost = !strcmp( style, "frost" );
	qboolean beam = !strcmp( style, "beam" ), floorTile = !strcmp( style, "floor" );
	qboolean forged = !strcmp( style, "forged" ), engraving = !strcmp( style, "engraving" );
	qboolean metal = forged || !strcmp( style, "iron" ), snow = !strcmp( style, "snow" );
	qboolean across = !strcmp( style, "crossgrain" );
	qboolean door = !strcmp( style, "door" ), runner = !strcmp( style, "runner" );
	qboolean paving = !strcmp( style, "paving" );
	qboolean wood = beam || door || across || !strcmp( style, "grain" );
	float mix = 0.0f, exposure = 1.0f;
	float detail = metal ? 0.24f : ( snow ? 0.36f : ( wood ? 0.58f : 0.56f ) );
	// The forged plate has its own grain and retains the metal response in Rend2.
	// Fine carved trim keeps its relief and only takes a trace of the slate grain.
	if ( forged ) { mix = 0.90f; exposure = 1.12f; }
	if ( engraving ) { detail = 0.20f; }
	if ( block ) { mix = 0.92f; }
	if ( frost ) { mix = 0.86f; exposure = 1.045f; }
	if ( beam ) { mix = 0.78f; }
	if ( floorTile ) { mix = 0.60f; exposure = 0.78f; }
	if ( door ) { mix = 0.96f; }
	if ( paving ) { mix = 0.85f; exposure = 1.08f; }
	if ( runner ) { mix = 0.90f; exposure = 1.16f; }
	if ( !tile->rgba || Q_stricmpn( source, "textures/", 9 ) ) {
		return qfalse;
	}
	if ( !Q_stricmp( COM_GetExtension( source ), "tga" ) ) {
		R_LoadTGA( source, &base.rgba, &base.w, &base.h );
	} else if ( !Q_stricmp( COM_GetExtension( source ), "jpg" ) ) {
		R_LoadJPG( source, &base.rgba, &base.w, &base.h );
	}
	if ( !base.rgba ) {
		return qfalse;
	}
	if ( base.w <= 0 || base.h <= 0 || base.w > 512 || base.h > 512 ||
		 (base.w & (base.w-1)) || (base.h & (base.h-1)) ) {
		ri.Free( base.rgba );
		return qfalse;
	}
	// Keep the hand-authored primary plates. The secondary materials now
	// use a matched fine surface instead of dark timber or slate on every prop.
	if ( detailReady && mix == 0 ) {
		int kind = wood ? DETAIL_OAK : ( metal ? DETAIL_STEEL : DETAIL_STONE );
		if ( strstr( source, "sho_box" ) ) {
			kind = DETAIL_OAK;
			metal = qfalse;
			wood = qtrue;
		}
		if ( engraving ) kind = DETAIL_PLAIN;
		DetailEnlarge( &base.rgba, &base.w, &base.h, kind, across, qfalse,
			MAX( base.w, base.h ) >= 512 ? 1024 : 512 );
#ifdef SURFACEPACK_REND2
		SurfaceResponse( name, base.rgba, base.w, base.h, metal, wood );
#endif
		R_CreateImage( name, base.rgba, base.w, base.h, IMGTYPE_COLORALPHA, IMGFLAG_MIPMAP, 0 );
		ri.Free( base.rgba );
		return qtrue;
	}
	scale = mix > 0 && base.w <= 256 && base.h <= 256 ? 4 : 2;
	w = base.w * scale;
	h = base.h * scale;
	pixels = ri.Z_Malloc( w * h * 4 );
	for ( y = 0; y < h; y++ ) {
		for ( x = 0; x < w; x++ ) {
			byte *out = pixels + 4 * ( y*w + x );
			float tex[4], layer[4], u = (x + 0.5f) / w, v = (y + 0.5f) / h;
			float edge, weight, grain;
			int c;
			SurfaceSample( &base, u*base.w - 0.5f, v*base.h - 0.5f, tex );
			SurfaceSample( tile, ( across ? v : u )*tile->w - 0.5f,
					( across ? u : v )*tile->h - 0.5f, layer );
			// Feather the final few texels to the known periodic source on both axes.
			edge = fminf( fminf( u, 1-u ), fminf( v, 1-v ) );
			weight = door ? 1.0f : fminf( 1.0f, edge * 55.0f );
			weight *= weight * ( 3 - 2 * weight );
			// Secondary surfaces keep their original joints, stain and trim.
			// A monochrome detail layer adds texture without tinting them.
			grain = ( layer[0] + 2*layer[1] + layer[2] ) * 0.25f - ( wood ? 29.4f : 69.3f );
			for ( c = 0; c < 3; c++ ) {
				float color = tex[c];
				if ( mix > 0 ) {
					float target = layer[c] * exposure;
					color += ( target - color ) * mix * weight;
				} else {
					color += grain * detail * weight * fminf( 1.0f, color / 38.0f );
				}
				out[c] = SurfaceByte( color );
			}
			out[3] = SurfaceByte( tex[3] );
		}
	}
	ri.Free( base.rgba );
#ifdef SURFACEPACK_REND2
	SurfaceResponse( name, pixels, w, h, metal, wood );
#endif
	R_CreateImage( name, pixels, w, h, IMGTYPE_COLORALPHA, IMGFLAG_MIPMAP, 0 );
	ri.Free( pixels );
	return qtrue;
}

// Only the private renderer copy is touched. Ease the toe of dim light pools
// while retaining black, the existing hue, and the original torch highlights.
static void SurfaceLighting( byte *rgb, int bytes ) {
	int i;
	for ( i = 0; i+2 < bytes; i += 3 ) {
		int peak = MAX( rgb[i], MAX( rgb[i+1], rgb[i+2] ) );
		if ( peak > 0 && peak < 64 ) {
			float gain = 1 + 0.42f * ( 1.0f - peak / 64.0f );
			rgb[i] = SurfaceByte( rgb[i] * gain );
			rgb[i+1] = SurfaceByte( rgb[i+1] * gain );
			rgb[i+2] = SurfaceByte( rgb[i+2] * gain );
		}
	}
}

static void R_LoadSurfacePack( const dheader_t *header ) {
	char file[MAX_QPATH], *text, *cursor, *cmd;
	const lump_t *lm = &header->lumps[LUMP_LIGHTMAPS];
	surfaceLayer_t tile = { 0 };
	int loaded = 0, start = ri.Milliseconds();
	surfacePackActive = qfalse;
	detailReady = qfalse;
	numDetailSkins = 0;
	if ( !ri.Cvar_Get( "r_surfacePacks", "1", CVAR_LATCH )->integer ) {
		return;
	}
	Com_sprintf( file, sizeof( file ), "maps/%s.materials", s_worldData.baseName );
	if ( ri.FS_ReadFile( file, (void **)&text ) < 0 || !text ) {
		return;
	}
	cursor = text;
	if ( strcmp( COM_Parse( &cursor ), "surfacepack1" ) ||
		 atoi( COM_Parse( &cursor ) ) != s_worldData.numShaders ||
		 atoi( COM_Parse( &cursor ) ) != header->lumps[LUMP_SURFACES].filelen / (int)sizeof( dsurface_t ) ||
		 atoi( COM_Parse( &cursor ) ) != lm->filelen / (128*128*3) ) {
		ri.Printf( PRINT_WARNING, "Ignoring incompatible %s\n", file );
		ri.FS_FreeFile( text );
		return;
	}
	R_IssuePendingRenderCommands();
	while ( *(cmd = COM_Parse( &cursor )) ) {
		if ( !strcmp( cmd, "detail" ) ) {
			DetailLoad( COM_Parse( &cursor ) );
			if ( !detailReady ) ri.Printf( PRINT_WARNING, "Material detail unavailable for %s\n", file );
		} else if ( !strcmp( cmd, "skin" ) ) {
			char diffuse[MAX_QPATH];
			Q_strncpyz( diffuse, COM_Parse( &cursor ), sizeof( diffuse ) );
			DetailRegisterSkin( diffuse, COM_Parse( &cursor ) );
		} else if ( !strcmp( cmd, "layer" ) ) {
			const char *path = COM_Parse( &cursor );
			if ( tile.rgba ) {
				ri.Free( tile.rgba );
				tile.rgba = NULL;
			}
			if ( !Q_stricmpn( path, "art/", 4 ) && !Q_stricmp( COM_GetExtension( path ), "png" ) ) {
				R_LoadPNG( path, &tile.rgba, &tile.w, &tile.h );
			}
		} else if ( !strcmp( cmd, "map" ) ) {
			char original[MAX_QPATH], source[MAX_QPATH], style[24], material[MAX_QPATH];
			int i;
			Q_strncpyz( original, COM_Parse( &cursor ), sizeof( original ) );
			Q_strncpyz( source, COM_Parse( &cursor ), sizeof( source ) );
			Q_strncpyz( style, COM_Parse( &cursor ), sizeof( style ) );
			for ( i = 0; i < s_worldData.numShaders; i++ ) {
				if ( !Q_stricmp( original, s_worldData.shaders[i].shader ) ) {
					break;
				}
			}
			if ( i == s_worldData.numShaders ) {
				continue;
			}
			Com_sprintf( material, sizeof( material ), "art/%.24s/surface_%d", s_worldData.baseName, i );
			if ( !SurfaceMaterial( material, source, style, &tile ) ) {
				ri.Printf( PRINT_WARNING, "Keeping original material %s\n", original );
				continue;
			}
			// Multiple BSP shader records can share a name and differ in flags.
			for ( ; i < s_worldData.numShaders; i++ ) {
				if ( !Q_stricmp( original, s_worldData.shaders[i].shader ) ) {
					Q_strncpyz( s_worldData.shaders[i].shader, material, MAX_QPATH );
				}
			}
			loaded++;
		} else {
			ri.Printf( PRINT_WARNING, "Unknown directive in %s\n", file );
			break;
		}
	}
	if ( tile.rgba ) {
		ri.Free( tile.rgba );
	}
	ri.FS_FreeFile( text );
	if ( loaded ) {
		surfacePackActive = qtrue;
		if ( detailReady ) ri.Printf( PRINT_ALL, "Material detail enabled for %s\n", file );
		SurfaceLighting( fileBase + lm->fileofs, lm->filelen );
		ri.Printf( PRINT_ALL, "%s: %d layered materials, %d lightmaps in %d ms\n",
				file, loaded, lm->filelen / (128*128*3), ri.Milliseconds() - start );
	}
}
