# Listening Post playable menus

Installed and verified on 2026-12-01: the 43-file menu pack and rebuilt UI module now apply the Listening Post direction to Play, Load, settings, credits, Pause, in-game panels and dialogs. The approved widescreen main menu is pixel-identical at 1080p; its mouse/layout functions and six actions are preserved.

The package uses the shared dark background, opaque charcoal panels, brass focus/selected rows, bold Source Sans labels and Medium 500 utility text. Credits retain all 78 audited name/role pairs and both id Software paragraphs, with names left and roles right; long pairs wrap together and 33 QA testers scroll. Exit credits retain the retail exit behavior with paired roles. Save/Load rows show actual names/dates and a full selection band. Preview artwork still comes from the original mission levelshot: better actual save-point screenshots remain a TODO.

## Verification

- 496 compiled assertions exercise actual credit wrapping, themed/stock slider origins, thumb hits, click/drag endpoint bounds and popup Escape dispatch. Main mouse/aspect functions and list input functions are byte-preserved.
- Independent menu/action and credits audits passed. Type-first parsing fixes ensure real Save/Load columns retain their data.
- Actual engine captures passed at 1920×1080 and 1024×768. Two scratch saves were created in an isolated escape1 game, then one was loaded successfully via the engine's first-active-frame hook. Real Escape events returned Overwrite→Save and Restart→System, while ordinary Pause resumed gameplay.
- Installed Main, Controls, Load and Quit captures match staged pixels. Main also matches the previous approved 1080p baseline exactly. No new menu parsing or missing private-font errors were found.
- Build and rollback helpers passed PowerShell syntax validation. No CUA mouse click-through result is claimed; slider/hit testing uses actual compiled engine functions. Normal user profile hash remained `155ff620df1a8c0d7e11d450b5efd03e1b5aceacea7b25d95fdcb71d80260aa3` and no game process remained at handoff.

`captures/` contains production-order appearance checks. `behavior/` nested popup captures are input evidence only: their isolated menu-opening hook moves the Pause definition last to preserve child focus, so Pause's dim layer paints over children. They must not be presented as production appearance. The unchanged production-order modal is `captures/1920x1080/overwrite-production.png`; real production-order gameplay Pause is `captures/pause-live.png`.

## Rebuild and rollback

Run `RTCW/project/menu-refresh/Build-MenuRefresh.ps1` with the game closed. It syncs canonical artwork, Bold 700 and Medium 500 fonts from `project/menu-assets/current/listening-post/assets`, rebuilds the UI, packages the current source inventory and verifies required entries before deployment. Engine source is included here; the generated credits header identifies the audited canonical data source. Only the UI DLL is deployed, not the separately rebuilt cgame module or executable.

Run `RTCW/project/menu-refresh/Restore-PreviousMenu.ps1` with the game closed to restore the exact user-confirmed widescreen baseline. Backup: `project\menu-artwork-backups\before-listening-post-submenus-20261201-104825`. The helper preserves the outgoing source tree before restoring the previous pack, UI, engine source and helper scripts. Retail assets, central library, user saves/settings and multiplayer are untouched.

Pack SHA256: `2659e9a84e783547b401b1854dcf0fd19c5fc9ba92f641ba7fed9d2cd9ab3def`  
UI SHA256: `95f90c81bdeba6a5331de29b128e922ef7e83d9b591ebd7461312c979580144e`
