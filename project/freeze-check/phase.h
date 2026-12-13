/* Win64 diagnostic build only. Keep one small page of live state. Changing
 * a phase does not require a synchronous disk write or another thread. */
static char *livePhase;

static void Freeze_Open( void ) {
	const char *path = FS_BuildOSPath( Cvar_VariableString( "fs_homepath" ),
	                                    FS_GetCurrentGameDir(), "freeze-phase.txt" );
	HANDLE file = CreateFileA( path, GENERIC_READ | GENERIC_WRITE,
		FILE_SHARE_READ | FILE_SHARE_WRITE, NULL, CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL );
	HANDLE mapping;
	if ( file == INVALID_HANDLE_VALUE ) return;
	mapping = CreateFileMappingA( file, NULL, PAGE_READWRITE, 0, 64, NULL );
	CloseHandle( file );
	if ( !mapping ) return;
	livePhase = MapViewOfFile( mapping, FILE_MAP_WRITE, 0, 0, 64 );
	CloseHandle( mapping );
}

void Freeze_Phase( const char *phase ) {
	static const char *previous;
	static unsigned int since;
	unsigned int now = Sys_Milliseconds();
	char line[65];
	if ( previous && now - since >= 150 && logfile && FS_Initialized() ) {
		FS_Printf( logfile, "TRACE slow ms=%u stage=%s elapsed=%u\n", now, previous, now - since );
	}
	previous = phase;
	since = now;
	if ( livePhase ) {
		Com_sprintf( line, sizeof(line), "ms=%10u frame=%10u stage=%-26.26s\n", now, (unsigned)com_frameNumber, phase );
		memcpy( livePhase, line, strlen( line ) );
	}
}

static void Freeze_Close( void ) {
	Freeze_Phase( "quit" );
	if ( livePhase ) UnmapViewOfFile( livePhase );
	livePhase = NULL;
}
