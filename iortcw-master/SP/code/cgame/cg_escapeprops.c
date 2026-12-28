// Escape's visual prop layer. Authoritative entities, brush collision, scripts
// and visibility data remain in the original map. Positions are in BSP units.
#include "cg_local.h"

enum { SKULL, CHAINS, CHEST, BOARD, DESK, CELL, TYPEWRITER, HANDLE, BANK, RADIO, SMALL, KEY, MIC, SKULL_FAR, CHAINS_FAR, MODEL_COUNT };
static const char *const modelNames[MODEL_COUNT] = {
	"skull", "chains", "chest", "board", "desk", "cell", "typewriter", "handle",
	"bank", "radio", "small", "key", "mic", "skull_far", "chains_far"
};

typedef struct {
	int model;
	vec3_t pos;
	float yaw, scale;
	int brush; // Attach detail only while this breakable brush is present.
} escapeProp_t;

// Local +X faces out from a wall. Chest origins lie in the lid plane.
// Keep the registration list aligned with the geometry checks in build.py.
static const escapeProp_t scenery[] = {
	{ SKULL, {1844,1682,-781}, 315, .5f },
	{ SKULL, {1520,1234,-792}, 225, .5f },
	{ SKULL, {1704,34,-782}, 115, .5f },
	{ SKULL, {332,282,-524}, 107, .5f },
	{ SKULL, {318,282,-524}, 90, .55f },
	{ SKULL, {379,282,-558}, 135, .55f },
	{ SKULL, {-3040,853,184}, 225, 1 },
	{ CHAINS, {856,480,-504}, 180, 1 },
	{ CHAINS, {1680,1696,-736}, 270, 1 },
	{ CHAINS, {1472,1376,-736}, 0, 1 },
	{ CHAINS, {1408,16,-736}, 90, 1 },
	{ CHAINS, {1664,16,-736}, 90, 1 },
	{ CHAINS, {1496,768,-666}, 0, 1.5f },
	{ CHAINS, {1816,1696,-736}, 270, 1 },
	{ CHAINS, {45,315,-528}, 23, 1 },
	{ CHAINS, {288,448,-528}, 0, 1 },
	{ CHEST, {-222,125,-360}, 180, 1 },
	{ CHEST, {-274,171,-360}, 135, 1 },
	{ CHEST, {-222,167,-360}, 0, 1 },
	{ CHEST, {-1452,588,-40}, 90, 1 },
	{ CHEST, {-1452,708,-40}, 90, 1 },
	{ CHEST, {-1452,820,-40}, 90, 1 },
	{ CHEST, {-1452,940,-40}, 90, 1 },
	{ CHEST, {-3771,703,152}, 90, 1 },
	{ CHEST, {-3772,575,152}, 90, 1 },
	{ CHEST, {-3771,447,152}, 90, 1 },
	{ BOARD, {4,488,-521}, 0, 1 },
	{ DESK, {280,-56,488}, 0, 1 },
	{ CELL, {1844,1682,-784}, 0, 1 },
	{ SMALL, {-983,534,-340}, -90, .82f, 197 },
	{ BANK, {-988,584,-338}, -90, 1, 198 },
	{ MIC, {-976,584,-346}, -90, 1, 89 },
	{ KEY, {-974.5f,604.5f,-344}, -90, 1, 88 },
	{ MIC, {333,-77,488}, 0, 1, 86 },
	{ KEY, {316.5f,-71.5f,490}, 0, 1, 199 },
	{ SMALL, {278,-93,496}, 0, 1, 200 },
	{ BANK, {334,-95,496}, 0, 1, 201 },
	{ RADIO, {238,-95,496}, 0, 1, 202 }
};

static qhandle_t models[MODEL_COUNT];
static qboolean active;
static const char *const baked[] = {
	"models/mapobjects/Skull/skull", "textures/metal_misc/ametal_m03man"
};

