# RTCW fullscreen and menu mouse update

> Historical November 30 milestone. Current menu-only sensitivity is 0.35; direct EXE and CMD share game-sp/profile. See menu-refresh/sigil.md and menu-refresh/review-2026-12-02.md for subsequent fixes and current verification.

Updated 2026-11-30.

- Native desktop fullscreen is enabled: r_mode -2, r_fullscreen 1. The runtime log confirmed 2560 x 1440 fullscreen.
- cg_fixedAspect 2 keeps proportional UI/HUD handling. The launcher no longer forces windowed resolution or renderer selection; saved choices persist in game-sp/profile/main/wolfconfig.cfg. It still sets com_recommendedSet 1 to prevent legacy hardware recommendations from resetting video settings.
- Corrected SP/code/ui/ui_main.c to convert relative mouse input into the UI drawing coordinate scale. At 2560 x 1440 with aspect correction this reduces menu cursor movement to one third of its previous distance. Fractional input is retained, so slow movements are not discarded.
- Added archived ui_mouseSensitivity, default 1. Values such as 0.75 lower menu speed further. This applies to UI-module menus and dialogs; gameplay sensitivity and mouse acceleration are unchanged.
- Rebuilt and deployed only game-sp/main/ui_sp_x64.dll. Engine, renderers, game/cgame modules, and retail artwork were not changed by the mouse fix.
- Release build succeeded. Actual input-handler checks passed with -O3 -ffast-math: native, legacy, stretched and 4K scales; small positive/negative movements; cancellation; screen-edge reversal; live menu sensitivity; invalid-value fallback; bounds; hit-test coordinate consistency.
- Deployed UI SHA256: E34510C604F277424CC33E6F50A229B2DE68324B341830BB67A21125F1310E38
- Source patch: project/menu-mouse-scaling.patch
- Repeatable check: python project/Check-MenuMouse.py (uses the existing portable compiler).
- Mouse-fix backup: project\menu-input-backups\before-mouse-scaling-20261130-180330
- Display backup: project/display-backups/before-native-fullscreen-20261130-175949

On 2026-11-30 the user reported "successful test" after the corrected menu UI module was installed and the game reopened. The menu mouse fix is user-confirmed at the current native fullscreen configuration. The base game was previously user-confirmed working. Save/load, Rend2, and a dedicated display-setting restart-persistence test remain separately unverified.