/*
===========================================================================
cg_sigilhud.c -- "Sigil" single-player HUD (direction A, "instrument rail").

Replaces the retail ui/hud.menu ownerdraws when cg_hudStyle is 1 (the default).
cg_hudStyle 0 restores the retail HUD unchanged.

Everything here is drawn in real screen pixels: the layout is authored for
1920x1080 and scaled by vidHeight / 1080, anchored to the real screen edges, so
it does not depend on cg_fixedAspect. Text uses the Source Sans 3 faces shipped
in sp_z_menu_refresh.pk3 (the same files and point sizes the UI registers, so
the renderer's size-keyed font cache shares them). Icons and weapon silhouettes
are white textures in gfx/hud/sigil/, tinted at draw time.

Design reference: project/model-review/concepts/hud.html (direction A).
===========================================================================
*/

#include "cg_local.h"
#include "../client/keycodes.h"

// defined in cg_weapons.c / cg_draw.c
extern int weapBanks[MAX_WEAP_BANKS][MAX_WEAPS_IN_BANK];
int CG_WeaponIndex( int weapnum, int *bank, int *cycle );
void CG_CheckForCursorHints( void );

#define SH_SPRINTTIME   20000.0f
#define SH_BONUSTIME    60000.0f

// Source Sans 3: hhea ascender 1.024em, descender 0.4em. For a CSS line box of
// height 1em the baseline sits 0.812em below the top and 0.188em above the bottom.
#define SH_BASE_TOP     0.812f
#define SH_BASE_BOTTOM  0.188f

typedef enum {
	SI_HEALTHV, SI_ARMORV, SI_STAMINAV, SI_HEATV, SI_STABILITYV, SI_NOTEBOOKV,
	SI_USE, SI_NOACTIVATE, SI_GRAB, SI_DOOR, SI_DOORROTATE, SI_DOORLOCKED, SI_DOORROTATELOCKED,
	SI_MG42, SI_BREAKABLE, SI_BREAKABLEDYN, SI_ALARM, SI_HEALTH, SI_TREASURE, SI_KNIFE,
	SI_LADDER, SI_BUTTON, SI_WATER, SI_CAUTION, SI_DANGER, SI_SECRET, SI_QUESTION,
	SI_EXCLAMATION, SI_CLIPBOARD, SI_WEAPON, SI_AMMO, SI_ARMOR, SI_POWERUP, SI_HOLDABLE,
	SI_INVENTORY, SI_EXIT, SI_NOEXIT,
	SI_COUNT
} shIcon_t;

static const char *shIconNames[SI_COUNT] = {
	"healthv", "armorv", "staminav", "heatv", "stabilityv", "notebookv",
	"use", "noactivate", "grab", "door", "doorrotate", "doorlocked", "doorrotatelocked",
	"mg42", "breakable", "breakabledyn", "alarm", "health", "treasure", "knife",
	"ladder", "button", "water", "caution", "danger", "secret", "question",
	"exclamation", "clipboard", "weapon", "ammo", "armor", "powerup", "holdable",
	"inventory", "exit", "noexit"
};

typedef enum {
	SWK_MELEE, SWK_CLIP, SWK_AKIMBO, SWK_THROW, SWK_CHARGE, SWK_ROCKET, SWK_BELT, SWK_FUEL, SWK_CELLS
} shWeapKind_t;

typedef struct {
	int weapon;
	const char *name;
	const char *badge;      // small ivory tag after the name
	const char *alt;        // "Alt fire" note
	shWeapKind_t kind;
	const char *sil;        // gfx/hud/sigil/w_<sil>
	qboolean wide;          // silhouette is 2:1
} shWeapInfo_t;

static const shWeapInfo_t shWeapInfo[] = {
	{ WP_KNIFE,             "Knife",        NULL,       NULL,               SWK_MELEE,  "knife",        qfalse },
	{ WP_LUGER,             "Luger",        NULL,       NULL,               SWK_CLIP,   "luger",        qfalse },
	{ WP_SILENCER,          "Luger",        "Silenced", NULL,               SWK_CLIP,   "luger",        qfalse },
	{ WP_COLT,              "Colt",         NULL,       NULL,               SWK_CLIP,   "colt",         qfalse },
	{ WP_AKIMBO,            "Dual Colts",   NULL,       NULL,               SWK_AKIMBO, "colt",         qfalse },
	{ WP_MP40,              "MP40",         NULL,       NULL,               SWK_CLIP,   "mp40",         qtrue },
	{ WP_THOMPSON,          "Thompson",     NULL,       NULL,               SWK_CLIP,   "thompson",     qtrue },
	{ WP_STEN,              "Sten",         "Silenced", NULL,               SWK_CLIP,   "sten",         qtrue },
	{ WP_MAUSER,            "Mauser",       NULL,       "Scope",            SWK_CLIP,   "mauser",       qtrue },
	{ WP_SNIPERRIFLE,       "Mauser",       "Scoped",   "Unscope",          SWK_CLIP,   "mauser",       qtrue },
	{ WP_GARAND,            "Garand",       NULL,       "Snooper scope",    SWK_CLIP,   "garand",       qtrue },
	{ WP_SNOOPERSCOPE,      "Garand",       "Snooper",  "Unscope",          SWK_CLIP,   "garand",       qtrue },
	{ WP_FG42,              "FG42",         NULL,       "Scope",            SWK_CLIP,   "fg42",         qtrue },
	{ WP_FG42SCOPE,         "FG42",         "Scoped",   "Unscope",          SWK_CLIP,   "fg42",         qtrue },
	{ WP_GRENADE_LAUNCHER,  "Grenade",      NULL,       NULL,               SWK_THROW,  "grenade",      qfalse },
	{ WP_GRENADE_PINEAPPLE, "Pineapple",    NULL,       NULL,               SWK_THROW,  "pineapple",    qfalse },
	{ WP_DYNAMITE,          "Dynamite",     NULL,       NULL,               SWK_CHARGE, "dynamite",     qfalse },
	{ WP_PANZERFAUST,       "Panzerfaust",  NULL,       NULL,               SWK_ROCKET, "panzerfaust",  qtrue },
	{ WP_VENOM,             "Venom",        NULL,       NULL,               SWK_BELT,   "venom",        qtrue },
	{ WP_FLAMETHROWER,      "Flamethrower", NULL,       NULL,               SWK_FUEL,   "flamethrower", qfalse },
	{ WP_TESLA,             "Tesla gun",    NULL,       NULL,               SWK_CELLS,  "tesla",        qtrue },
	{ WP_NONE,              NULL,           NULL,       NULL,               SWK_CLIP,   NULL,           qfalse }
};

typedef enum { SHF_BOLD, SHF_SEMI } shFace_t;

// Left side bearings (1/1000 em) for ' '..'~', U+00B7 and U+00D7, measured from the
// shipped TTFs. The renderer's FreeType path trims each glyph bitmap to its ink and
// drops this offset, which opens gaps before letters like 'j'; we add it back.
static const short shLsbBold[97] = {
	   0,   80,   76,   32,   38,   26,   24,   76,   72,   48,   38,   34,   46,   42,   60,   12,
	  36,   70,   32,   22,   18,   22,   40,   44,   42,   34,   60,   46,   34,   34,   34,   40,
	  48,   -6,   76,   46,   76,   76,   76,   46,   76,   76,   18,   76,   76,   76,   76,   46,
	  76,   46,   76,   34,   24,   72,   -8,   14,   10,   -8,   36,   86,   28,   46,   50,   12,
	  86,   42,   64,   36,   38,   36,   16,   34,   64,   54,  -52,   64,   64,   64,   64,   36,
	  64,   38,   64,   20,   16,   60,   12,   24,   14,   12,   38,   30,   86,   46,   28,   60,
	  48
};
static const short shLsbSemi[97] = {
	   0,   82,   78,   32,   44,   30,   28,   78,   76,   42,   48,   34,   46,   42,   62,   12,
	  40,   74,   34,   24,   18,   24,   44,   44,   40,   36,   62,   46,   34,   34,   34,   40,
	  50,   -2,   82,   48,   82,   82,   82,   48,   82,   82,   26,   82,   82,   82,   82,   48,
	  82,   48,   82,   38,   26,   80,   -4,   18,   12,   -4,   40,   90,   20,   38,   54,   12,
	 104,   46,   72,   40,   42,   40,   20,   40,   72,   60,  -46,   72,   72,   72,   72,   40,
	  72,   42,   72,   24,   20,   68,   12,   24,   14,   12,   34,   32,   88,   38,   32,   62,
	  48
};
typedef enum { SHA_LEFT, SHA_CENTER, SHA_RIGHT } shAlign_t;

typedef struct {
	qboolean ready;
	qboolean fontsOk;
	fontInfo_t bold, semi, boldSmall, semiSmall;
	qhandle_t white, dot, ring, disc, ramp, diamond, diamondO;
	qhandle_t icon[SI_COUNT];
	qhandle_t weap[WP_NUM_WEAPONS];
} shAssets_t;

static shAssets_t sh;
static int shCamStart;
static qboolean shCamWas, shCamCanSkip;

// per-frame state
static float shS;           // pixels per design pixel (vidHeight / 1080)
static float shW, shH;      // screen size in pixels
static float shAlpha;       // global alpha multiplier (dims the HUD behind the stats card)

static const vec4_t shIvory = { 0.906f, 0.875f, 0.808f, 1.0f };   // #E7DFCE
static const vec4_t shFocus = { 1.000f, 0.949f, 0.835f, 1.0f };   // #FFF2D5
static const vec4_t shBrass = { 0.827f, 0.667f, 0.376f, 1.0f };   // #D3AA60
static const vec4_t shEmber = { 0.878f, 0.392f, 0.298f, 1.0f };   // #E0644C
static const vec4_t shTesla = { 0.624f, 0.816f, 0.910f, 1.0f };   // #9FD0E8
static const vec4_t shVoid  = { 0.020f, 0.024f, 0.027f, 1.0f };   // #050607
static const vec4_t shBlack = { 0.0f, 0.0f, 0.0f, 1.0f };

#define D( v ) ( ( v ) * shS )

/*
==============================================================================
Registration
==============================================================================
*/

static qboolean SH_FontOk( fontInfo_t *f ) {
	return f->glyphScale > 0.0f && f->glyphs['A'].height > 0 && f->glyphs['A'].glyph > 0;
}

