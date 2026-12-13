/* Diagnostic client only. Runs on the engine thread, once per completed
 * frame, and just before shutdown destroys the client. No console overlay. */
void CL_FreezeSample( fileHandle_t log, qboolean quitting ) {
	static unsigned int previousTime, lastSample;
	static int lastState = -1, lastPause, lastFocus, lastKeys, lastUse, lastHint;
	unsigned int now = Sys_Milliseconds();
	unsigned int gap = previousTime ? now - previousTime : 0;
	int focus = !com_unfocused->integer && !com_minimized->integer;
	int keys = Key_GetCatcher();
	int use = !!(cl.cmds[cl.cmdNumber & CMD_MASK].buttons & BUTTON_ACTIVATE);
	int hint = cl.snap.ps.serverCursorHint;
	int state = clc.state;
	playerState_t *ps = &cl.snap.ps;

	previousTime = now;
	if ( !log || !FS_Initialized() ) return;
	if ( !quitting && now - lastSample < 250 && gap < 150 &&
	     state == lastState && lastPause == cl_paused->integer &&
	     focus == lastFocus && keys == lastKeys && use == lastUse && hint == lastHint ) return;
	lastSample = now;
	lastState = state;
	lastPause = cl_paused->integer;
	lastFocus = focus;
	lastKeys = keys;
	lastUse = use;
	lastHint = hint;
	FS_Printf( log,
		"TRACE %s ms=%u gap=%u frame=%d map=%s state=%d game=%d snap=%d cmd=%d "
		"pause=%d focus=%d minimized=%d catcher=%d camera=%d use=%d hint=%d "
		"xyz=%.0f,%.0f,%.0f yaw=%.0f\n",
		quitting ? "quit" : "frame", now, gap, cls.framecount, cl.mapname,
		state, cl.serverTime, cl.snap.serverTime, cl.cmdNumber, cl_paused->integer,
		focus, com_minimized->integer, keys, cl.cameraMode, use, hint,
		ps->origin[0], ps->origin[1], ps->origin[2], ps->viewangles[YAW] );
}
