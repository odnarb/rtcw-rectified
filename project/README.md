# RTCW project notes

[Play the installed build](../game-sp/Start-SinglePlayer.cmd) · [Master plan](visual-remaster-plan.md) · [Next checks](TODO.md)

The latest [Escape visual audit](escape1-art/quality/README.md) covers model fidelity, material resolution, HUD and menu readability. [Compare the builds](escape1-art/quality/compare.html) and review [measured uploads](escape1-art/quality/measurements.json). Brandon completed a playthrough of the preceding build. Check this release in motion before expanding to Castle Keep.

The December 28 [Escape prop release](escape1-props/README.md) upgrades the typewriter, radio desks, prison lever, restraints, skulls and chests. [Compare 14 in-game views](escape1-props/compare.html) in Classic and Rend2.

The December 28 [interface release](menu-refresh/field-journal.md) adds first-page mouse inversion, inset Options tabs, a native-resolution Sigil reticle, redesigned clipboards and new Escape journal art. [Escape](menu-refresh/escape-polish-captures/load1.jpg) and [Castle Keep](menu-refresh/escape-polish-captures/load2.jpg) use their campaign titles. The [environment pass](escape1-art/README.md) now covers 64 materials. Start the next session with the fullscreen route and [open freeze report](freeze-check/README.md).

[Local checkpoint](checkpoints/2026-12-28-escape-quality.zip) · [SHA-256](checkpoints/2026-12-28-escape-quality.sha256) · [Prior handoff](handoff-2026-12-12.md). The checkpoint preserves project inputs and deployed changes. It excludes the retail packs, personal profile, saves and toolchain. Restore releases in reverse order, beginning with [Escape quality](escape1-art/Restore-BeforeEscapeQuality.ps1), then [Escape props](escape1-props/Restore-BeforeEscapeProps.ps1), then [Escape polish](menu-refresh/Restore-BeforeEscapePolish.ps1).

## Field journal and cinematics update (2026-12-12)

The [field journal release](menu-refresh/field-journal.md) updates the installed Sigil menus, book navigation, motion and cutscene presentation. See the release notes for screenshots, testing and the matching source and runtime rollback.

## Sigil menus, HUD and readers (2026-12-02)

Reviewed 2026-12-02. The installed 149-file menu pack includes Sigil Split menus, mission briefings with dossier prints, curated graphics pages, the Sigil HUD, and notebook/document/book readers. A separate four-entry pak0 repair pack supplies the damaged map/navigation data. Direct EXE and CMD launch share game-sp/profile; menu-only sensitivity is 0.35.

Read [the current review](menu-refresh/review-2026-12-02.md) for findings, build/deploy limitations, verification and the source map. **Build-MenuRefresh.ps1 does not deploy cgame; latest HUD update rollback restores runtime files only, not matching source.** Use the scoped tested deployment workflow described in the feature docs until these issues are addressed.

The sections below record feature milestones; dated profile settings and package counts describe those releases, not necessarily the current one.

## Sigil mission briefing (2026-12-01)

The loading and ready screens now use the Sigil design from the bench, replacing the parchment dossier:
- Mission line, a large part title, objectives and orders down the left rail, read from the retail text files.
- On widescreen, the retail dossier appears as a card on the right.
- A thin brass load bar while loading; "ENTER  BEGIN MISSION" when ready.
- Enter and Space now begin the mission as well as a click; this needed the EXE change in `cl_keys.c`.

Deployed pack, UI DLL and EXE. Read [menu-refresh/sigil-briefing.md](menu-refresh/sigil-briefing.md); rollback with `menu-refresh/Restore-BeforeSigilBriefing.ps1`.

## Sigil HUD in game (2026-12-01)

The in-game HUD is now direction A from the HUD lab ("instrument rail"):
- Icon vitals, a stamina track, and per-weapon ammo readouts (pips, dual-Colt L | R, a fuse ring for grenades and dynamite, heat, fuel and cells).
- Hint icons with verbs under the crosshair, a brass exit bar that fills as you approach, and a Mission Stats card.
- A sway meter for scopes and a weapon-select strip.

What was deployed and how to undo it:
- New cgame DLL and menu pack deployed; tested in the isolated runtime at 1920×1080, at 1280×1024 (the real profile setting) and on rend2.
- `cg_hudStyle 0` in the console switches back to the retail HUD live.
- Read [menu-refresh/sigil-hud.md](menu-refresh/sigil-hud.md); rollback with `menu-refresh/Restore-BeforeSigilHud.ps1`.