void CG_SigilHUD_Init( void ) {
	int i;
	const shWeapInfo_t *wi;

	memset( &sh, 0, sizeof( sh ) );

	// Esc/Space/Enter only request cameraInterrupt. These retail maps have
	// no such player trigger, or an empty one in the final debrief.
	shCamWas = qfalse;
	shCamCanSkip = Q_stricmp( cgs.mapname, "maps/assault.bsp" ) &&
				   Q_stricmp( cgs.mapname, "maps/forest.bsp" ) &&
				   Q_stricmp( cgs.mapname, "maps/tram.bsp" ) &&
				   Q_stricmp( cgs.mapname, "maps/cutscene19.bsp" );

	// Same file + point size as the UI (ui_main.c) for the large faces, so the
	// renderer hands back the cached glyph pages. The small faces use point sizes
	// no retail .dat font occupies (retail ships 12, 16, 17, 24).
	trap_R_RegisterFont( "fonts/refresh/SourceSans3-Bold.ttf", 72, &sh.bold );
	trap_R_RegisterFont( "fonts/refresh/SourceSans3-SemiBold.ttf", 68, &sh.semi );
	trap_R_RegisterFont( "fonts/refresh/SourceSans3-Bold.ttf", 34, &sh.boldSmall );
	trap_R_RegisterFont( "fonts/refresh/SourceSans3-SemiBold.ttf", 32, &sh.semiSmall );
	sh.fontsOk = SH_FontOk( &sh.bold ) && SH_FontOk( &sh.semi ) && SH_FontOk( &sh.boldSmall ) && SH_FontOk( &sh.semiSmall );

	sh.white = cgs.media.whiteShader ? cgs.media.whiteShader : trap_R_RegisterShader( "white" );
	sh.dot = trap_R_RegisterShaderNoMip( "gfx/hud/sigil/dot" );
	sh.ring = trap_R_RegisterShaderNoMip( "gfx/hud/sigil/ring" );
	sh.disc = trap_R_RegisterShaderNoMip( "gfx/hud/sigil/disc" );
	sh.ramp = trap_R_RegisterShaderNoMip( "gfx/hud/sigil/ramp" );
	sh.diamond = trap_R_RegisterShaderNoMip( "gfx/hud/sigil/diamond" );
	sh.diamondO = trap_R_RegisterShaderNoMip( "gfx/hud/sigil/diamond_o" );

	for ( i = 0; i < SI_COUNT; i++ ) {
		sh.icon[i] = trap_R_RegisterShaderNoMip( va( "gfx/hud/sigil/%s", shIconNames[i] ) );
	}
	for ( wi = shWeapInfo; wi->name; wi++ ) {
		sh.weap[wi->weapon] = trap_R_RegisterShaderNoMip( va( "gfx/hud/sigil/w_%s", wi->sil ) );
	}

	sh.ready = sh.fontsOk && sh.dot && sh.ring && sh.icon[SI_HEALTHV] && sh.icon[SI_ARMORV] && sh.weap[WP_KNIFE];
	if ( !sh.ready ) {
		CG_Printf( S_COLOR_YELLOW "Sigil HUD assets missing (sp_z_menu_refresh.pk3); using the retail HUD.\n" );
	}
}

qboolean CG_SigilHUD_Active( void ) {
	return cg_hudStyle.integer && sh.ready && cgs.gametype == GT_SINGLE_PLAYER;
}

/*
==============================================================================
Drawing primitives (real pixels)
==============================================================================
*/

static void SH_BeginFrame( void ) {
	shW = cgs.glconfig.vidWidth;
	shH = cgs.glconfig.vidHeight;
	shS = shH / 1080.0f;
	shAlpha = 1.0f;
}

static void SH_SetColor( const vec4_t c, float a ) {
	vec4_t t;
	t[0] = c[0];
	t[1] = c[1];
	t[2] = c[2];
	t[3] = c[3] * a * shAlpha;
	if ( t[3] > 1.0f ) {
		t[3] = 1.0f;
	}
	trap_R_SetColor( t );
}

static void SH_Pic( float x, float y, float w, float h, qhandle_t hShader ) {
	trap_R_DrawStretchPic( x, y, w, h, 0, 0, 1, 1, hShader );
}

static void SH_Fill( float x, float y, float w, float h, const vec4_t c, float a ) {
	if ( w <= 0 || h <= 0 || a <= 0 ) {
		return;
	}
	SH_SetColor( c, a );
	SH_Pic( x, y, w, h, sh.white );
}

// 1 s ease pulse between 1 and 0.35 (CSS @keyframes pulse)
static float SH_Pulse( void ) {
	return 0.675f + 0.325f * cos( (float)cg.time * ( 2.0f * M_PI / 1000.0f ) );
}

static float SH_Clamp01( float f ) {
	return f < 0 ? 0 : ( f > 1 ? 1 : f );
}

// tinted icon with a dark drop shadow
static void SH_Icon( float x, float y, float size, qhandle_t icon, const vec4_t c, float a ) {
	if ( !icon || a <= 0 ) {
		return;
	}
	SH_SetColor( shBlack, a * 0.55f );
	SH_Pic( x, y + D( 2 ), size, size, icon );
	SH_SetColor( shBlack, a * 0.35f );
	SH_Pic( x - D( 1 ), y + D( 1 ), size + D( 2 ), size + D( 2 ), icon );
	SH_SetColor( c, a );
	SH_Pic( x, y, size, size, icon );
}

// weapon silhouette fitted ("contain") into a box
static void SH_Silhouette( float x, float y, float w, float h, int weapon, const vec4_t c, float a, qboolean flip ) {
	const shWeapInfo_t *wi;
	float iw, ih, sc;
	qhandle_t hs = sh.weap[weapon > 0 && weapon < WP_NUM_WEAPONS ? weapon : 0];

	if ( !hs || a <= 0 ) {
		return;
	}
	for ( wi = shWeapInfo; wi->name && wi->weapon != weapon; wi++ ) {
	}
	iw = ( wi->name && wi->wide ) ? 2.0f : 1.0f;
	ih = 1.0f;
	sc = w / iw < h / ih ? w / iw : h / ih;
	iw *= sc;
	ih *= sc;
	x += ( w - iw ) * 0.5f;
	y += ( h - ih ) * 0.5f;

	SH_SetColor( shBlack, a * 0.6f );
	if ( flip ) {
		trap_R_DrawStretchPic( x, y + D( 2 ), iw, ih, 1, 0, 0, 1, hs );
		SH_SetColor( c, a );
		trap_R_DrawStretchPic( x, y, iw, ih, 1, 0, 0, 1, hs );
	} else {
		trap_R_DrawStretchPic( x, y + D( 2 ), iw, ih, 0, 0, 1, 1, hs );
		SH_SetColor( c, a );
		trap_R_DrawStretchPic( x, y, iw, ih, 0, 0, 1, 1, hs );
	}
}

// hairline track: faint ivory groove, 1px shadow below, coloured fill from the left
static void SH_Track( float x, float y, float w, float h, float frac, const vec4_t fill, float fillAlpha, float a ) {
	SH_Fill( x, y + h, w, D( 1 ), shBlack, 0.55f * a );
	SH_Fill( x, y, w, h, shIvory, 0.18f * a );
	SH_Fill( x, y, w * SH_Clamp01( frac ), h, fill, fillAlpha * a );
}

/*
==============================================================================
Text
==============================================================================
*/

static fontInfo_t *SH_Font( shFace_t face, float px ) {
	if ( face == SHF_BOLD ) {
		return px <= 36.0f ? &sh.boldSmall : &sh.bold;
	}
	return px <= 34.0f ? &sh.semiSmall : &sh.semi;
}

static float SH_Advance( fontInfo_t *f, int ch, float sc ) {
	// digits get the advance of '0' so changing numbers don't jitter
	if ( ch >= '0' && ch <= '9' ) {
		return f->glyphs['0'].xSkip * sc;
	}
	return f->glyphs[ch & 255].xSkip * sc;
}

// width including CSS-style trailing letter-spacing (track is in em)
static float SH_TextWidth( const char *s, shFace_t face, float px, float track ) {
	fontInfo_t *f = SH_Font( face, px );
	float sc = px / 48.0f * f->glyphScale;
	float w = 0;

	for ( ; *s; s++ ) {
		w += SH_Advance( f, *s & 255, sc ) + track * px;
	}
	return w;
}

static float SH_Lsb( const short *table, int ch ) {
	if ( ch >= 32 && ch <= 126 ) {
		return table[ch - 32] * 0.001f;
	}
	if ( ch == 0xB7 ) {
		return table[95] * 0.001f;
	}
	if ( ch == 0xD7 ) {
		return table[96] * 0.001f;
	}
	return 0;
}

static void SH_TextPass( float x, float y, const char *s, fontInfo_t *f, float sc, float px, float track ) {
	const short *lsb = ( f == &sh.semi || f == &sh.semiSmall ) ? shLsbSemi : shLsbBold;
	for ( ; *s; s++ ) {
		int ch = *s & 255;
		glyphInfo_t *g = &f->glyphs[ch];
		float adv = SH_Advance( f, ch, sc );
		if ( ch != ' ' && g->glyph ) {
			float gx = x + ( adv - g->xSkip * sc ) * 0.5f + ( sh.fontsOk ? SH_Lsb( lsb, ch ) * px : 0 );
			trap_R_DrawStretchPic( floor( gx + 0.5f ), floor( y - g->top * sc + 0.5f ),
								   g->imageWidth * sc, g->imageHeight * sc,
								   g->s, g->t, g->s2, g->t2, g->glyph );
		}
		x += adv + track * px;
	}
}

// y is the baseline. Returns the drawn width.
static float SH_Text( float x, float y, const char *s, shFace_t face, float px, float track, const vec4_t c, float a, shAlign_t align ) {
	fontInfo_t *f = SH_Font( face, px );
	float sc = px / 48.0f * f->glyphScale;
	float w = SH_TextWidth( s, face, px, track );
	float sh1 = px >= 30.0f ? D( 2 ) : D( 1 );

	if ( a <= 0 ) {
		return w;
	}
	if ( align == SHA_RIGHT ) {
		x -= w;
	} else if ( align == SHA_CENTER ) {
		x -= w * 0.5f;
	}
	if ( sh1 < 1.0f ) {
		sh1 = 1.0f;
	}
	// soft dark halo + hard drop shadow keep the type legible on bright snow and fire
	SH_SetColor( shBlack, a * 0.35f );
	SH_TextPass( x - sh1 * 0.5f, y + sh1 * 0.5f, s, f, sc, px, track );
	SH_TextPass( x + sh1 * 0.5f, y + sh1 * 0.5f, s, f, sc, px, track );
	SH_SetColor( shBlack, a * 0.8f );
	SH_TextPass( x, y + sh1, s, f, sc, px, track );
	SH_SetColor( c, a );
	SH_TextPass( x, y, s, f, sc, px, track );
	return w;
}

static const char *SH_Upper( const char *s ) {
	static char buf[4][128];
	static int idx;
	char *o = buf[idx++ & 3];
	int i;
	for ( i = 0; s[i] && i < 127; i++ ) {
		o[i] = toupper( (unsigned char)s[i] );
	}
	o[i] = 0;
	return o;
}

// Keep small captions legible in a window. Limit growth below 640x480.
static float SH_LabelSize( float size ) {
	float minSize = D( 22 ) < 13 ? D( 22 ) : 13;
	return D( size ) < minSize ? minSize : D( size );
}

