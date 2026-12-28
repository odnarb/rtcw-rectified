# RTCW master plan

Updated December 28, 2026. Keep the campaign playable in ioRTCW while improving how the world reads at normal play distance. Preserve the original pacing, silhouettes, navigation and mission logic. Retain the Sigil design developed for the interface. Keep retail archives intact and stage experiments in a separate runtime and profile.

[Visual audit](escape1-art/quality/README.md) · [Compare the latest build](escape1-art/quality/compare.html) · [Compare 14 prop views](escape1-props/compare.html) · [Compare 15 Escape1 views](escape1-art/compare.html) · [Build, coverage and rollback](escape1-art/README.md) · [Launch single-player](../game-sp/Start-SinglePlayer.cmd)

## Current build

**Finish Escape first.** Brandon played through the prop build. The subsequent [quality pass](escape1-art/quality/README.md) is installed on both renderers. All 78 audited stage images reached native resolution or higher. Check the current build in fullscreen before approving [character or structural work](escape1-art/quality/README.md#decisions-deferred-for-review).

The [new props](escape1-props/README.md) cover the cell fixtures, switch and relay cabinet, radio desks, chests and skulls. The [interface release](menu-refresh/field-journal.md) covers both prison documents, both journal spreads, mouse controls, default reticle and loading labels. Review [the remaining checks](TODO.md) before expanding to the next map. Surface coverage measures only the compiled geometry. Level sign-off also requires the fullscreen route, checkpoints and exit, prop behavior in normal play, and a decision on the unresolved freeze.

**Open issue, December 12** — The fullscreen playtest froze after a door attempt and a turn in the prison corridor. Alt+F4 ended the session. The [diagnostic launcher and test results](freeze-check/README.md) cover this route. The follow-up playtest did not reproduce it. The cause remains open. Continue the visual work and capture the live log if it recurs.

| Area | Installed | Check next |
| --- | --- | --- |
| Escape1 | [19 primary textures](escape1-art/source/art/escape1) and 45 additional layered materials reach 13,970 of 15,321 BSP draw surfaces (91.2%). Both renderers use all 42 baked lighting pages. | Walk the full mission in the saved fullscreen configuration, inspect seams and readability, save and reload, and play the transition to Escape2. |
| Models and materials | [99 separate model candidates](model-review/escape_audit.json), 75 above-native image uploads and three native environment images. The current pass retains the detailed near meshes and adds a dedicated receiver texture. | Inspect close characters, hands and weapon reloads. Test lower-memory hardware before extending the pass. |
| Display | [Window fit](menu-refresh/window-hud.md) keeps the title bar and footer inside the work area in both renderers. Graphics shows the fitted size when a request is too large. | Check switching between fullscreen and windowed from Pause, and moving to a display with different scaling. |
| HUD | [Sigil](menu-refresh/sigil-hud.md) retains the existing left and right readouts, icons, colors and Classic toggle. Small labels and key outlines are clearer. HUD Alpha works on the persistent readouts. A journal update shows the bound key when supported. Multi-line failure reasons are complete. | Compare readability in bright snow and dark interiors. Check low health, stamina boost, locked exits and a pickup arriving at the same time as a journal update. |
| Interface | [Menus and field journal](menu-refresh/field-journal.md) have short transitions, reduced motion, objective counts, keyboard and wheel navigation, dossier inserts and readable book annotations. | Check physical input and the longest briefing text. Replace mission artwork in save slots with actual scene thumbnails. |
| Cinematics | Six chapter cards, skip hints and aspect-correct movie playback are in place. | Review cuts and timing with existing actors. Revisit close-ups after testing the first remodeled head. Restore the prerecorded opening video separately. |

## Work in order

1. **UI and HUD — installed.** The Escape loading and ready screens now show [Escape](menu-refresh/escape-polish-captures/load1.jpg) and [Castle Keep](menu-refresh/escape-polish-captures/load2.jpg). Keep the existing Sigil layout. Continue the [open UI checks and save thumbnails](TODO.md) alongside the art. A quieter optional HUD can be tested after the new levels are playable.
2. **Escape1 environment — fixture pass installed.** Benchmark the whole first map with the cell and corridor as the main reference. The camera suite covers 36 fixed locations and angles across dark, torchlit, furnished and outdoor areas. A short moving camera crosses the cell threshold. Compare with the same save, field of view and display settings.
3. **Textures and lighting — quality pass installed.** The [measured release](escape1-art/quality/README.md) uses distinct material grain, richer model textures and a preserved alpha path. Rebuilt the appearance of the cell wall, slate floor, timber beam, snow-covered wall, paving, studded door and gallery runner. The fixture pass adds detail to 18 opaque materials, including signs and instruments. The second pass added 12 textures for cell doors, forged iron, masonry, flooring and a gallery fresco. Material preparation took about 1.4 seconds longer in the [windowed test](escape1-art/detail-timing.json). Preserve alpha on the floor and webs, check repeat patterns, and compare low light and outdoor contrast in motion. The [coverage audit](escape1-art/coverage.json) measures surface counts. It does not imply every pixel or prop has been remade.
4. **Geometry and props — installed.** The [Escape release](escape1-props/README.md) adds 13 new designs and two lighter variants. The typewriter and lever use their original entities. Nine breakable details follow the two radio desks. All seven skulls, nine sets of manacles and ten storage chests received new geometry. Confirm contact shadows, sightlines, patrols and checkpoint behavior during the fullscreen route before broadening coverage.
5. **Character models — surface filtering installed, mesh work deferred.** Begin with one common infantry head and collar in Escape. Test the director at the desk in cutscene1 after this pilot. Compare upgraded skin and cloth materials against a rebuilt head, collar and hands. Preserve attachments, animation frame mapping and body weights. Check the jaw, eyelids and neck in motion. The [model inventory](model-review/README.md) covers 711 assets including 32 MDS bodies.
6. **Cinematics — presentation installed, shot work proposed.** Review timing and framing against the original cameras. Finalize facial close-ups after the character test. Treat the opening RoQ as a separate video restoration.
7. **Campaign expansion — pending playtest.** Compare quality and timing with the original and test a brighter second map. The Escape1 pack uses a map-specific manifest. Many underlying textures also occur in other missions. Add each level explicitly after review.

### Structural limits

The local Escape1 files contain an IBSP 47 compiled level. No editable escape1.map was found. The art pack leaves level geometry and baked assets on disk unchanged. Use a visual-only per-map prop list or existing misc_gamemodel entities for set dressing. Changing room shapes, stairs or walkable areas requires editable geometry, a compatible compiler, a lighting pass and fresh navigation checks.

### Engine decision

Stay with ioRTCW if the route looks good while the existing campaign, controls, saves and scripts still work. Compare frame times and loading times, and test an existing save, a new checkpoint, patrols and scripted scene transitions before expanding.

Consider a separate Unreal prototype if the target depends on fully dynamic bounced lighting, much denser geometry or a fundamentally different character animation system. [Epic's Lumen overview](https://dev.epicgames.com/documentation/unreal-engine/lumen-global-illumination-and-reflections-in-unreal-engine) explains the lighting trade. Estimate the cost of porting or rebuilding interactions, movement, AI, scripting, cameras, menus and save behavior alongside the environment work. A beautiful static room alone would be an incomplete comparison.

The opening RoQ is a separate video restoration problem. Replacing game models affects real-time scenes only. Camera edits, title cards and fades can be reviewed with current assets. Lock facial close-ups after the character test.
