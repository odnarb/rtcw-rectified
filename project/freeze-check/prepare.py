"""Apply the freeze probes to a private SP build tree only."""
from pathlib import Path
import shutil

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parents[1] / "iortcw-master/SP"
BUILD = HERE.parent / "test-runtime/freeze-build"


def patch(path, changes):
    file = BUILD / "code" / path
    text = file.read_text(encoding="latin1")
    for before, after in changes:
        if text.count(before) != 1:
            raise ValueError(f"Review {path} before installing probe at {before!r}")
        text = text.replace(before, after)
    file.write_text(text, encoding="latin1")


def mark(before, stage):
    return (before, f'Freeze_Phase( "{stage}" );\n\t{before}')


if __name__ == "__main__":
    shutil.copytree(SOURCE / "code", BUILD / "code", dirs_exist_ok=True)
    shutil.copytree(SOURCE / "misc", BUILD / "misc", dirs_exist_ok=True)
    shutil.copytree(SOURCE / "main", BUILD / "main", dirs_exist_ok=True)
    shutil.copy2(SOURCE / "Makefile", BUILD)
    shutil.copy2(HERE / "frame.h", BUILD / "code/client/freeze_frame.h")
    shutil.copy2(HERE / "phase.h", BUILD / "code/qcommon/freeze_phase.h")
    patch("qcommon/qcommon.h", [
        ("void CL_Frame( int msec );", """void CL_Frame( int msec );
void CL_FreezeSample( fileHandle_t log, qboolean quitting );
void Freeze_Phase( const char *phase );"""),
    ])
    patch("qcommon/common.c", [
        ("int com_frameNumber;", 'int com_frameNumber;\n#include "freeze_phase.h"'),
        ("com_fullyInitialized = qtrue;", "com_fullyInitialized = qtrue;\n\tFreeze_Open();"),
        ('SV_Shutdown(p[0] ? p : "Server quit");',
         'if ( com_fullyInitialized ) CL_FreezeSample( logfile, qtrue );\n'
         '\t\tFreeze_Close();\n\t\tSV_Shutdown(p[0] ? p : "Server quit");'),
        mark("Com_WriteConfiguration();\n\n\t//\n\t// main event loop", "config / frame limiter"),
        mark("IN_Frame();", "SDL input"),
        mark("com_frameTime = Com_EventLoop();", "events / commands"),
        ("SV_Frame( msec );",
         'Freeze_Phase( "server simulation" );\n\tSV_Frame( msec );\n\tFreeze_Phase( "client events" );'),
        ("CL_Frame( msec );",
         'Freeze_Phase( "client simulation" );\n\tCL_Frame( msec );\n'
         '\tFreeze_Phase( "frame complete" );\n\tCL_FreezeSample( logfile, qfalse );'),
    ])
    patch("client/cl_main.c", [
        ("void CL_Frame( int msec ) {", '#include "freeze_frame.h"\n\nvoid CL_Frame( int msec ) {'),
        mark("// update the screen\n\tSCR_UpdateScreen();", "screen / draw"),
        mark("// update audio\n\tS_Update();", "audio"),
        mark("// advance local effects for next frame", "cinematic / console"),
    ])
    patch("client/cl_scrn.c", [
        ('if ( com_speeds->integer ) {\n\t\t\tre.EndFrame',
         'Freeze_Phase( "renderer end / swap" );\n\t\tif ( com_speeds->integer ) {\n\t\t\tre.EndFrame'),
        ('re.EndFrame( NULL, NULL );\n\t\t}',
         're.EndFrame( NULL, NULL );\n\t\t}\n\t\tFreeze_Phase( "screen return" );'),
    ])