// Return the left edge for right-aligned caps or right edge for left-aligned ones.
static float SH_Keycap( float x, float baseline, const char *label, const vec4_t color, shAlign_t align ) {
	float px = SH_LabelSize( 14 ), stroke = floor( D( 1 ) + 0.5f );
	float h = floor( px * 1.57f + 0.5f );
	float w = floor( SH_TextWidth( label, SHF_BOLD, px, 0 ) + px * 0.86f + 0.5f );
	float top = floor( baseline - h * 0.5f - px * 0.33f + 0.5f );
	if ( w < h ) {
		w = h;
	}
	if ( stroke < 1 ) {
		stroke = 1;
	}
	x = floor( x + 0.5f ) - ( align == SHA_RIGHT ? w : 0 );
	SH_Fill( x, top, w, stroke, color, 0.6f );
	SH_Fill( x, top + h - stroke, w, stroke, color, 0.6f );
	SH_Fill( x, top + stroke, stroke, h - 2 * stroke, color, 0.6f );
	SH_Fill( x + w - stroke, top + stroke, stroke, h - 2 * stroke, color, 0.6f );
	SH_Text( x + w * 0.5f, baseline, label, SHF_BOLD, px, 0, color, 1, SHA_CENTER );
	return align == SHA_RIGHT ? x : x + w;
}

static const char *SH_JournalKey( void ) {
	int k = trap_Key_GetKey( "notebook" );
	if ( k > K_SPACE && k < 127 ) {
		return va( "%c", toupper( k ) );
	}
	if ( k >= K_F1 && k <= K_F15 ) {
		return va( "F%d", k - K_F1 + 1 );
	}
	if ( k >= K_MOUSE1 && k <= K_MOUSE5 ) {
		return va( "M%d", k - K_MOUSE1 + 1 );
	}
	switch ( k ) {
	case K_TAB: return "TAB";
	case K_ENTER: return "ENTER";
	case K_SPACE: return "SPACE";
	default: return NULL;
	}
}

// tag style: 700, uppercase, wide tracking
static float SH_Tag( float x, float y, const char *s, float px, float track, const vec4_t c, float a, shAlign_t align ) {
	return SH_Text( x, y, SH_Upper( s ), SHF_BOLD, SH_LabelSize( px ), track, c, a, align );
}

/*
==============================================================================
Vitals (bottom left)
==============================================================================
*/

static void SH_DrawVitals( void ) {
	playerState_t *ps = &cg.predictedPlayerState;
	int health = ps->stats[STAT_HEALTH];
	int armor = ps->stats[STAT_ARMOR];
	qboolean low = health <= 25;
	const float *hCol = low ? shEmber : shFocus;
	float M = D( 56 ), x, bottom, cy, w, aA;
	float stamina, boost;
	char num[16];

	// health + armor row; bottoms align 26px above the stamina track
	bottom = shH - M - D( 26 );
	x = M;

	cy = bottom - D( 33 );
	SH_Icon( x, cy - D( 18 ), D( 36 ), sh.icon[SI_HEALTHV], hCol, low ? SH_Pulse() : 1.0f );
	x += D( 36 + 14 );
	Com_sprintf( num, sizeof( num ), "%i", health );
	w = SH_Text( x, bottom - D( 66 ) + D( 54 ) * SH_BASE_TOP, num, SHF_BOLD, D( 54 ), 0, hCol, 1, SHA_LEFT );
	SH_Track( x, bottom - D( 4 ), D( 96 ), D( 4 ), health / 100.0f, hCol, 1, 1 );
	x += ( w > D( 96 ) ? w : D( 96 ) ) + D( 44 );

	aA = armor > 0 ? 1.0f : 0.42f;
	cy = bottom - D( 26 );
	SH_Icon( x, cy - D( 19 ), D( 38 ), sh.icon[SI_ARMORV], shIvory, aA );
	x += D( 38 + 14 );
	Com_sprintf( num, sizeof( num ), "%i", armor );
	SH_Text( x, bottom - D( 52 ) + D( 40 ) * SH_BASE_TOP, num, SHF_BOLD, D( 40 ), 0, shIvory, aA, SHA_LEFT );
	SH_Track( x, bottom - D( 4 ), D( 70 ), D( 4 ), armor / 100.0f, shIvory, 1, aA );

	// stamina: long track under the vitals, brass hatching while the boost pool lasts
	stamina = SH_Clamp01( ps->sprintTime / SH_SPRINTTIME );
	boost = SH_Clamp01( ps->powerups[PW_NOFATIGUE] / SH_BONUSTIME );
	cy = shH - M - D( 13 );
	x = M;
	SH_Icon( x, cy - D( 13 ), D( 26 ), sh.icon[SI_STAMINAV], stamina < 0.25f ? shEmber : shIvory, stamina < 0.25f ? SH_Pulse() : 0.9f );
	x += D( 26 + 12 );
	if ( stamina < 0.25f ) {
		SH_Track( x, cy - D( 2 ), D( 300 ), D( 4 ), stamina, shEmber, 1, 1 );
	} else {
		SH_Track( x, cy - D( 2 ), D( 300 ), D( 4 ), stamina, shIvory, 0.85f, 1 );
	}
	if ( boost > 0 ) {
		float bw = D( 300 ) * boost, sx;
		for ( sx = 0; sx < bw; sx += D( 10 ) ) {
			float sw = D( 6 ) < bw - sx ? D( 6 ) : bw - sx;
			SH_Fill( x + sx, cy - D( 4 ), sw, D( 8 ), shBrass, 1 );
			if ( sx + D( 6 ) < bw ) {
				SH_Fill( x + sx + D( 6 ), cy - D( 4 ), ( D( 4 ) < bw - sx - D( 6 ) ? D( 4 ) : bw - sx - D( 6 ) ), D( 8 ), shBrass, 0.45f );
			}
		}
		SH_Tag( x + D( 300 + 12 ), cy + D( 5 ), "Boost", 14, 0.2f, shBrass, 0.9f, SHA_LEFT );
	}

	// notebook / objectives flag above the vitals
	if ( cg_youGotMail.integer ) {
		const char *key = SH_JournalKey();
		const char *label = cg_youGotMail.integer == 2 ? "Objectives updated" : "Notebook updated";
		float baseline;
		cy = shH - M - D( 120 ) - D( 15 );
		baseline = cy + SH_LabelSize( 14 ) * 0.33f;
		SH_Icon( M, cy - D( 15 ), D( 30 ), sh.icon[SI_NOTEBOOKV], shIvory, 1 );
		x = M + D( 42 );
		if ( key ) {
			x = SH_Keycap( x, baseline, key, shBrass, SHA_LEFT ) + D( 12 );
		}
		SH_Tag( x, baseline, label, 14, 0.24f, shBrass, 1, SHA_LEFT );
	}
}

/*
==============================================================================
Weapon cluster (bottom right)
==============================================================================
*/

static const shWeapInfo_t *SH_WeapInfo( int weapon ) {
	const shWeapInfo_t *wi;
	for ( wi = shWeapInfo; wi->name; wi++ ) {
		if ( wi->weapon == weapon ) {
			return wi;
		}
	}
	return NULL;
}

static int SH_BankKey( int weapon ) {
	int bank = 0, cycle = 0;
	if ( !CG_WeaponIndex( weapon, &bank, &cycle ) ) {
		CG_WeaponIndex( CG_AltWeapon( weapon ), &bank, &cycle );
	}
	return bank % 10;
}

// right-aligned row of clip pips (3x11, 2px gap, wraps at 34); returns height
static float SH_Pips( float right, float top, int max, int left ) {
	int perRow = 34, rows, i;
	float pw = D( 3 ), gap = D( 2 ), ph = D( 11 );

	if ( max <= 0 ) {
		return 0;
	}
	rows = ( max + perRow - 1 ) / perRow;
	for ( i = 0; i < max; i++ ) {
		int row = i / perRow, col = i % perRow;
		int inRow = ( row == rows - 1 ) ? max - row * perRow : perRow;
		float x = right - ( inRow - col ) * ( pw + gap ) + gap;
		float y = top + row * ( ph + gap );
		qboolean full = i >= max - left;
		SH_Fill( x, y + D( 1 ), pw, ph, shBlack, full ? 0.6f : 0.15f );
		SH_Fill( x, y, pw, ph, shIvory, full ? 0.85f : 0.16f );
	}
	return rows * ph + ( rows - 1 ) * gap;
}

// keycap + name + badge, right-aligned at `right`, baseline y
static void SH_WeaponHead( float right, float y, const shWeapInfo_t *wi, int key ) {
	char k[4];
	float w;

	Com_sprintf( k, sizeof( k ), "%i", key );
	w = SH_Keycap( right, y, k, shIvory, SHA_RIGHT ) - D( 10 );
	if ( wi->badge ) {
		w -= SH_Tag( w, y, va( " \xB7 %s", wi->badge ), 14, 0.3f, shIvory, 0.55f, SHA_RIGHT );
	}
	SH_Tag( w, y, wi->name, 14, 0.3f, shBrass, 0.9f, SHA_RIGHT );
}

static void SH_Note( float right, float y, const char *s ) {
	SH_Text( right, y, s, SHF_SEMI, SH_LabelSize( 16 ), 0, shIvory, 0.72f, SHA_RIGHT );
}

// heat row above the cluster: tag, icon, gradient track (ivory -> brass 60% -> ember)
static float SH_HeatRow( float right, float bottom, float heat ) {
	qboolean hot = heat > 0.85f;
	float tw = D( 200 ), th = D( 4 ), cy = bottom - D( 10 ), tx = right - tw, fw, sx;
	vec4_t c;

	SH_Fill( tx, cy - th * 0.5f + th, tw, D( 1 ), shBlack, 0.55f );
	SH_Fill( tx, cy - th * 0.5f, tw, th, shIvory, 0.18f );
	fw = tw * SH_Clamp01( heat );
	for ( sx = 0; sx < fw; sx += D( 2 ) ) {
		float t = ( sx + D( 1 ) ) / tw, k;
		if ( t < 0.6f ) {
			k = t / 0.6f;
			c[0] = shIvory[0] + ( shBrass[0] - shIvory[0] ) * k;
			c[1] = shIvory[1] + ( shBrass[1] - shIvory[1] ) * k;
			c[2] = shIvory[2] + ( shBrass[2] - shIvory[2] ) * k;
		} else {
			k = ( t - 0.6f ) / 0.4f;
			c[0] = shBrass[0] + ( shEmber[0] - shBrass[0] ) * k;
			c[1] = shBrass[1] + ( shEmber[1] - shBrass[1] ) * k;
			c[2] = shBrass[2] + ( shEmber[2] - shBrass[2] ) * k;
		}
		c[3] = 1;
		SH_Fill( tx + sx, cy - th * 0.5f, ( D( 2 ) < fw - sx ? D( 2 ) : fw - sx ), th, c, 1 );
	}
	SH_Icon( tx - D( 10 + 20 ), cy - D( 10 ), D( 20 ), sh.icon[SI_HEATV], hot ? shEmber : shIvory, hot ? SH_Pulse() : 1 );
	SH_Tag( tx - D( 10 + 20 + 10 ), cy + D( 4.6f ), hot ? "Overheat" : "Heat", 14, 0.3f, hot ? shEmber : shBrass, hot ? 1 : 0.9f, SHA_RIGHT );
	return D( 20 );
}

