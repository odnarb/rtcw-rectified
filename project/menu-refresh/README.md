# Sigil single-player interface

The [December 28 release](field-journal.md) installs 153 files, matching UI and cgame DLLs and the Escape reader artwork. See the [subsequent visual audit](../escape1-art/quality/README.md) for changes to the renderer, HUD, briefing and Options. The current cgame DLL also contains the [Escape prop changes](../escape1-props/README.md). Use `project/menu-refresh/source` as the complete package input. The [deployment record](deployment.json) holds current hashes and earlier releases.

## Previous briefing work

- The loading and ready screens are rebuilt in the Sigil style: `ui/briefing.menu` and `ui/pregame.menu`, drawn by UI ownerdraws 990–993.
- The pack now has 112 files.
- The UI DLL and EXE were redeployed; the EXE change lets Enter and Space begin the mission.
- See [sigil-briefing.md](sigil-briefing.md); rollback with `Restore-BeforeSigilBriefing.ps1`.

# Current release: Sigil in-game HUD

- The in-game HUD is drawn by cgame (`code/cgame/cg_sigilhud.c`) from the HUD lab's direction A. Its artwork is in this pack: `gfx/hud/sigil`, `scripts/zz_sigil_hud.shader`.
- The pack now has 108 files.
- `cg_hudStyle 0` switches back to the retail HUD live.
- See [sigil-hud.md](sigil-hud.md) for what it draws, tests and captures; rollback with `Restore-BeforeSigilHud.ps1`.
- Earlier release notes below are historical.

# Current release: Listening Post playable submenus

The 43-file package and rebuilt UI extend the approved main-menu design to playable submenus, paired credits, lists and opaque dialogs, with real gameplay Pause. Main/input fixes are preserved. See [listening-post-submenus.md](listening-post-submenus.md) and deployment.json for verification, rebuild and exact rollback. Earlier release notes below are historical.

# Current release: responsive widescreen main menu

The Listening Post main menu now anchors its left column to the physical viewport in fixedAspect 2, with matching hit rectangles and cursor reach. Direct-EXE mode 0 remains unchanged. See [widescreen-alignment.md](widescreen-alignment.md) and deployment.json for checks and rollback. Earlier release notes below are historical.

# Current release: Listening Post main menu

The dark Listening Post is installed with live Source Sans 3 Bold labels, flat brass selection and separate approved branding. All modal repairs and the verified mouse path remain. See [listening-post.md](listening-post.md) and deployment.json for current verification, rebuild and rollback. Earlier sections below are historical.

# Current release: stronger main-menu type

The main-menu labels are 18.5% larger and use Cormorant Garamond SemiBold 600. All 31 package files and earlier modal repairs are retained. See [menu-readability.md](menu-readability.md) for verification and current rollback; deployment.json has the current hashes.

# Current release: shared modal backdrop repair

The current package now has 31 files. All 18 dialog definitions and six in-game panels receive near-opaque backdrops, and the native UI fixes the skipped textured-panel drawing path. See [modal-backdrop-repair.md](modal-backdrop-repair.md) and deployment.json for current hashes, verification and rollback. Build-MenuRefresh.ps1 includes these overrides. The broader submenu layouts are review prototypes, not installed game UI.

The following notes describe the earlier atmosphere/font milestone; its hashes and 11-file count are historical.

# RTCW menu atmosphere and typography correction

Updated November 30, 2026. The earlier refresh was too bright behind navigation, lacked the study's visible lower mist, and retained the stock menu face. These issues are now corrected in the installed menu.

- New dark courtyard plate with visible low-lying mist. A separate, gentle lower-background scrim reduces fog brightness by up to 25%; logos and text are drawn above it.
- Cormorant Garamond at regular weight 400 replaces the six main-menu labels. Capitals are thin, ivory/gold and widely tracked. Text remains live and clickable. The main menu has its own font slot, so later retail menu loads cannot overwrite it.
- Rows sit slightly higher, with approximately 80-pixel spacing at 1440p. The previously corrected gold arrow remains aligned with selection.
- Background cover now uses the new plate's actual 1672 x 941 aspect ratio. The fake cyan bands and unused flame are omitted from the pack.

## Current previews

- [1440p game capture](atmosphere-final-wide.png)
- [4:3 game capture](atmosphere-final-4x3.png)
- [Generated background plate](background-atmosphere.png)

This is a closer interpretation of the study, not an exact reproduction. Architecture differs, and navigation retains the existing centered UI coordinate system to preserve reliable mouse hit testing. Mist is baked into the background, not animated. The separate title/emblem artwork and original submenus remain as previously approved.

## Validation

The UI module builds successfully. Actual engine captures at 2560 x 1440 and 1024 x 768 confirm the new font, readable labels, visible mist, proper background coverage and aligned selection marker. Independent critique confirmed the typography and darker navigation backing, then recommended the applied lower-fog tonal trim.

The six action command sequences and mouse-event code match the preceding working version. The user's saved configuration remained byte-identical through deployment and isolated testing. Prior manual control verification remains valid for that baseline; this update has visual/source verification, not a new manual click-through. The only logged shader warnings are the two pre-existing retail warnings. No refresh font-load failure or menu parse error appears. Package CRC passes and installed DLL matches the build output.

## Implementation and rollback

Installed package: `game-sp/main/sp_z_menu_refresh.pk3` (11 files, including the font and license). Updated native module: `game-sp/main/ui_sp_x64.dll`. Engine executable, game modules, retail packs, saves and gameplay settings were not replaced.

Source changes: `SP/code/ui/ui_main.c` (private font plus consistent tracking), `SP/code/ui/ui_shared.c` (wide background cover), and `SP/main/ui/menudef.h` (font ID 5). The earlier menu-mouse fix is preserved. Main-menu text scale is 0.27; renderer font size 72 has a private cache slot. Submenu font slots are unchanged.

Project release, source, patch, build helper and rollback live in `project/menu-refresh/`. Close RTCW and run `Restore-PreviousMenu.ps1` there to restore the immediately preceding menu pack and UI module. This leaves settings, saves and the new source files intact for later work.

Backup: `project\menu-artwork-backups\before-atmosphere-font-20261130-185602`

UI SHA-256: `5c1e134c42f787b16c17a9c5430d9a4eb519f7f640fc4c132cdecf29318f4bb3`

Pack SHA-256: `2689057fc7dc70aee127ef8a534870c47c1ad5f95f0d9cca80295ea887a21a51`

Classic rendering resamples non-power-of-two source artwork internally. This is not a native 4K master. Rend2 and ultrawide interaction were not separately tested.

## Asset provenance

Background created with the built-in image generation tool and copied into the workspace and project. [Generation prompt](artwork-prompt.txt). The requested edit of the full study was rejected by the image tool; the installed plate is a fresh clean courtyard generation. Existing title, emblem, cursor and selector layers were retained.

The bundled font comes from [Google Fonts' Cormorant Garamond source](https://github.com/google/fonts/tree/main/ofl/cormorantgaramond), under the [SIL Open Font License](https://raw.githubusercontent.com/google/fonts/main/ofl/cormorantgaramond/OFL.txt). The variable font was instantiated at static weight 400 for compatibility; its license is included in the package. The lower-background gradient is a code-defined UI asset.
