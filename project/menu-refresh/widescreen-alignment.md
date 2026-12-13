# RTCW widescreen main-menu alignment fix

Installed 2026-12-01. Use the existing `RTCW/game-sp/Start-SinglePlayer.cmd` launcher. The main-menu title, text, selection band and arrow now stay near the left edge on widescreen displays instead of inheriting the old centered 4:3 canvas offset.

The selection band starts at 6.25% of the physical screen width: x=120 at 1920×1080 and x=160 at 2560×1440. Text starts at approximately x=181 and x=241 respectively. The title's visible edge accounts for its transparent PNG padding. The emblem retains its existing lower-center canvas placement; dialogs and submenus retain their original centered coordinates. No artwork is stretched or regenerated.

## Why the two launches differed

The direct EXE and CMD launcher use separate saved profiles. The direct launch was 800×600 windowed with `cg_fixedAspect 0`; the CMD profile uses desktop fullscreen and `cg_fixedAspect 2`. Proportional rendering added 320 pixels of horizontal canvas bias at 1440p, shifting the old menu inward. The fix changes the main layout in mode 2 while preserving the existing direct-EXE mode-0 client rectangles. Neither profile's video settings were rewritten.

## Input and validation

The main menu's drawing and hit rectangles are computed together from unchanged client rectangles. Its parent interaction rectangle covers the physical viewport, so a left-side click is not rejected before reaching a button. Cursor bounds now cover the viewport in mode 2; relative movement, sensitivity and fractional remainders retain their prior calculation. This same coordinate space continues through centered dialogs, avoiding a cursor jump when opening them.

- Native build passed; package CRC and all 33 source/package entries match. Only `ui/main.menu` changed inside the package. Fonts, image pixels, all 20 modal overrides and all six action scripts are unchanged.
- 2,989 assertions passed using the actual engine coordinate, mouse-delta/clamp and hit-test functions in a focused compiled harness. It checks left-side reach and parent/button containment, 100 repeated updates without drift, popup coordinates, fractional movement, modes 0/1/2, and 4:3, 16:9 and ultrawide geometry. The external mouse dispatcher is a recording stub, so these are function-level input checks rather than an end-to-end click test.
- Actual installed-engine captures passed at 2560×1440, 1920×1080, 1024×768 and the original 800×600 mode 0. The centered, opaque Quit dialog was also captured at 1440p. All exited 0 and loaded the installed UI module. No new warning appears compared with the prior menu captures.
- Independent code/math review passed. CUA showed the correct isolated 1280×720 layout and some keyboard focus changes, but automated SDL clicks were unreliable. A successful manual mouse click-through is not claimed.

The normal launcher profile's configuration stayed byte-identical during this fix. The game was closed at this handoff, ready for the normal launcher to reopen. Ultrawide was checked mathematically, not with an engine screenshot. Gameplay, save/load and Rend2 were outside this alignment check.

## Files and recovery

Installed: `RTCW/game-sp/main/sp_z_menu_refresh.pk3` and `ui_sp_x64.dll`.

Source: `RTCW/project/menu-refresh/source/ui/main.menu`, plus `iortcw-master/SP/code/ui/ui_shared.c` and `ui_main.c`. The existing `project/menu-refresh/Build-MenuRefresh.ps1` remains the rebuild route and continues to synchronize the canonical asset library.

Close RTCW and run `RTCW/project/menu-refresh/Restore-PreviousMenu.ps1` to restore the preceding Listening Post pack, UI module, package source and engine source. Exact backup: `RTCW/project/menu-artwork-backups/before-widescreen-anchor-20261201-094127/`. The rollback script was syntax-checked; it was not executed over this completed release. Settings, saves and the central asset library are preserved.

This directory contains the deployed PK3/UI, patch, captures, deployment hashes, geometry results and log review. PNG Source metadata identifies the images as actual engine captures.