static void SH_FuseRing( float frac, const char *label, const char *sub, qboolean ember ) {
	float cx = shW * 0.5f, cy = shH * 0.5f, r = D( 46 ), dot = D( 5 ), box = D( 104 );
	float arc, step, ang, a = ember ? SH_Pulse() : 1.0f;
	const float *col = ember ? shEmber : shBrass;
	int n, i;

	SH_SetColor( shIvory, 0.18f );
	SH_Pic( cx - box * 0.5f, cy - box * 0.5f, box, box, sh.ring );

	frac = SH_Clamp01( frac );
	arc = 2.0f * M_PI * r * frac;
	n = (int)( arc / ( D( 1 ) > 1 ? D( 1 ) : 1 ) ) + 1;
	step = ( 2.0f * M_PI * frac ) / ( n > 1 ? n - 1 : 1 );
	SH_SetColor( col, 1 );
	for ( i = 0; i < n && frac > 0; i++ ) {
		ang = -M_PI * 0.5f + step * i;
		SH_Pic( cx + cos( ang ) * r - dot * 0.5f, cy + sin( ang ) * r - dot * 0.5f, dot, dot, sh.dot );
	}

	if ( label ) {
		SH_Text( cx, cy + r + D( 16 ) + D( 30 ) * SH_BASE_TOP, label, SHF_BOLD, D( 30 ), 0, col, a, SHA_CENTER );
	}
	if ( sub ) {
		SH_Text( cx, cy + r + D( 16 + 30 + 8 ) + D( 15 ) * SH_BASE_TOP, sub, SHF_SEMI, D( 15 ), 0, shIvory, 0.7f, SHA_CENTER );
	}
}

static void SH_DrawWeaponCluster( void ) {
	playerState_t *ps = &cg.predictedPlayerState;
	int weap = ps->weapon;
	const shWeapInfo_t *wi = SH_WeapInfo( weap );
	float M = D( 56 ), right, artW, artH, artX, xr, y, rowTop, w;
	int clipIdx, clip, reserve, maxclip, key;
	char num[32];

	if ( weap <= WP_NONE || weap >= WP_NUM_WEAPONS ) {
		return;
	}

	CG_GrenadePulseSounds( weap );

	// fuse ring around the crosshair while a grenade is cooking / dynamite is lit
	if ( ps->grenadeTimeLeft > 0 ) {
		if ( weap == WP_DYNAMITE ) {
			int fuse = ps->grenadeTimeLeft * 5;     // same fuse readout as the retail "Timer:"
			float left = ( 8000 - ps->grenadeTimeLeft ) / 1000.0f;
			fuse -= ( fuse % 5000 );
			fuse = ( fuse + 5000 ) / 1000;
			SH_FuseRing( 1.0f - ps->grenadeTimeLeft / 8000.0f, va( "Fuse %i s", fuse ),
						 va( "throws itself in %.1f s", left < 0 ? 0 : left ), left < 2.0f );
		} else if ( weap == WP_GRENADE_LAUNCHER || weap == WP_GRENADE_PINEAPPLE ) {
			float frac = ps->grenadeTimeLeft / 4000.0f;
			SH_FuseRing( frac, va( "%.1f s", ps->grenadeTimeLeft / 1000.0f ), NULL, frac < 0.25f );
		}
	}

	if ( !wi ) {
		return;
	}

	clipIdx = BG_FindClipForWeapon( weap );
	clip = ps->ammoclip[clipIdx];
	reserve = ps->ammo[BG_FindAmmoForWeapon( weap )];
	maxclip = ammoTable[weap].maxclip;
	key = SH_BankKey( weap );

	right = shW - M;
	if ( wi->kind == SWK_MELEE ) {
		artW = artH = D( 110 );
	} else if ( wi->kind == SWK_AKIMBO ) {
		artW = D( 82 + 4 + 82 );
		artH = D( 82 );
	} else if ( wi->wide ) {
		artW = D( 176 );
		artH = D( 88 );
	} else {
		artW = artH = D( 92 );
	}
	artX = right - artW;
	if ( wi->kind == SWK_AKIMBO ) {
		SH_Silhouette( artX, shH - M - artH, D( 82 ), D( 82 ), weap, shIvory, 0.92f, qtrue );
		SH_Silhouette( artX + D( 86 ), shH - M - artH, D( 82 ), D( 82 ), weap, shIvory, 0.92f, qfalse );
	} else {
		SH_Silhouette( artX, shH - M - artH, artW, artH, weap, shIvory, 0.92f, qfalse );
	}

	xr = artX - D( 22 );
	y = shH - M;           // bottom of the text column, built upwards

	// reloading: brass ring around the crosshair fills as the reload completes (no text, no timer);
	// the ammo readout below stays as it is
	if ( ps->weaponstate == WEAPON_RELOADING && ammoTable[weap].reloadTime > 0 &&
		 wi->kind != SWK_MELEE && wi->kind != SWK_THROW && wi->kind != SWK_CHARGE ) {
		SH_FuseRing( 1.0f - (float)ps->weaponTime / ammoTable[weap].reloadTime, NULL, NULL, qfalse );
	}

	{
		switch ( wi->kind ) {
		case SWK_MELEE:
			SH_Text( xr, y - D( 20 ) * SH_BASE_BOTTOM, "Silent \xB7 no ammo", SHF_SEMI, D( 20 ), 0, shIvory, 0.7f, SHA_RIGHT );
			y -= D( 20 );
			break;

		case SWK_CLIP:
		case SWK_BELT: {
			qboolean empty = clip <= 0;
			if ( wi->alt ) {
				SH_Note( xr, y - D( 16 ) * SH_BASE_BOTTOM, va( "Alt fire \xB7 %s", wi->alt ) );
				y -= D( 16 + 8 );
			} else if ( wi->kind == SWK_BELT ) {
				SH_Note( xr, y - D( 16 ) * SH_BASE_BOTTOM, "Belt-fed \xB7 spins up \xB7 overheats" );
				y -= D( 16 + 8 );
			}
			if ( empty ) {
				SH_Tag( xr, y - D( 14 ) * SH_BASE_BOTTOM, reserve > 0 ? "Reload" : "No ammo", 14, 0.3f, shEmber, SH_Pulse(), SHA_RIGHT );
				y -= D( 14 + 8 );
			} else if ( wi->kind == SWK_BELT ) {
				y -= D( 4 );
				SH_Track( xr - D( 200 ), y, D( 200 ), D( 4 ), maxclip > 0 ? (float)clip / maxclip : 0, shIvory, 0.85f, 1 );
				y -= D( 10 );
			} else {
				int pipMax = maxclip > 0 ? maxclip : clip;
				int rows = ( pipMax + 33 ) / 34;
				float ph = rows * D( 11 ) + ( rows - 1 ) * D( 2 );
				y -= ph;
				SH_Pips( xr, y, pipMax, clip > pipMax ? pipMax : clip );
				y -= D( 10 );
			}
			Com_sprintf( num, sizeof( num ), "/ %i", reserve );
			w = SH_Text( xr, y - D( 60 ) * SH_BASE_BOTTOM, num, SHF_SEMI, D( 26 ), 0, shIvory, 0.62f, SHA_RIGHT );
			Com_sprintf( num, sizeof( num ), "%i", clip );
			SH_Text( xr - w - D( 8 ), y - D( 60 ) * SH_BASE_BOTTOM, num, SHF_BOLD, D( 60 ), 0, empty ? shEmber : shFocus, 1, SHA_RIGHT );
			y -= D( 60 );
			break;
		}

		case SWK_AKIMBO: {
			int clipL = clip;
			int clipR = ps->ammoclip[BG_FindClipForWeapon( WP_COLT )];
			float base, x;
			y -= D( 11 );
			SH_Pips( xr, y, 8, clipR > 8 ? 8 : clipR );
			SH_Pips( xr - D( 8 * 5 - 2 ) - D( 18 ), y, 8, clipL > 8 ? 8 : clipL );
			y -= D( 10 );
			base = y - D( 52 ) * SH_BASE_BOTTOM;
			x = xr;
			Com_sprintf( num, sizeof( num ), "/ %i", reserve );
			x -= SH_Text( x, base, num, SHF_SEMI, D( 26 ), 0, shIvory, 0.62f, SHA_RIGHT ) + D( 12 );
			x -= SH_Text( x, base, "R", SHF_SEMI, D( 16 ), 0, shIvory, 0.62f, SHA_RIGHT ) + D( 12 );
			Com_sprintf( num, sizeof( num ), "%i", clipR );
			x -= SH_Text( x, base, num, SHF_BOLD, D( 52 ), 0, clipR > 0 ? shFocus : shEmber, 1, SHA_RIGHT ) + D( 12 );
			x -= SH_Text( x, base, "|", SHF_BOLD, D( 44 ), 0, shIvory, 0.3f, SHA_RIGHT ) + D( 12 );
			Com_sprintf( num, sizeof( num ), "%i", clipL );
			x -= SH_Text( x, base, num, SHF_BOLD, D( 52 ), 0, clipL > 0 ? shFocus : shEmber, 1, SHA_RIGHT ) + D( 12 );
			SH_Text( x, base, "L", SHF_SEMI, D( 16 ), 0, shIvory, 0.62f, SHA_RIGHT );
			y -= D( 52 );
			break;
		}

		case SWK_THROW:
		case SWK_CHARGE: {
			int n = clip, shown = n < 6 ? n : 6, i;
			float x = xr;
			SH_Note( xr, y - D( 16 ) * SH_BASE_BOTTOM, wi->kind == SWK_THROW ? "Hold fire to cook \xB7 4 s fuse" : "Hold fire to light \xB7 throws itself at 8 s" );
			y -= D( 16 + 8 );
			if ( n > shown ) {
				x -= SH_Text( x, y - D( 18 ) * SH_BASE_BOTTOM - D( 2 ), va( "+%i", n - shown ), SHF_SEMI, D( 18 ), 0, shIvory, 0.62f, SHA_RIGHT ) + D( 6 );
			}
			for ( i = 0; i < shown; i++ ) {
				x -= D( 22 );
				SH_Silhouette( x, y - D( 30 ), D( 22 ), D( 30 ), weap, shIvory, 0.8f, qfalse );
				x -= D( 6 );
			}
			y -= D( 30 + 8 );
			w = SH_Text( xr, y - D( 60 ) * SH_BASE_BOTTOM, wi->kind == SWK_THROW ? ( n == 1 ? "grenade" : "grenades" ) : ( n == 1 ? "charge" : "charges" ),
						 SHF_SEMI, D( 26 ), 0, shIvory, 0.62f, SHA_RIGHT );
			Com_sprintf( num, sizeof( num ), "%i", n );
			SH_Text( xr - w - D( 12 ), y - D( 60 ) * SH_BASE_BOTTOM, num, SHF_BOLD, D( 60 ), 0, n > 0 ? shFocus : shEmber, 1, SHA_RIGHT );
			y -= D( 60 );
			break;
		}

		case SWK_ROCKET: {
			int spares = reserve, shown = spares < 6 ? spares : 6, i;
			float x = xr, cy;
			y -= D( 14 );
			cy = y + D( 7 );
			if ( spares > shown ) {
				x -= SH_Text( x, cy + D( 6 ), va( "+%i", spares - shown ), SHF_SEMI, D( 18 ), 0, shIvory, 0.62f, SHA_RIGHT ) + D( 8 );
			}
			for ( i = 0; i < shown; i++ ) {
				x -= D( 24 );
				SH_Fill( x + D( 5 ), cy - D( 5 ) + D( 1 ), D( 19 ), D( 10 ), shBlack, 0.5f );
				SH_SetColor( shIvory, 0.55f );
				SH_Pic( x, cy - D( 5 ), D( 10 ), D( 10 ), sh.dot );
				SH_Fill( x + D( 5 ), cy - D( 5 ), D( 19 ), D( 10 ), shIvory, 0.55f );
				x -= D( 8 );
			}
			x -= D( 44 );
			if ( clip > 0 ) {
				SH_Fill( x + D( 7 ), cy - D( 7 ) + D( 1 ), D( 37 ), D( 14 ), shBlack, 0.5f );
				SH_SetColor( shFocus, 1 );
				SH_Pic( x, cy - D( 7 ), D( 14 ), D( 14 ), sh.dot );
				SH_Fill( x + D( 7 ), cy - D( 7 ), D( 37 ), D( 14 ), shFocus, 1 );
			} else {
				SH_Fill( x, cy - D( 7 ), D( 44 ), D( 1 ), shEmber, 1 );
				SH_Fill( x, cy + D( 6 ), D( 44 ), D( 1 ), shEmber, 1 );
				SH_Fill( x, cy - D( 7 ), D( 1 ), D( 14 ), shEmber, 1 );
				SH_Fill( x + D( 43 ), cy - D( 7 ), D( 1 ), D( 14 ), shEmber, 1 );
			}
			y -= D( 12 );
			w = SH_Text( xr, y - D( 26 ) * SH_BASE_BOTTOM, va( "%i spare", spares ), SHF_SEMI, D( 26 ), 0, shIvory, 0.62f, SHA_RIGHT );
			SH_Tag( xr - w - D( 12 ), y - D( 26 ) * SH_BASE_BOTTOM, clip > 0 ? "Loaded" : "Empty tube", 14, 0.3f, clip > 0 ? shBrass : shEmber, 1, SHA_RIGHT );
			y -= D( 26 );
			break;
		}

		case SWK_FUEL:
		case SWK_CELLS: {
			float f = maxclip > 0 ? SH_Clamp01( (float)clip / maxclip ) : 0;
			qboolean low = f < 0.2f;
			const float *col = low ? shEmber : ( wi->kind == SWK_FUEL ? shBrass : shTesla );
			float base;
			SH_Note( xr, y - D( 16 ) * SH_BASE_BOTTOM, va( "%i / %i %s", clip, maxclip, wi->kind == SWK_FUEL ? "units" : "cells" ) );
			y -= D( 16 + 8 );
			if ( wi->kind == SWK_FUEL ) {
				y -= D( 10 );
				SH_Track( xr - D( 220 ), y, D( 220 ), D( 10 ), f, col, 1, 1 );
			} else {
				int i, on = (int)( f * 10 + 0.5f );
				y -= D( 10 );
				for ( i = 0; i < 10; i++ ) {
					float cx = xr - D( 197 ) + i * D( 20 );
					SH_Fill( cx, y + D( 10 ), D( 17 ), D( 1 ), shBlack, 0.6f );
					SH_Fill( cx, y, D( 17 ), D( 10 ), i < on ? col : shIvory, i < on ? 1 : 0.18f );
				}
			}
			y -= D( 10 );
			base = y - D( 60 ) * SH_BASE_BOTTOM;
			w = SH_Text( xr, base, wi->kind == SWK_FUEL ? "fuel" : "charge", SHF_SEMI, D( 26 ), 0, shIvory, 0.62f, SHA_RIGHT ) + D( 10 );
			w += SH_Text( xr - w, base, "%", SHF_BOLD, D( 32 ), 0, low ? shEmber : shFocus, 1, SHA_RIGHT );
			Com_sprintf( num, sizeof( num ), "%i", (int)( f * 100 + 0.5f ) );
			SH_Text( xr - w, base, num, SHF_BOLD, D( 60 ), 0, low ? shEmber : shFocus, 1, SHA_RIGHT );
			y -= D( 60 );
			break;
		}
		}
	}

	// name + bank keycap
	y -= D( 10 );
	SH_WeaponHead( xr, y - D( 5.6f ), wi, key );
	y -= D( 22 );

	// rows stacked above the cluster: heat, then the selected holdable
	rowTop = y < shH - M - artH ? y : shH - M - artH;
	if ( ammoTable[weap].maxHeat > 0 ) {
		rowTop -= D( 12 );
		rowTop -= SH_HeatRow( right, rowTop, cg.snap->ps.curWeapHeat / 255.0f );   // retail reads heat from the snapshot
	}
	if ( cg.holdableSelect > 0 && cg.holdableSelect < HI_NUM_HOLDABLE && ps->holdable[cg.holdableSelect] > 0 ) {
		gitem_t *item = BG_FindItemForHoldable( cg.holdableSelect );
		if ( item ) {
			int value = ps->holdable[cg.holdableSelect];
			qhandle_t icon;
			CG_RegisterItemVisuals( item - bg_itemlist );
			if ( cg.holdableSelect == HI_WINE ) {
				icon = cg_items[item - bg_itemlist].icons[2 - ( ( value > 3 ? 3 : value ) - 1 )];
			} else {
				icon = cg_items[item - bg_itemlist].icons[0];
			}
			rowTop -= D( 18 + 30 );
			Com_sprintf( num, sizeof( num ), "\xD7%i", value );
			w = SH_Text( right, rowTop + D( 15 ) + D( 26 ) * 0.33f, num, SHF_SEMI, D( 26 ), 0, shFocus, 1, SHA_RIGHT );
			if ( icon ) {
				SH_SetColor( colorWhite, 1 );
				SH_Pic( right - w - D( 10 + 30 ), rowTop, D( 30 ), D( 30 ), icon );
			}
		}
	}
}

