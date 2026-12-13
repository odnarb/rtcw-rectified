# RTCW TODO

## Escape1 environment (2026-12-12)

- [x] Install the [first map-wide lighting and material pass](escape1-art/README.md). Check both renderers, nine views, a short camera move, an existing save, disabled packs and separate Escape2 loading.
- [x] Install the second texture pass and both Escape mission titles. Verify 15 cameras on each renderer, loading labels and ready screens.
- [ ] Investigate the prison corridor freeze with the [separate diagnostic launcher](freeze-check/README.md). The follow-up playtest and windowed tests with the copied save did not reproduce it. Capture the live stage and timeline during a fullscreen recurrence.
- [ ] Play the full Escape1 route in fullscreen. Check contrast, visible seams, checkpoint loading, and the natural transition into Escape2.
- [ ] Step 4 starts with the Escape1 desk typewriter. Check its other map uses, preserve its origin and footprint and compare it in both renderers. Then test a small amount of set dressing away from actor paths. See the [checkpoint notes](handoff-2026-12-12.md).

See the [RTCW master plan](visual-remaster-plan.md) for the sequence of visual work and the [window and HUD checks](menu-refresh/window-hud.md) for the December 12 build.

## Real screenshots for save points

- [ ] Replace the current mission-art stand-in in Save/Load previews with a real screenshot captured from the actual gameplay scene when saving. Keep each thumbnail associated with its specific save, and display the thumbnail for the selected save.
- [ ] Capture at sufficient resolution and quality for a clear preview, preserve the scene's aspect ratio, and avoid stretched or misleading framing.
- [ ] Refresh the thumbnail when a save is overwritten, preserve the correct association after reopening/reloading the save list or restarting the game, and remove the associated thumbnail when its save is deleted.
- [ ] Show a sensible placeholder for missing, unreadable, or legacy-save thumbnails without confusing it with a captured scene.

Status: Open; requested on 2026-11-30. This is a future implementation task, not an implemented feature.

## Damaged entries in pak0.pk3 (found and fixed 2026-12-01)

- [x] `maps/castle.bsp`, `maps/castle_b0.aas`, `maps/boss1_b0.aas` and `maps/boss2_b1.rcd` in `pak0.pk3` fail to decompress in both Python and .NET. The game-sp copy matches its recorded SHA256 and is identical to `game/Main/pak0.pk3`, so the original source pack was already damaged.
- [x] Check in game whether the Castle mission loads (and the boss1/boss2 levels), then get these files from a clean retail pak0 (e.g. Steam/GOG) and, without modifying retail packs, ship them in a separately named override pack.

In-game test, 2026-12-01: separate profile `project/test-profile/castle-check`, windowed, `+spdevmap <map>`; logs in that folder.

- `castle`: **does not load.** `CM_LoadMap( maps/castle.bsp )` → `ERROR: CMod_LoadBrushSides: bad shaderNum: -553648128`; the server shuts down and the game returns to the menu.
- `boss2`: **crashes the game.** Signal 11 (segfault) immediately after `AAS initialized`; reproduced twice. Most likely the damaged `boss2_b1.rcd` route cache.
- `boss1`: loads. The damaged `boss1_b0.aas` is read without error (the engine does not check zip CRCs) and the route cache was rebuilt. Whether the AI navigates correctly was not played or tested.
- [x] `boss2` workaround tested 2026-12-01: a dummy `.rcd` in the profile makes the engine rebuild the route cache. boss2 then loads and runs without crashing. The regenerated file and instructions are in `project/pak0-repairs/`. Installed in `game-sp/profile/main/maps/` on 2026-12-01.
- [x] Fixed 2026-12-01: `game-sp/main/sp_pak0_repair.pk3` carries the clean retail files from the user's second copy; castle/boss1/boss2 load. See `pak0-repairs/README.md`. (Previously: `castle.bsp` and `castle_b0.aas` (and, to be safe, `boss1_b0.aas`) needed clean copies from another retail install; they can't be regenerated. `wolfplat_1.iso` (Platinum disc 1) has no RTCW pak0; it needs disc 2 or a Steam/GOG copy.)

Status: Fixed (castle/boss1/boss2 load-tested, not played through); found during the model review (project/model-review/README.md).

## Sigil HUD follow-ups (2026-12-01)

- [ ] Capture in game the states the test save could not reach: low health (≤25 pulse), stamina boost hatching, a locked exit, breakables, and ordinary door/use hints.
- [x] HUD Style (`cg_hudStyle`) is available on the View page of Options and in-game Options; verified in source/package review 2026-12-02.
- [x] Raised the smallest Sigil labels and aligned key outlines to whole pixels. Tested at 720p on December 12.
- [x] Restore HUD Alpha for persistent Sigil readouts, show the current journal shortcut and preserve multi-line failure text.
- [ ] Review HUD contrast in bright snow and a torchlit interior, including concurrent pickup and journal updates.

Status: the HUD is deployed and tested (see project/menu-refresh/sigil-hud.md); these are refinements.

## Sigil briefing follow-ups (2026-12-01)

- [ ] Confirm in a real session that Enter / Space / click on the ready screen begin the mission. Synthetic input can't reach the game window, so this wasn't pressed in testing.
- [ ] Optional: per-mission backdrops (a new scene capture per level) instead of the shared Sigil courtyard.
- [x] Level-transition stats loading: dead code (g_missionStats is never set to `s=`); transitions use the Sigil briefing. See menu-refresh/sigil-screens.md.
- [ ] Check Leave → Restart Mission in a real session: the confirm text (start of map vs last checkpoint) and landing at the map start. Tested via a console hook only.
- [x] Bench designs done 2026-12-01 (menu-refresh/sigil-screens.md): mission failed, notices, cutscene skip hint, notebook, documents, books, pickups, holdable select, HUD Style option.
- [ ] Check in a real session: notebook Left/Right page turns, a real clipboard pickup, map-script notices (secret area, objectives), mission-failed screen from a scripted fail.
- [ ] Optional: a Sigil HUD guide (retail ui/ingame_help.menu is unreachable and describes the retail HUD).
- [ ] Optional: mission-failed choices (Load / Restart / Main menu) need a menu hook during the game's fade and reload.


## Review follow-ups (2026-12-02)

- [ ] Extend Build-MenuRefresh.ps1 to back up, deploy and hash cgame_sp_x64.dll and preserve existing deployment history. It currently cannot deploy a complete HUD release.
- [ ] Include matching menu/engine source snapshots in HUD update backups; make rollback source-consistent and clarify whole-pack effects. Existing -Update backups are runtime-only.
- [x] Fit oversized windows to the desktop in both renderers without changing the saved mode. Tested the 2560×1600 request and a video restart.
- [ ] Exercise in-game Graphics Apply/fullscreen switching as well as the front-end path. Check a move between displays with different scaling.

Evidence and review scope: menu-refresh/review-2026-12-02.md. Runtime unchanged by review.
