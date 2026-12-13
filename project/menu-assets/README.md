# RTCW menu asset library

> Current as of 2026-12-02: the installed release is the 149-file Sigil package (menus, briefings, HUD and readers). See [current review](../menu-refresh/review-2026-12-02.md). Earlier release counts/directions below are historical. The complete package inputs are `project/menu-refresh/source`; the original Sigil asset library does not contain every later HUD/reader/dossier asset.


Updated December 1, 2026. This is the central authoring location for menu artwork and fonts. The selected active direction is **The Listening Post — Dark**.

## Layout

- `current/listening-post/assets/`: clean generated background, approved transparent title and emblem, live menu fonts and licenses, credits data and existing mission preview.
- `current/listening-post/reference/`: the user's selected full menu image, retained unchanged.
- `current/listening-post/generation-prompt.md`: exact prompt, input roles, output resolution and review limitations.
- `concepts/03-09/`: all returned menus, six clean backgrounds, original import manifest and review. No returned image was edited.
- `concepts/earlier-local/`: first-study images and the earlier 09 render.
- `previous/courtyard/`: former background and fonts for comparison. Installed rollback packages remain in their existing backup locations.
- `incoming/`: original returned ZIP, moved out of the RTCW base folder.
- `asset-manifest.json`: relative paths, byte counts, image dimensions and SHA-256 for this library.

## Source and build copies

Edit or replace authoring assets here, then rebuild the native menu package using `../menu-refresh/Build-MenuRefresh.ps1` and regenerate the dashboard's deployment copies. The native package sources and build script remain under `project/menu-refresh`; code is not stored in this artwork library. Read that project's current README for deployment and rollback commands.

The Codex `outputs/RTCW-listening-post` package and the dashboard's `listening-post/assets` folder are deliverable/build copies, not separate design masters. Existing historical dashboard files and older game source assets remain where earlier reviews and rollback scripts expect them. Retail PK3s, saves, profiles and legacy runtime assets are not reorganized.

To refresh the dashboard's artwork after editing the source assets, run `Sync-DashboardAssets.ps1 -DashboardRoot <path-to-RTCW-submenu-review>`. It copies files and verifies their hashes. Gallery records for versioned concept images remain historical; add a new version rather than silently replacing the artwork behind an earlier review note.

The chosen dark concept and original concept ZIP were moved here from the RTCW base only after verifying their destination hashes. Their original filenames are preserved. The ISO stays in place.

## Production details

The background is 1672 × 941, generated from the selected dark 1920 × 1080 composition. It is not native 1440p/4K and is not pixel-identical to the selected still. Title/emblem layers are the earlier approved originals. Browser labels use the bundled Source Sans 3 variable font at bold weight; the engine uses a static bold instance from the same font. Both use live action text, a flat brass triangle, and a full-row focus highlight. Font licenses are included.

New saves should eventually provide real save-point screenshots. The existing mission preview is illustrative and should not be mistaken for a capture of a selected save.

## Submenu typography

The Listening Post submenu rollout adds `SourceSans3-Medium.ttf`, a static weight-500 instance derived from the existing variable master. It supplies readable utility text and paired credits, alongside the unchanged Bold main-menu face. Both instances use the existing Source Sans OFL license. The native rebuild synchronizes both static fonts from this canonical library.

Current playable direction: **Sigil Split**, canonical inputs at current/sigil; see ../menu-refresh/sigil.md.