/*
==============================================================================
Scoped sway (aimSpreadScale)
==============================================================================
*/

static void SH_DrawStability( void ) {
	// Match the field manual. Bar length also communicates the spread.
	static const vec4_t steady = { .54f, .82f, .51f, 1.0f };
	float frac, x, cy, half, h = D( 140 );
	int w = cg.weaponSelect;

	if ( !cg_drawSpreadScale.integer ) {
		return;
	}
	if ( cg_drawSpreadScale.integer == 1 && !( w == WP_SNOOPERSCOPE || w == WP_SNIPERRIFLE || w == WP_FG42SCOPE ) ) {
		return;
	}
	if ( !cg.snap->ps.aimSpreadScale ) {
		return;
	}
	frac = cg.snap->ps.aimSpreadScale / 255.0f;
	x = shW * 0.5f - shH * ( 588.0f / 1080.0f );
	cy = shH * 0.5f;

	SH_Fill( x, cy - h * 0.5f, D( 4 ), h, shIvory, 0.22f );
	SH_Fill( x - D( 4 ), cy - D( 1 ), D( 12 ), D( 2 ), shIvory, 0.6f );
	half = h * 0.5f * frac;
	SH_Fill( x, cy - half, D( 4 ), half * 2, frac > 0.6f ? shEmber : steady, 1 );
	SH_Tag( x + D( 2 ), cy - h * 0.5f - D( 10 ), "Sway", 12, 0.3f, shBrass, 0.9f, SHA_CENTER );
	SH_Icon( x + D( 2 ) - D( 11 ), cy + h * 0.5f + D( 10 ), D( 22 ), sh.icon[SI_STABILITYV], shIvory, 0.8f );
}

/*
==============================================================================
Cursor hints, exit indicator, mission stats card
==============================================================================
*/

typedef struct {
	qboolean show;
	float alpha;
	int icon;               // shIcon_t, or -1 to use the retail shader
	qhandle_t retail;
	const char *label;
	const char *sub;
	qboolean ember;
	int bar;                // 0 none, 1 segments, 2 exit, 3 exit locked, 4 plain
	float value;            // 0..1
	float statsAlpha;       // mission stats card
	qboolean statsOpen;
} shHint_t;

static shHint_t shHint;

