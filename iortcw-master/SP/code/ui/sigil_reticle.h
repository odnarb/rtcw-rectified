// Shared by the Sigil HUD and Options preview. All units are framebuffer pixels.
// Move the bars with weapon spread, leaving the aiming point and stroke weight fixed.
static void Sigil_Reticle( float cx, float cy, float size, float spread, float alpha,
                           const vec4_t tint, qhandle_t white ) {
	vec4_t edge = { .025f, .018f, .01f, 1 }, ivory = { 1, .97f, .86f, 1 };
	vec4_t point = { 1, .78f, .35f, 1 };
	int i, pass, stroke, gap, len, rim;
	int bars[5][4];

	if ( size <= 0 || alpha <= 0 ) {
		trap_R_SetColor( NULL );
		return;
	}
	if ( alpha > 1 ) alpha = 1;
	edge[3] = .88f * alpha;
	ivory[3] = point[3] = alpha;
	if ( tint ) {
		VectorCopy( tint, ivory );
		if ( tint[1] < .85f || tint[2] < .8f ) VectorCopy( tint, point );
	}

	stroke = 1 + (int)( size / 39 );
	rim = 1 + (int)( size / 90 );
	gap = (int)( size * ( .112f + .42f * spread ) + .5f );
	if ( gap < stroke + 2 ) gap = stroke + 2;
	len = (int)( size * .19f + .5f );
	if ( len < 2 ) len = 2;
	cx = floor( cx - stroke * .5f + .5f );
	cy = floor( cy - stroke * .5f + .5f );
	for ( i = 0; i < 5; ++i ) {
		bars[i][0] = cx;
		bars[i][1] = cy;
		bars[i][2] = i < 2 ? len : stroke;
		bars[i][3] = i == 2 || i == 3 ? len : stroke;
	}
	bars[0][0] -= gap + len;
	bars[1][0] += gap + stroke;
	bars[2][1] -= gap + len;
	bars[3][1] += gap + stroke;
	for ( pass = 0; pass < 2; ++pass ) {
		int pad = pass ? 0 : rim;
		trap_R_SetColor( pass ? ivory : edge );
		for ( i = 0; i < 5; ++i ) {
			if ( pass && i == 4 ) trap_R_SetColor( point );
			trap_R_DrawStretchPic( bars[i][0] - pad, bars[i][1] - pad,
			                       bars[i][2] + pad * 2, bars[i][3] + pad * 2, 0, 0, 0, 0, white );
		}
	}
	trap_R_SetColor( NULL );
}