## Graphics settings rework (2026-12-01)

Options > Graphics now has Display / Quality / Advanced pages, a curated resolution list (Desktop native first, 16:9/16:10/4:3 groups, new 2560x1440 and 3840x2160 modes), an Apply Changes row and a "changes pending" notice on every page, and a clearer restart popup. UI DLL, both renderers and menu pack deployed; tested in an isolated runtime (1600x900 and 2560x1440 applied). Read [menu-refresh/video-settings.md](menu-refresh/video-settings.md); rollback with `menu-refresh/Restore-BeforeVideoSettings.ps1`.

## Model review dashboard (2026-12-01)

Read-only inventory of all 711 retail SP models (664 MDC, 15 MD3, 32 MDS) with texture/shader/skin resolution, and a local three.js viewer (textured, grayscale, wireframe and overlay modes, animation scrubber, MDS skinning, head attachment). Start the `rtcw-model-review` launch entry (port 8791). See [model-review/README.md](model-review/README.md) and `model-review/inventory-summary.md`. No game files changed.

## Central menu asset library

The selected direction is **The Listening Post — Dark** (2026-12-01). Menu source artwork and fonts now live in `project/menu-assets/`; start with its README and asset manifest. The original selected PNG is under `current/listening-post/reference/`, and the returned concept ZIP is under `incoming/`. Both were moved out of the RTCW base after hash verification. Current clean background, approved brand layers and fonts are under `current/listening-post/assets/`. Earlier concepts and the prior courtyard are retained for comparison. Runtime packs and dashboard assets are build copies; retail assets, saves and profiles remain in their original locations.


Updated 2026-11-30.

## Current main-menu atmosphere and typography correction

The first artwork implementation retained the stock font and was too bright behind navigation. It has been corrected with a dark misty courtyard, private Cormorant Garamond font, tracked live text and a lower-background tonal scrim. Rebuilt UI and 11-file pack are deployed; 1440p and 4:3 engine captures verified. See [menu-refresh/README.md](menu-refresh/README.md) for current source, previews and rollback.

## Initial main-menu artwork refresh

Implemented the approved artwork direction on 2026-11-30: `game-sp/main/sp_z_menu_refresh.pk3` plus a rebuilt UI DLL now provide the live vertical menu, separate metal logos, proportional full-screen courtyard and refreshed cursor/effects. Build and 1440p/4:3 visual checks passed. The user confirmed that the controls work normally on 2026-11-30. Read [menu-refresh/README.md](menu-refresh/README.md) for source, checks and rollback. The previous menu/input baseline is backed up.

## Display and menu input update

The initial stock build was followed by a localized UI input fix: `ui_main.c` now normalizes menu mouse movement to the display scale and adds archived `ui_mouseSensitivity` (default 1). The UI module was rebuilt and deployed; gameplay mouse settings and artwork are unchanged. At native 2560 x 1440 this removes the previous 3x menu movement amplification. See [display-and-menu-input.md](display-and-menu-input.md) for verification, backups, and the saved source patch. Native fullscreen is configured in the profile rather than forced by the launcher.

## Current result

The Windows x64 ioRTCW single-player build is deployed in `game-sp/`. The initial stock build was user-confirmed working. The current configuration uses native fullscreen at 2560 x 1440 with the classic renderer and the rebuilt UI module that corrects menu mouse scaling. On 2026-11-30 the user reported "successful test" after the corrected menu UI module was installed and the game reopened. The menu mouse fix is user-confirmed at the current native fullscreen configuration. Save/load, Rend2, and a dedicated display-setting restart-persistence test remain separately unverified.

The new runtime is separate from `game/`, the existing customized multiplayer/legacy installation. Retail assets and the separate original `game-src/` source were preserved. The localized menu input change is in `iortcw-master/SP/code/ui/ui_main.c`.

## Play

Double-click `game-sp/Start-SinglePlayer.cmd`.

This uses `game-sp/profile/` for settings, screenshots, and saves. The current saved settings use native desktop fullscreen (verified at 2560 x 1440), proportional widescreen handling, and the classic OpenGL renderer. The original intro remains enabled. The launcher respects saved display/renderer choices and sets `com_recommendedSet 1` to prevent the legacy hardware preset from resetting video settings. The log is `game-sp/profile/main/rtcwconsole.log`.