static void SH_PrepareHint( void ) {
	float *color;
	int hint;
	qboolean exitStats = qfalse;
	char subBuf[64];
	static char sub[64];

	memset( &shHint, 0, sizeof( shHint ) );
	shHint.icon = -1;

	if ( !cg_cursorHints.integer ) {
		return;
	}

	CG_CheckForCursorHints();
	hint = cg.cursorHintIcon;
	subBuf[0] = 0;

	switch ( hint ) {
	case HINT_NONE:
	case HINT_FORCENONE:
		return;
	case HINT_PLAYER:           shHint.icon = SI_NOACTIVATE; shHint.label = "Can't use"; break;
	case HINT_ACTIVATE:         shHint.icon = SI_USE; shHint.label = "Use"; break;
	case HINT_NOACTIVATE:       shHint.icon = SI_NOACTIVATE; shHint.label = "Can't use"; break;
	case HINT_DOOR:             shHint.icon = SI_DOOR; shHint.label = "Open"; break;
	case HINT_DOOR_ROTATING:    shHint.icon = SI_DOORROTATE; shHint.label = "Open"; break;
	case HINT_DOOR_LOCKED:      shHint.icon = SI_DOORLOCKED; shHint.label = "Locked"; break;
	case HINT_DOOR_ROTATING_LOCKED: shHint.icon = SI_DOORROTATELOCKED; shHint.label = "Locked"; break;
	case HINT_MG42:             shHint.icon = SI_MG42; shHint.label = "Man the gun"; break;
	case HINT_BREAKABLE:        shHint.icon = SI_BREAKABLE; shHint.label = "Break"; shHint.bar = 1; break;
	case HINT_BREAKABLE_DYNAMITE: shHint.icon = SI_BREAKABLEDYN; shHint.label = "Explosives only"; shHint.bar = 1; break;
	case HINT_CHAIR:
		// only pick-up-able when unarmed or holding a one-handed weapon (retail rule)
		if ( cg.predictedPlayerState.weapon && !( WEAPS_ONE_HANDED & ( 1 << ( cg.predictedPlayerState.weapon ) ) ) ) {
			shHint.icon = SI_NOACTIVATE;
			shHint.label = "Can't use";
			Q_strncpyz( subBuf, "Two-handed weapon", sizeof( subBuf ) );
		} else {
			shHint.icon = SI_GRAB;
			shHint.label = "Pick up";
		}
		break;
	case HINT_ALARM:            shHint.icon = SI_ALARM; shHint.label = "Alarm"; break;
	case HINT_HEALTH:           shHint.icon = SI_HEALTH; shHint.label = "Health"; break;
	case HINT_TREASURE:         shHint.icon = SI_TREASURE; shHint.label = "Treasure"; break;
	case HINT_KNIFE:            shHint.icon = SI_KNIFE; shHint.label = "Knife"; break;
	case HINT_LADDER:           shHint.icon = SI_LADDER; shHint.label = "Climb"; break;
	case HINT_BUTTON:           shHint.icon = SI_BUTTON; shHint.label = "Press"; break;
	case HINT_WATER:            shHint.icon = SI_WATER; shHint.label = "Water"; break;
	case HINT_CAUTION:          shHint.icon = SI_CAUTION; shHint.label = "Caution"; break;
	case HINT_DANGER:           shHint.icon = SI_DANGER; shHint.label = "Danger"; break;
	case HINT_SECRET:           shHint.icon = SI_SECRET; shHint.label = "Secret"; break;
	case HINT_QUESTION:         shHint.icon = SI_QUESTION; break;
	case HINT_EXCLAMATION:      shHint.icon = SI_EXCLAMATION; break;
	case HINT_CLIPBOARD:        shHint.icon = SI_CLIPBOARD; shHint.label = "Read"; break;
	case HINT_WEAPON:           shHint.icon = SI_WEAPON; shHint.label = "Weapon"; break;
	case HINT_AMMO:             shHint.icon = SI_AMMO; shHint.label = "Ammo"; break;
	case HINT_ARMOR:            shHint.icon = SI_ARMOR; shHint.label = "Armor"; break;
	case HINT_POWERUP:          shHint.icon = SI_POWERUP; shHint.label = "Power-up"; break;
	case HINT_HOLDABLE:         shHint.icon = SI_HOLDABLE; shHint.label = "Item"; break;
	case HINT_INVENTORY:        shHint.icon = SI_INVENTORY; shHint.label = "Inventory"; break;
	case HINT_EXIT:
		exitStats = qtrue;
	// fallthrough
	case HINT_EXIT_FAR:
		shHint.icon = SI_EXIT;
		shHint.label = "Exit";
		shHint.bar = 2;
		break;
	case HINT_NOEXIT:
		exitStats = qtrue;
	// fallthrough
	case HINT_NOEXIT_FAR:
		shHint.icon = SI_NOEXIT;
		shHint.label = "Exit locked";
		shHint.ember = qtrue;
		shHint.bar = 3;
		Q_strncpyz( subBuf, "Complete the objectives first", sizeof( subBuf ) );
		break;
	default:
		// player/team markers and anything new: retail artwork, no label
		shHint.retail = cgs.media.hintShaders[hint];
		break;
	}

	if ( exitStats ) {
		cg.exitStatsFade = 250;     // fade-up time, as retail
		if ( !cg.exitStatsTime ) {
			cg.exitStatsTime = cg.time;
		}
		if ( !cg_paused.integer ) {
			float *sc = CG_FadeColor( cg.cursorHintTime, cg.cursorHintFade );
			if ( sc ) {
				float a = sc[3];
				if ( cg.time < cg.exitStatsTime + cg.exitStatsFade ) {
					a = (float)( cg.time - cg.exitStatsTime ) / (float)cg.exitStatsFade;
				}
				shHint.statsAlpha = SH_Clamp01( a );
				shHint.statsOpen = ( hint == HINT_EXIT );
			}
		}
	}

	color = CG_FadeColor( cg.cursorHintTime, cg.cursorHintFade );
	if ( !color ) {
		trap_R_SetColor( NULL );
		cg.exitStatsTime = 0;           // exit stats fade up again next time
		cg.cursorHintIcon = HINT_NONE;  // clear the hint
		shHint.statsAlpha = 0;
		return;
	}
	shHint.alpha = color[3];
	if ( cg_cursorHints.integer == 3 ) {
		shHint.alpha *= 0.5f + 0.5f * sin( (float)cg.time / 150.0f );
	}

	// bar value (retail: only while the hint is refreshed this frame)
	if ( cg.time - cg.cursorHintTime ) {
		if ( shHint.bar != 2 && shHint.bar != 3 ) {
			shHint.bar = 0;
		}
	}
	if ( shHint.bar == 2 || shHint.bar == 3 ) {
		// the game reports distance (0..255 units); fill shows closeness
		float dist = cg.cursorHintValue;
		shHint.value = 1.0f - SH_Clamp01( dist / 255.0f );
		if ( shHint.bar == 2 ) {
			float m = dist * 0.0254f;
			if ( m < 1.5f ) {
				Q_strncpyz( subBuf, "Step forward", sizeof( subBuf ) );
			} else {
				Com_sprintf( subBuf, sizeof( subBuf ), "%i m away", (int)( m + 0.5f ) );
			}
		}
	} else if ( shHint.bar == 1 ) {
		if ( !cg.cursorHintValue ) {
			shHint.bar = 0;
		}
		shHint.value = SH_Clamp01( cg.cursorHintValue / 255.0f );
	} else if ( cg.cursorHintValue && !( cg.time - cg.cursorHintTime ) && shHint.icon >= 0 ) {
		shHint.bar = 4;
		shHint.value = SH_Clamp01( cg.cursorHintValue / 255.0f );
	}

	if ( subBuf[0] ) {
		Q_strncpyz( sub, subBuf, sizeof( sub ) );
		shHint.sub = sub;
	}
	shHint.show = ( shHint.icon >= 0 || shHint.retail );
}

static void SH_DrawHintChip( void ) {
	float cx = shW * 0.5f, top = shH * 0.5f + D( 34 ), a = shHint.alpha, y;
	const float *col = shHint.ember ? shEmber : shFocus;

	if ( !shHint.show || a <= 0 ) {
		return;
	}

	SH_SetColor( shBlack, a );
	SH_Pic( cx - D( 37 ), top, D( 74 ), D( 74 ), sh.disc );
	if ( shHint.icon >= 0 ) {
		SH_Icon( cx - D( 26 ), top + D( 11 ), D( 52 ), sh.icon[shHint.icon], col, a );
	} else if ( shHint.retail ) {
		SH_SetColor( colorWhite, a );
		SH_Pic( cx - D( 24 ), top + D( 13 ), D( 48 ), D( 48 ), shHint.retail );
	}
	y = top + D( 74 );

	if ( shHint.label ) {
		float px = SH_LabelSize( 16 );
		y += D( 8 );
		SH_Tag( cx + px * 0.12f, y + px * SH_BASE_TOP, shHint.label, 16, 0.24f, col, a, SHA_CENTER );
		y += px;
	}

	if ( shHint.bar == 1 ) {
		int i, on = (int)( shHint.value * 10 + 0.5f );
		float x0 = cx - D( 167 ) * 0.5f;
		if ( on < 1 && shHint.value > 0 ) {
			on = 1;
		}
		y += D( 8 );
		for ( i = 0; i < 10; i++ ) {
			SH_Fill( x0 + i * D( 17 ), y + D( 5 ), D( 14 ), D( 1 ), shBlack, 0.6f * a );
			SH_Fill( x0 + i * D( 17 ), y, D( 14 ), D( 5 ), i < on ? shBrass : shIvory, ( i < on ? 1.0f : 0.18f ) * a );
		}
		y += D( 5 );
	} else if ( shHint.bar == 2 || shHint.bar == 3 ) {
		qboolean locked = shHint.bar == 3;
		const float *bc = locked ? shEmber : shBrass;
		float x0 = cx - D( 182 ) * 0.5f, ty;
		y += D( 8 );
		ty = y + D( 9 );
		if ( locked ) {
			float sx;
			SH_Fill( x0, ty + D( 4 ), D( 150 ), D( 1 ), shBlack, 0.55f * a );
			for ( sx = 0; sx < D( 150 ); sx += D( 12 ) ) {
				SH_Fill( x0 + sx, ty, ( D( 8 ) < D( 150 ) - sx ? D( 8 ) : D( 150 ) - sx ), D( 4 ), shEmber, 0.35f * a );
			}
			SH_Fill( x0, ty, D( 150 ) * shHint.value, D( 4 ), bc, a );
		} else {
			SH_Track( x0, ty, D( 150 ), D( 4 ), shHint.value, bc, 1, a );
		}
		SH_Icon( x0 + D( 160 ), y, D( 22 ), sh.icon[locked ? SI_NOEXIT : SI_EXIT], bc, a );
		y += D( 22 );
	} else if ( shHint.bar == 4 ) {
		y += D( 8 );
		SH_Track( cx - D( 75 ), y, D( 150 ), D( 4 ), shHint.value, shBrass, 1, a );
		y += D( 4 );
	}

	if ( shHint.sub ) {
		y += D( 8 );
		SH_Text( cx, y + SH_LabelSize( 15 ) * SH_BASE_TOP, shHint.sub, SHF_SEMI, SH_LabelSize( 15 ), 0, shIvory, 0.85f * a, SHA_CENTER );
	}
}