void CG_InitEscapeProps( void ) {
	int i, typeIndex = 0;
	char enabled[16];
	vec3_t mins, maxs;

	active = qfalse;
	if ( Q_stricmp( cgs.mapname, "maps/escape1.bsp" ) || cgs.numInlineModels != 230 ) return;
	trap_Cvar_VariableStringBuffer( "r_surfacePacks", enabled, sizeof( enabled ) );
	if ( !strcmp( enabled, "0" ) ) return;
	// Check the actual brush before binding the handle to mover 31.
	trap_R_ModelBounds( cgs.inlineDrawModel[31], mins, maxs );
	if ( fabs( mins[0] + 1 ) > .1 || fabs( maxs[1] - 5 ) > .1 || fabs( maxs[2] - 11 ) > .1 ) return;
	for ( i = 1; i < MAX_MODELS; ++i ) {
		const char *name = CG_ConfigString( CS_MODELS + i );
		if ( !Q_stricmp( name, "models/mapobjects/furniture/type.md3" ) ||
		     !Q_stricmp( name, "models/mapobjects/furniture/type.mdc" ) ) {
			typeIndex = i;
			break;
		}
	}
	if ( !typeIndex || trap_FS_FOpenFile( "models/e1props/atlas.png", NULL, FS_READ ) <= 0 ||
	     trap_FS_FOpenFile( "models/e1props/bone.png", NULL, FS_READ ) <= 0 ||
	     !trap_R_RegisterShader( "e1props/hidden" ) ) return;
	for ( i = 0; i < MODEL_COUNT; ++i ) {
		models[i] = trap_R_RegisterModel( va( "models/e1props/%s.md3", modelNames[i] ) );
		if ( !models[i] ) {
			CG_Printf( "Escape props incomplete. Keeping original geometry.\n" );
			return;
		}
	}

	// The server still owns destruction of the radio desk prop and the
	// scripted lever pivot. Never leave static duplicates of those models.
	cgs.gameModels[typeIndex] = models[TYPEWRITER];
	cgs.inlineDrawModel[31] = models[HANDLE];
	for ( i = 0; i < ARRAY_LEN( baked ); ++i ) {
		trap_R_RemapShader( baked[i], "e1props/hidden", "0" );
	}
	active = qtrue;
	CG_Printf( "Escape props: %d placements, typewriter %d, handle *31\n", (int)ARRAY_LEN( scenery ), typeIndex );
}

void CG_ShutdownEscapeProps( void ) {
	int i;
	if ( !active ) return;
	for ( i = 0; i < ARRAY_LEN( baked ); ++i ) {
		trap_R_RemapShader( baked[i], baked[i], "0" );
	}
	active = qfalse;
}

static qboolean CG_PropBrushVisible( int brush ) {
	int i;
	for ( i = 0; i < cg.snap->numEntities; ++i ) {
		const entityState_t *es = &cg.snap->entities[i];
		if ( es->solid == SOLID_BMODEL && es->modelindex == brush && !( es->eFlags & EF_NODRAW ) ) return qtrue;
	}
	return qfalse;
}

void CG_AddEscapeProps( void ) {
	int i, j;
	if ( !active ) return;
	for ( i = 0; i < ARRAY_LEN( scenery ); ++i ) {
		const escapeProp_t *p = &scenery[i];
		vec3_t angles = { 0, 0, 0 }, delta;
		refEntity_t ent;
		float forward, distanceSquared;
		VectorSubtract( p->pos, cg.refdef.vieworg, delta );
		forward = DotProduct( delta, cg.refdef.viewaxis[0] );
		distanceSquared = DotProduct( delta, delta );
		if ( distanceSquared > 1800 * 1800 || forward < -120 ) continue;
		if ( cg.refdef.fov_x <= 125 && fabs( DotProduct( delta, cg.refdef.viewaxis[1] ) ) > forward * 2 + 270 ) continue;
		if ( cg.refdef.fov_y <= 90 && fabs( DotProduct( delta, cg.refdef.viewaxis[2] ) ) > forward + 180 ) continue;
		if ( p->brush && !CG_PropBrushVisible( p->brush ) ) continue;
		memset( &ent, 0, sizeof( ent ) );
		ent.reType = RT_MODEL;
		ent.hModel = models[p->model];
		// Keep fine silhouettes at reading distance or through a zoom lens.
		// Automatic MD3 LOD bias can force the cheapest mesh even up close.
		if ( cg.refdef.fov_x >= 65 && distanceSquared > 480 * 480 * p->scale * p->scale ) {
			if ( p->model == SKULL ) ent.hModel = models[SKULL_FAR];
			if ( p->model == CHAINS ) ent.hModel = models[CHAINS_FAR];
		}
		angles[YAW] = p->yaw;
		AnglesToAxis( angles, ent.axis );
		VectorCopy( p->pos, ent.origin );
		VectorCopy( p->pos, ent.oldorigin );
		// Sample just off the mounting surface, clear of the solid brush.
		VectorCopy( p->pos, ent.lightingOrigin );
		if ( p->model == CHAINS || p->model == BOARD ) {
			VectorMA( p->pos, 9, ent.axis[0], ent.lightingOrigin );
		} else {
			ent.lightingOrigin[2] += 6;
		}
		ent.renderfx = RF_NOSHADOW | RF_LIGHTING_ORIGIN;
		if ( p->scale != 1 ) {
			for ( j = 0; j < 3; ++j ) VectorScale( ent.axis[j], p->scale, ent.axis[j] );
			ent.nonNormalizedAxes = qtrue;
		}
		trap_R_AddRefEntityToScene( &ent );
	}
}