The game was reopened with this normal profile for the user. The assistant's earlier test profile is separate at `project/test-profile/`.

## Rebuild

From PowerShell at the RTCW root:

```powershell
& .\project\Build-SinglePlayer.ps1
```

The script uses the portable compiler in `project/tools/w64devkit/` and builds `iortcw-master/SP/`. It restores process environment settings after the build and checks the expected output files. It builds both renderers and native game modules. It does not deploy over a running game.

Output: `iortcw-master/SP/build/release-mingw32-x86_64/`.

Runtime files deployed from that output:

- `ioWolfSP.x64.exe`
- `renderer_sp_opengl1_x64.dll` and `renderer_sp_rend2_x64.dll`
- `SDL264.dll` and `OpenAL64.dll`
- `main/cgame_sp_x64.dll`, `main/qagame_sp_x64.dll`, `main/ui_sp_x64.dll`

After rebuilding, close the new game before copying those eight files to the corresponding locations in `game-sp/`. Do not mix them with the original engine DLL names.

## Toolchain and build details

Portable w64devkit 1.22.0: GCC 13.2.0, MinGW-w64 11.0.1, GNU Make 4.4.1. Downloaded from the [official release](https://github.com/skeeto/w64devkit/releases/tag/v1.22.0). Archive SHA256: `19CB33DA2210770E729DA879F90CD6EFE03611DE7742295ED528C98CC42C8F16`.

No machine-wide PATH change or system package installation was required. The compiler is stored with the project for future builds. The source uses its bundled SDL, OpenAL, and other libraries.

The script selects `PLATFORM=mingw32`, `ARCH=x86_64`, matching native host architecture, GCC/G++/windres, and the bundled POSIX shell. It sets both SHELL and MAKESHELL for recursive Make processes. The initial inherited PowerShell shell caused UTF-16 text in generated dependency files; only the generated release build directory was removed, then rebuilt cleanly with the corrected shell. No source workaround was needed.

Logs:

- `project/build-logs/single-player-build.log`: successful clean build.
- `project/build-logs/incremental-build-check.log`: successful subsequent build, outputs up to date.

The old source emits compiler warnings and optional pkg-config discovery messages. Those did not prevent linking; bundled Windows libraries were used.

## Validation completed

- Clean x64 release build succeeded without source edits.
- Repeat build succeeded with all expected outputs up to date.
- All 552 generated dependency files were checked; none contains unexpected NUL bytes after the corrected build.
- The eight deployed runtime files match their build outputs by SHA256.
- Executable, renderers, and supporting DLLs report the x86-64 PE format.
- Main menu visually verified in the new executable at 1280 x 720, with the original animated menu background.
- Original missing `ui/menus.txt` failure is resolved.
- The five copied retail packs match their originals by SHA256; see `project/single-player-assets.json`.
- The newly supplied SP packs previously passed full ZIP CRC checks.

The user confirmed their test of the reopened build worked fine. Save/load and Rend2 rendering were not separately verified. Rend2 is compiled and packaged for later work but the launcher uses the classic renderer for this first baseline.

## Assets and layout

`game-sp/main` contains `pak0.pk3`, `sp_pak1.pk3`, `sp_pak2.pk3`, `sp_pak3.pk3`, and `sp_pak4.pk3`, plus matching native modules. Optional source-provided Rend2 `.mtr` files are in `game-sp/main/scripts`. Customized multiplayer configs/maps were not copied into the new runtime.

- `game/`: original customized runtime, preserved.
- `game-src/`: original RTCW single-player GPL source, separate from ioRTCW.
- `iortcw-master/`: the new development baseline; local version string is `1.51d-SP`.
- `game-sp/`: newly compiled playable runtime.
- `project/`: build script, compiler, logs, verification records, and notes.

The earlier `Check-SinglePlayer.ps1` helper checks original-engine binary names; it is not an ioRTCW deployment checker. The original error log predates the repaired assets and new build. Use the new profile log for future diagnosis.

## Next development milestone

Preserve this user-confirmed working baseline. The next proposed work is a custom intro, redesigned menu, and one replacement weapon or character, when requested. ioRTCW includes Rend2 and additional model formats, but those content changes have not been made.



## Open tasks

See [TODO.md](TODO.md) for requested follow-up work, including real screenshots for save points.