// Left-hand mission stats card (replaces the retail grey box with a green title)
static void SH_DrawStatsCard( float a, qboolean open ) {
	const char *str = CG_ConfigString( CS_MISSIONSTATS );
	char buf[MAX_STRING_CHARS], *p, *tok;
	int vars[10], n = 0, i;
	float x0 = D( 120 ), top = D( 250 ), wcard = D( 520 ), y, tw, panel = D( 900 );
	const char *labels[5] = { "Time", "Objectives", "Secret areas", "Treasure", "Attempts" };
	char values[5][32];
	const float *vcol[5];

	if ( !str || !str[0] || a <= 0 ) {
		return;
	}
	Q_strncpyz( buf, str[0] && str[1] == '=' ? str + 2 : str, sizeof( buf ) );
	for ( p = buf; *p; p++ ) {
		if ( *p == ',' ) {
			*p = ' ';
		}
	}
	p = buf;
	while ( n < 10 ) {
		tok = COM_Parse( &p );
		if ( !tok[0] ) {
			break;
		}
		vars[n++] = atoi( tok );
	}
	if ( n < 10 ) {
		return;
	}

	// keep the card clear of the exit indicator under the crosshair on narrow (4:3, 5:4) screens
	if ( wcard > shW * 0.5f - D( 110 ) - x0 ) {
		wcard = shW * 0.5f - D( 110 ) - x0;
	}

	// backdrop: void .85 -> .55 at 55% -> 0, full height
	SH_SetColor( shVoid, a );
	trap_R_DrawStretchPic( 0, 0, panel * 0.55f, shH, 0.15f, 0, 0.45f, 1, sh.ramp );
	trap_R_DrawStretchPic( panel * 0.55f, 0, panel * 0.45f, shH, 0.45f, 0, 1.0f, 1, sh.ramp );

	// title + brass rule
	tw = SH_Tag( x0, top + D( 24.6f ), "Mission stats", 24, 0.34f, shBrass, a, SHA_LEFT );
	SH_Fill( x0 + tw + D( 26 ), top + D( 17 ), wcard - tw - D( 26 ), D( 1 ), shBrass, 0.5f * a );

	Com_sprintf( values[0], sizeof( values[0] ), "%02i:%02i:%02i", vars[0], vars[1], vars[2] );
	Com_sprintf( values[1], sizeof( values[1] ), "%i / %i", vars[3], vars[4] );
	Com_sprintf( values[2], sizeof( values[2] ), "%i / %i", vars[5], vars[6] );
	Com_sprintf( values[3], sizeof( values[3] ), "%i / %i", vars[7], vars[8] );
	Com_sprintf( values[4], sizeof( values[4] ), "%i", vars[9] );
	vcol[0] = vcol[2] = vcol[4] = shFocus;
	vcol[1] = vars[3] < vars[4] ? shEmber : shFocus;
	vcol[3] = shBrass;

	y = top + D( 34.2f + 30 );
	for ( i = 0; i < 5; i++ ) {
		float base = y + D( 14 + 25.6f );
		SH_Text( x0, base, labels[i], SHF_SEMI, D( 25 ), 0, shIvory, 0.72f * a, SHA_LEFT );
		SH_Text( x0 + wcard, base, values[i], SHF_SEMI, D( 25 ), 0, vcol[i], a, SHA_RIGHT );
		y += D( 63.6f );
		SH_Fill( x0, y, wcard, D( 1 ), shIvory, 0.1f * a );
		y += D( 1 );
	}

	y += D( 36 );
	SH_Tag( x0, y + D( 21.5f ), open ? "Proceed forward to exit" : "Exit not yet available", 21, 0.16f,
			open ? shFocus : shIvory, ( open ? 1.0f : 0.5f ) * a, SHA_LEFT );
}

/*
==============================================================================
Weapon select strip (number keys), called from CG_DrawWeaponSelect
==============================================================================
*/

void CG_SigilHUD_WeaponSelect( float fade ) {
	int bank, i, cur = cg.weaponSelect, curBank = 0, curCycle = 0, key;
	int owned = cg.snap->ps.weapons[0];
	float xr, y, a;
	char k[4];

	SH_BeginFrame();
	shAlpha = fade;

	if ( !CG_WeaponIndex( cur, &curBank, &curCycle ) ) {
		CG_WeaponIndex( CG_AltWeapon( cur ), &curBank, &curCycle );
	}

	// darkening ramp along the right edge
	SH_SetColor( shVoid, 0.78f );
	trap_R_DrawStretchPic( shW - D( 620 ), 0, D( 620 ), shH, 1, 0, 0, 1, sh.ramp );

	xr = shW - D( 56 );
	y = D( 120 );
	for ( bank = 1; bank < MAX_WEAP_BANKS; bank++ ) {
		int list[MAX_WEAPS_IN_BANK], count = 0;
		for ( i = 0; i < MAX_WEAPS_IN_BANK; i++ ) {
			int wpn = weapBanks[bank][i];
			if ( wpn && ( owned & ( 1 << wpn ) ) ) {
				list[count++] = wpn;
			}
		}
		if ( !count ) {
			continue;
		}
		key = bank % 10;
		Com_sprintf( k, sizeof( k ), "%i", key );

		if ( bank != curBank ) {
			a = 0.5f;
			SH_Text( xr - D( 15 ), y + D( 20 ) + D( 20 ) * 0.33f, k, SHF_BOLD, D( 20 ), 0, shFocus, a, SHA_CENTER );
			SH_Silhouette( xr - D( 30 + 16 + 90 ), y + D( 2 ), D( 90 ), D( 36 ), list[0], shIvory, a * 0.92f, qfalse );
			y += D( 40 + 12 );
		} else {
			float px = SH_LabelSize( 12 );
			float colW[MAX_WEAPS_IN_BANK], rowW = 0, x, rowH = D( 12 + 62 + 8 + 12 ) + px;
			for ( i = 0; i < count; i++ ) {
				const shWeapInfo_t *wi = SH_WeapInfo( list[i] );
				float nw = wi ? SH_TextWidth( SH_Upper( wi->name ), SHF_BOLD, px, 0.3f ) : 0;
				colW[i] = nw > D( 140 ) ? nw : D( 140 );
				rowW += colW[i] + ( i ? D( 22 ) : 0 );
			}
			rowW += D( 28 ) + D( 22 ) + D( 30 + 14 );
			// brass wash (right -> transparent) and a 6px brass edge
			SH_SetColor( shBrass, 0.3f );
			trap_R_DrawStretchPic( xr - rowW, y, rowW, rowH, 1, 0, 0, 1, sh.ramp );
			SH_Fill( xr - D( 6 ), y, D( 6 ), rowH, shBrass, 1 );

			SH_Text( xr - D( 14 + 15 ), y + rowH * 0.5f + D( 26 ) * 0.33f, k, SHF_BOLD, D( 26 ), 0, shFocus, 1, SHA_CENTER );
			x = xr - D( 30 + 14 ) - D( 22 );
			for ( i = count - 1; i >= 0; i-- ) {
				int wpn = list[i];
				qboolean isCur = ( wpn == cur || CG_AltWeapon( wpn ) == cur );
				const shWeapInfo_t *wi = SH_WeapInfo( isCur ? cur : wpn );
				float ca = isCur ? 1.0f : 0.45f, cx = x - colW[i] * 0.5f;
				qboolean empty = !CG_SigilWeaponHasAmmo( wpn );
				SH_Silhouette( cx - D( 70 ), y + D( 12 ), D( 140 ), D( 62 ), wpn, shIvory, ca * ( empty ? 0.5f : 1.0f ), qfalse );
				if ( wi ) {
					SH_Tag( cx + px * 0.15f, y + D( 12 + 62 + 8 ) + px * SH_BASE_TOP, wi->name, 12, 0.3f,
							empty ? shEmber : ( isCur ? shFocus : shIvory ), isCur ? 1.0f : 0.45f * 0.75f, SHA_CENTER );
				}
				x -= colW[i] + D( 22 );
			}
			y += rowH + D( 12 );
		}
	}
	trap_R_SetColor( NULL );
}

/*
==============================================================================
Entry point (replaces Menu_PaintAll for the in-game HUD)
==============================================================================
*/

void CG_SigilHUD_Draw( void ) {
	SH_BeginFrame();
	SH_PrepareHint();

	if ( shHint.statsAlpha > 0 ) {
		SH_DrawStatsCard( shHint.statsAlpha, shHint.statsOpen );
	}

	// weapon-select strip first, so its darkening ramp sits under the ammo cluster
	if ( cg.weaponSelect && cg.predictedPlayerState.stats[STAT_HEALTH] > 0 ) {
		float *sel = CG_FadeColor( cg.weaponSelectTime, WEAPON_SELECT_TIME );
		if ( sel ) {
			CG_SigilHUD_WeaponSelect( sel[3] );
		}
	}

	// HUD Alpha controls the persistent readouts. Context prompts stay legible.
	shAlpha = SH_Clamp01( cg_hudAlpha.value ) * ( 1.0f - 0.55f * shHint.statsAlpha );
	SH_DrawStability();
	SH_DrawVitals();
	SH_DrawWeaponCluster();

	shAlpha = 1.0f;
	SH_DrawHintChip();
	trap_R_SetColor( NULL );
}

/*
==============================================================================
Notices, mission failed, cutscene hint, pickups, holdables (2026-12-01)
Bench: project/model-review/concepts/index.html (Transition screens).
==============================================================================
*/

typedef enum { SHN_NEUTRAL, SHN_GOOD, SHN_BLOCKED } shNoticeKind_t;
static shNoticeKind_t shNoticeKind;
static int shFailPrintTime;     // == cg.centerPrintTime while the current center print is a mission fail

// called from CG_CenterPrint with the untranslated string (after cg.centerPrintTime is set)
void CG_SigilHUD_NoteCenterPrint( const char *key ) {
	shFailPrintTime = 0;
	shNoticeKind = SHN_NEUTRAL;
	if ( !key ) {
		return;
	}
	if ( !Q_strncmp( key, "missionfail", 11 ) ) {
		shFailPrintTime = cg.centerPrintTime;
	} else if ( !Q_stricmp( key, "gamesaved" ) || !Q_stricmp( key, "secretarea" ) || !Q_stricmp( key, "drankwine" ) ) {
		shNoticeKind = SHN_GOOD;
	} else if ( !Q_stricmp( key, "objectivesnotcomplete" ) || !Q_stricmp( key, "noitem" ) ) {
		shNoticeKind = SHN_BLOCKED;
	}
}

// split a center print into lines (newline or a literal backslash + n), max 4
static int SH_SplitLines( const char *s, char lines[4][128] ) {
	int n = 0, l = 0;
	memset( lines, 0, 4 * 128 );
	for ( ; *s && n < 4; s++ ) {
		if ( *s == '\n' || ( s[0] == '\\' && s[1] == 'n' ) ) {
			if ( s[0] == '\\' ) {
				s++;
			}
			if ( l ) {
				n++;
			}
			l = 0;
			continue;
		}
		if ( l < 127 ) {
			lines[n][l++] = *s;
		}
	}
	if ( l && n < 4 ) {
		n++;
	}
	return n;
}

static void SH_Diamond( float cx, float cy, float size, qboolean hollow, const vec4_t c, float a ) {
	qhandle_t h = hollow ? sh.diamondO : sh.diamond;
	if ( !h ) {
		SH_Fill( cx - size * 0.35f, cy - size * 0.35f, size * 0.7f, size * 0.7f, c, a );
		return;
	}
	SH_SetColor( shBlack, a * 0.6f );
	SH_Pic( cx - size * 0.5f, cy - size * 0.5f + D( 1.5f ), size, size, h );
	SH_SetColor( c, a );
	SH_Pic( cx - size * 0.5f, cy - size * 0.5f, size, size, h );
}

