# Listening Post native menu

Installed and verified 2026-12-01. Start the game with `RTCW/game-sp/Start-SinglePlayer.cmd`. The game was left closed after checks, and the existing user's configuration remains byte-identical.

The live main menu uses the chosen dark Listening Post environment, separate approved title and W emblem, Source Sans 3 Bold 700 at scale 0.48, and six substantial ivory actions. The selected action has steady bright type, one flat brass arrow and a full-row brass band. The older courtyard-only shading and additive logo glow are no longer applied.

The six action scripts and resolution-correct mouse source are unchanged. The 33-file package retains all 31 baseline entries, including the 20 unchanged modal overrides, and adds the static sans font and its license. Only the background, brand files, main.menu and refresh material definitions change among existing entries. The native UI registers the private sans face, uses its natural letter spacing and removes pulsing for this main-menu font only. Retail submenu fonts and focus behavior remain.

## Checks

- Native UI build succeeded. The legacy compiler warning in savegame text handling was already present; it is outside this change.
- 94 focused compiled checks exercise actual engine coordinate conversion, hit testing and text-color functions. Six action strings match the preceding menu, bands match full button rectangles, and rows do not overlap.
- Actual installed-engine captures: main at 2560×1440 and 1024×768; Options-selected main; Quit dialog at 1440p; original Options/Controls route at 4:3. All exited 0 and loaded the installed UI module.
- Package CRC, 33 source/package entry matches, deployment hashes and canonical asset hashes passed. No refresh-font, menu-parse or fatal error appears in the captured logs. The log report lists existing retail shader/JPG-fallback/audio/history warnings explicitly.

This was visual/source verification and isolated scripted routing, not a fresh manual mouse click-through or gameplay/save/load test. The current centered 640×480 UI canvas preserves mouse behavior, so the widescreen overlay sits farther right than the concept. The 1672×941 background covers the screen and crops at 4:3. Rend2 and ultrawide were not tested. Only the main menu has this new design; submenus retain their earlier behavior and backdrop repair.

## Rebuild and rollback

`RTCW/project/menu-refresh/Build-MenuRefresh.ps1` now synchronizes the canonical assets from `RTCW/project/menu-assets/current/listening-post/assets/`, rebuilds the UI, packages all 33 entries, and deploys while the game is closed. It records a backup before each rebuild and writes `last-rebuild.json` with current hashes. FontTools is not needed for this rebuild because the static Bold font is stored with the canonical assets.

To restore the exact preceding menu, close RTCW and run `RTCW/project/menu-refresh/Restore-PreviousMenu.ps1`. It restores the prior pack, UI module, package source, modified engine source, deployment record and previous build/rollback helpers. Settings, saves and the central asset library are untouched. The rollback script was syntax-checked and its inputs verified; it was not executed over the completed release.

Exact prior-version backup: `RTCW/project/menu-artwork-backups/before-listening-post-20261201-091845/`.

See `deployment.json`, `validation.json` and `engine-log-review.json` for the evidence and installed hashes. The five PNGs in this directory are actual engine captures, not browser mockups. Their Source metadata records provenance. The packaged font's license is included in the PK3 and central asset library.