static void SH_DrawMissionFailed( void ) {
	char lines[4][128];
	int n = SH_SplitLines( cg.centerPrint, lines );
	qboolean dead = cg.snap && cg.snap->ps.stats[STAT_HEALTH] <= 0;
	float t = (float)( cg.time - shFailPrintTime );
	float a = SH_Clamp01( t / 700.0f ), x = shW * 0.0625f, y = shH * 0.40f;
	float rule, size = D( 52 );
	int i;
	const char *next = dead ? "Press Fire or Use to load your last save" : "Returning to your last save";

	// darken and cool the frozen scene, heavier on the text side
	SH_Fill( 0, 0, shW, shH, shVoid, 0.45f * a );
	SH_SetColor( shVoid, 0.55f * a );
	trap_R_DrawStretchPic( 0, 0, shW * 0.62f, shH, 1, 0, 0, 1, sh.ramp );
	SH_Fill( 0, 0, shW, shH, shEmber, 0.05f * a );

	SH_Tag( x, y, "Mission failed", 20, 0.24f, shBrass, 0.85f * a, SHA_LEFT );
	// The first line is the heading. Some translated reasons span several lines.
	if ( n <= 1 && dead ) {
		Q_strncpyz( lines[1], "You were killed.", sizeof( lines[1] ) );
		n = 2;
	}
	for ( i = 1; i < n; i++ ) {
		float width = SH_TextWidth( lines[i], SHF_SEMI, size, 0 );
		if ( width > shW - 2 * x ) {
			size *= ( shW - 2 * x ) / width;
		}
	}
	for ( i = 1; i < n; i++ ) {
		SH_Text( x, y + D( 64 + 60 * ( i - 1 ) ), lines[i], SHF_SEMI, size, 0, shFocus, a, SHA_LEFT );
	}
	rule = y + D( n > 1 ? 96 + 60 * ( n - 2 ) : 28 );
	SH_Fill( x, rule, D( 420 ), D( 1.5f ), shBrass, 0.55f * a );
	if ( !dead || t > 1700 ) {
		float na = dead ? a * SH_Clamp01( ( t - 1700 ) / 500.0f ) : a;
		SH_Text( x, rule + D( 44 ), next, SHF_SEMI, D( 26 ), 0, shIvory, 0.72f * na, SHA_LEFT );
	}
}

// replaces CG_DrawCenterString while the Sigil HUD is active; returns qfalse to fall back to retail
qboolean CG_SigilHUD_DrawCenter( void ) {
	char lines[4][128];
	float *fade, a, y, px;
	int n, i;
	qboolean caps;

	if ( !CG_SigilHUD_Active() || !cg.centerPrintTime ) {
		return qfalse;
	}
	SH_BeginFrame();

	if ( shFailPrintTime && shFailPrintTime == cg.centerPrintTime ) {
		if ( ( cg.snap && cg.snap->ps.stats[STAT_HEALTH] <= 0 ) || cg.time - shFailPrintTime < 12000 ) {
			SH_DrawMissionFailed();
			trap_R_SetColor( NULL );
		}
		return qtrue;
	}

	fade = CG_FadeColor( cg.centerPrintTime, 1000 * cg_centertime.value );
	if ( !fade ) {
		return qtrue;
	}
	a = fade[3];
	n = SH_SplitLines( cg.centerPrint, lines );
	if ( !n ) {
		return qtrue;
	}
	// short single notices read as a brass-marked tag; anything longer (map messages) as a sentence
	caps = ( n == 1 && strlen( lines[0] ) <= 32 );
	px = caps ? 22.0f : 28.0f;
	y = shH * 0.22f;

	for ( i = 0; i < n; i++ ) {
		float w;
		if ( caps ) {
			w = SH_TextWidth( SH_Upper( lines[i] ), SHF_BOLD, D( px ), 0.16f );
			if ( shNoticeKind != SHN_NEUTRAL ) {
				SH_Diamond( shW * 0.5f - w * 0.5f - D( 11 ), y - D( px ) * 0.36f, D( 16 ), shNoticeKind == SHN_BLOCKED,
							shNoticeKind == SHN_GOOD ? shBrass : shIvory, a );
			}
			SH_Tag( shW * 0.5f + ( shNoticeKind != SHN_NEUTRAL ? D( 11 ) : 0 ), y, lines[i], px, 0.16f,
					shNoticeKind == SHN_BLOCKED ? shIvory : shFocus, a, SHA_CENTER );
		} else {
			SH_Text( shW * 0.5f, y, lines[i], SHF_SEMI, D( px ), 0, shFocus, a, SHA_CENTER );
		}
		y += D( px * 1.45f );
	}
	trap_R_SetColor( NULL );
	return qtrue;
}

// Show the prompt once per sequence, including when the camera cuts between shots.
void CG_SigilHUD_Cutscene( void ) {
	float a, barH, t, x, cy, kw, kh, px, stroke;
	if ( !cg.cameraMode ) {
		shCamWas = qfalse;
		return;
	}
	if ( !shCamWas || cg.time < shCamStart ) {
		shCamWas = qtrue;
		shCamStart = cg.time;
	}
	t = (float)( cg.time - shCamStart );
	if ( t < 600 || t > 6500 || !shCamCanSkip || !cg_draw2D.integer || !CG_SigilHUD_Active() ) {
		return;
	}
	a = SH_Clamp01( ( t - 600 ) / 500.0f ) * SH_Clamp01( ( 6500 - t ) / 800.0f );
	// CG_DrawFlashBlend has already painted the camera's scripted fade.
	a = a * a * ( 3.0f - 2.0f * a ) * SH_Clamp01( 1.0f - cgs.scrFadeAlphaCurrent );
	if ( a <= 0 ) {
		return;
	}
	SH_BeginFrame();
	barH = shH - cg.refdef.y - cg.refdef.height;
	px = D( 18 ) < 13 ? 13 : D( 18 );
	kh = floor( px * 1.75f + 0.5f );
	if ( barH < kh ) {
		return;
	}
	cy = shH - barH * 0.5f;
	x = shW * 0.9375f;
	x -= SH_Text( x, cy + px * 0.36f, "SKIP", SHF_BOLD, px * 1.1f, 0.14f, shIvory, 0.85f * a, SHA_RIGHT );

	// A brass keycap with a whole-pixel border, including at 720p.
	kw = floor( SH_TextWidth( "ESC", SHF_BOLD, px, 0.08f ) + px + 0.5f );
	x = floor( x - px * 0.75f - kw );
	cy = floor( cy - kh * 0.5f );
	stroke = floor( D( 1 ) + 0.5f );
	if ( stroke < 1 ) {
		stroke = 1;
	}
	SH_Fill( x, cy, kw, stroke, shBrass, 0.65f * a );
	SH_Fill( x, cy + kh - stroke, kw, stroke, shBrass, 0.65f * a );
	SH_Fill( x, cy + stroke, stroke, kh - 2 * stroke, shBrass, 0.65f * a );
	SH_Fill( x + kw - stroke, cy + stroke, stroke, kh - 2 * stroke, shBrass, 0.65f * a );
	SH_Text( x + kw * 0.5f + px * 0.04f, cy + kh * 0.5f + px * 0.33f, "ESC", SHF_BOLD, px, 0.08f, shBrass, a, SHA_CENTER );
	trap_R_SetColor( NULL );
}

// item pickup line above the vitals (replaces CG_DrawPickupItem's 10px text)
qboolean CG_SigilHUD_Pickup( const char *text, int item ) {
	float *fade, a, x, y, M;
	qhandle_t icon = 0;
	if ( !CG_SigilHUD_Active() ) {
		return qfalse;
	}
	fade = CG_FadeColor( cg.itemPickupTime, 3000 );
	if ( !fade ) {
		return qtrue;
	}
	SH_BeginFrame();
	a = fade[3];
	M = D( 56 );
	x = M;
	y = shH - M - D( 120 ) - D( cg_youGotMail.integer ? 48 : 0 );
	if ( item > 0 && item < bg_numItems ) {
		icon = cg_items[item].icons[0];
	}
	if ( icon ) {
		vec4_t c = { 1, 1, 1, a };
		SH_SetColor( shBlack, 0.5f * a );
		SH_Pic( x, y - D( 30 ) + D( 2 ), D( 38 ), D( 38 ), icon );
		trap_R_SetColor( c );
		SH_Pic( x, y - D( 30 ), D( 38 ), D( 38 ), icon );
		x += D( 38 + 14 );
	} else {
		SH_Diamond( x + D( 8 ), y - D( 9 ), D( 14 ), qfalse, shBrass, a );
		x += D( 16 + 12 );
	}
	SH_Text( x, y, text, SHF_SEMI, D( 26 ), 0, shFocus, a, SHA_LEFT );
	trap_R_SetColor( NULL );
	return qtrue;
}

// holdable select: a Sigil row of item icons, lower centre
qboolean CG_SigilHUD_HoldableSelect( void ) {
	int bits, i, count = 0;
	float *fade, a, x, y, size, gap;
	if ( !CG_SigilHUD_Active() ) {
		return qfalse;
	}
	if ( cg.predictedPlayerState.stats[STAT_HEALTH] <= 0 ) {
		return qtrue;
	}
	fade = CG_FadeColor( cg.holdableSelectTime, HOLDABLE_SELECT_TIME );
	if ( !fade ) {
		return qtrue;
	}
	cg.itemPickupTime = 0;
	bits = cg.snap->ps.stats[STAT_HOLDABLE_ITEM];
	for ( i = 1; i <= HI_BOOK3; i++ ) {
		if ( ( bits & ( 1 << i ) ) && cg.predictedPlayerState.holdable[i] ) {
			count++;
		}
	}
	if ( !count ) {
		return qtrue;
	}
	SH_BeginFrame();
	a = fade[3];
	size = D( 64 );
	gap = D( 26 );
	x = shW * 0.5f - ( count * size + ( count - 1 ) * gap ) * 0.5f;
	y = shH * 0.70f;
	for ( i = 1; i <= HI_BOOK3; i++ ) {
		int amount = cg.predictedPlayerState.holdable[i];
		gitem_t *item;
		qhandle_t icon;
		qboolean cur = ( i == cg.holdableSelect );
		vec4_t c;
		if ( !( bits & ( 1 << i ) ) || !amount || !( item = BG_FindItemForHoldable( i ) ) ) {
			continue;
		}
		CG_RegisterItemVisuals( item - bg_itemlist );
		icon = cg_items[item - bg_itemlist].icons[i == HI_WINE ? 2 - ( ( amount > 3 ? 3 : amount ) - 1 ) : 0];
		if ( cur ) {
			SH_Fill( x - D( 10 ), y - D( 10 ), size + D( 20 ), size + D( 20 ), shBrass, 0.16f * a );
			SH_Fill( x - D( 10 ), y + size + D( 8 ), size + D( 20 ), D( 2 ), shBrass, a );
		}
		c[0] = c[1] = c[2] = 1;
		c[3] = a * ( cur ? 1.0f : 0.5f );
		trap_R_SetColor( c );
		SH_Pic( x, y, size, size, icon );
		if ( amount > 1 ) {
			char num[8];
			Com_sprintf( num, sizeof( num ), "%i", amount );
			SH_Text( x + size, y + size, num, SHF_BOLD, D( 22 ), 0, shFocus, a, SHA_RIGHT );
		}
		x += size + gap;
	}
	if ( cg.holdableSelect ) {
		gitem_t *item = BG_FindItemForHoldable( cg.holdableSelect );
		if ( item && cgs.itemPrintNames[item - bg_itemlist][0] ) {
			SH_Tag( shW * 0.5f, y + size + D( 46 ), cgs.itemPrintNames[item - bg_itemlist], 16, 0.2f, shFocus, a, SHA_CENTER );
		}
	}
	trap_R_SetColor( NULL );
	return qtrue;
}
