# Sigil HUD: direction A, "instrument rail" (2026-12-01)

The in-game HUD from the concept in `project/model-review/concepts/hud.html` (direction A, every-weapon section) is now built into the game.

- **Deployed:** 2026-12-01 by `Deploy-SigilHud.ps1`.
- **Backup:** `project/menu-artwork-backups/before-sigil-hud-20261201-181550` (SHA256 manifest).
- **Rollback:** `Restore-BeforeSigilHud.ps1`.

## Switching it on and off

| `cg_hudStyle` | HUD | Notes |
|---|---|---|
| `1` (default) | Sigil HUD | |
| `0` | Retail `ui/hud.menu` | Unchanged; switches live from the console, no restart. |

- The cvar is archived, so it is saved in `wolfconfig.cfg`.
- If the pack's artwork or fonts are missing, cgame prints a warning and uses the retail HUD automatically.

## What it draws

All drawing happens in `code/cgame/cg_sigilhud.c`, which replaces `Menu_PaintAll` for the HUD:

- **Screen pixels:**
  - The layout is authored at 1920×1080 and scaled by height (`vidHeight / 1080`).
  - Elements are anchored to the real screen edges, independent of `cg_fixedAspect`.
- **Fonts:**
  - Source Sans 3 from the menu pack: Bold 72 and SemiBold 68 (shared with the UI's font cache), plus small faces Bold 34 and SemiBold 32.
  - Left side bearings are re-applied from a measured table. The renderer drops them, which made gaps like "Ob jectives".

### Vitals (bottom left)

- Health and armor use icons, with exact numbers and hairline bars.
- Health of 25 or less turns ember and pulses.
- Armor uses the shield icon and dims when 0.
- Stamina is a long track; while the stamina powerup pool lasts, brass hatching shows with "Boost".
- A "Notebook updated" or "Objectives updated" flag appears while `cg_youGotMail` is set.

### Weapon cluster (bottom right)

- The weapon name, badge (Silenced / Scoped / Snooper) and bank keycap appear above the readout. The ivory weapon silhouette is on the right.
- Each weapon type has its own readout:

| Weapon type | Readout |
|---|---|
| Clip weapons | Clip number, `/ reserve`, and pips (empties on the left); "Alt fire · Scope / Unscope / Snooper scope" where it applies |
| Empty clip | Pulsing ember "Reload", or "No ammo" when there is no reserve |
| Reloading | A brass ring around the crosshair fills as the reload completes (`weaponTime / reloadTime`); no text or timer, and the readout stays as it is |
| Dual Colts | `L 8 \| 8 R / reserve`, with two pip rows |
| Grenades and dynamite | Count, small silhouettes and a usage note |
| Panzerfaust | Loaded / Empty tube, plus spares |
| Venom | Belt clip and reserve, a belt bar and a heat row |
| Sten | Heat row |
| Flamethrower | Fuel % with a tank bar |
| Tesla gun | Charge % in 10 blue cells |
| Knife | "Silent · no ammo" |

- The heat track goes from ivory to brass to ember, with "Overheat" above 85%. It reads `cg.snap->ps.curWeapHeat`, as retail does.
- The selected holdable item appears above the cluster.

### Around the crosshair

- **Fuse ring** while a grenade is cooking (4 s; ember under 1 s) or dynamite is lit.
- **Dynamite label:** the ring shows "Fuse N s" (the same number as the retail "Timer:") and "throws itself in X s".
- **Countdown beeps:** these were moved out of the retail weapon-icon draw into `CG_GrenadePulseSounds`, so both HUDs keep them.

### Cursor hints

- Ordinary and rotating doors share the same "door ajar" icon. The first rotating-door icon (a door with a rotation arrow) read as a beer tap in game and was replaced on 2026-12-01.
- Each hint shows a Sigil icon and a verb under the crosshair (Open, Locked, Use, Pick up, Climb, Read, Man the gun, …).
- "Can't use · Two-handed weapon" appears for props when a two-handed weapon is out.
- Breakables show a 10-segment integrity meter.
- `cg_cursorHints` 0 and 3 behave as in retail. Size pulsing (1, 2) is not used.

### Exit indicator

- The bar fills as you approach (it reads the distance in `hintVal`) and shows "N m away" or "Step forward".
- It is brass when the exit is open and ember with a lock when locked ("Complete the objectives first").
- A Mission Stats card on the left replaces the grey and green box: Time, Objectives (ember if incomplete), Secret areas, Treasure (brass) and Attempts.
  - The rest of the HUD dims behind the card.
  - On 4:3 and 5:4 screens the card narrows to stay clear of the indicator.

### Scoped sway

- A brass sway meter (ember above 60%) sits at the scope's left edge in place of the red/green bar.

### Weapon select

- The number-key strip lists banks 1–0 down the right edge, showing only banks you own.
- The current bank is expanded with its alternatives. Weapons with no ammo are named in ember.
- The strip is drawn under the ammo cluster, so the cluster stays at full brightness.

The retail `CG_DrawDynamiteStatus` "Timer:" text is skipped while the Sigil HUD is active.

## Files

### Code (`iortcw-master/SP`)

- **New:** `code/cgame/cg_sigilhud.c`.
- **Hooks:**
  - `cg_draw.c`: the HUD replaces `Menu_PaintAll`, and the dynamite timer is skipped.
  - `cg_weapons.c`: the Sigil branch in `CG_DrawWeaponSelect`, plus `CG_AltWeapon` and `CG_SigilWeaponHasAmmo` wrappers.
  - `cg_newdraw.c`: `CG_GrenadePulseSounds`, factored out of the weapon-icon code.
  - `cg_main.c`: the `cg_hudStyle` cvar, and `CG_SigilHUD_Init` at the end of `CG_RegisterGraphics`.
  - `cg_local.h`: declarations.
- **Build:** `Makefile` adds `cg_sigilhud.o` to `Q3CGOBJ_`.
- **Patch and pre-change sources:**
  - Full patch: `sigil-hud.patch`.
  - Pre-change sources: `source-before-sigil-hud-20261201/`.
- **Shared menu code:** cgame also links `ui/ui_shared.c`, so it now carries this session's earlier mouse-focus and resolution-list changes. Neither affects the HUD, and the retail fallback was checked in game.

### Art (in the menu pack source, `source/`)

- `gfx/hud/sigil/*.png` (57 files), all white artwork tinted at draw time:
  - 37 icons at 128 px, rendered from `concepts/hud-icons.js`.
  - 16 weapon silhouettes taken from the retail icon alpha.
  - Helper textures: `dot`, `ring`, `disc` and `ramp`.
- `scripts/zz_sigil_hud.shader`: mipmapped, `nopicmip`, `rgbGen exactVertex`.
- **Silhouette fixes:**
  - The retail Garand icon had a stray blob above the scope, so it was erased.
  - The retail silencer icon is only the tube, so the silenced Luger uses the Luger silhouette.

### Deployed files

- `game-sp/main/cgame_sp_x64.dll` (copy in `menu-refresh/cgame_sp_x64.dll`).
- `game-sp/main/sp_z_menu_refresh.pk3`:
  - 108 files with forward-slash entries, built by a Python zipfile from `source/`.
  - The staged copy is `sp_z_menu_refresh.sigil-hud.pk3`.
- The deploy refuses to install unless both files match, byte for byte, the copies tested in `project/test-runtime/video-settings`.

## How it was tested

- **Runtime and profile:**
  - Isolated runtime: `project/test-runtime/video-settings`. It is identical to `game-sp` except for the two deployed files.
  - Fresh profile: `project/test-profile/sigil-hud`, with a copy of the `test_before_exit` save.
- **Scripted runs:** `+spdevmap save/hud_check.svg +exec weapons.cfg | exit.cfg`.
- **Captures** in `sigil-hud-captures/`:
  - `s_*`: 1920×1080 opengl1, `cg_fixedAspect 2`.
    - All 21 weapons, plus reloading, firing (Venom, Sten, flamethrower), dual Colts after firing, grenade cooking (fuse ring) and dynamite lit.
    - The weapon-select strip, the objectives flag, and the scope with the sway meter.
  - `m8b_x_*`: the real profile's setup, 1280×1024 opengl1 with `cg_fixedAspect 0`. Includes the exit indicator, Mission Stats card, distance after stepping back, and `cg_hudStyle 0` switching live to the retail HUD.
  - `r2_x_*`: 1280×720 on rend2.
- **Bugs fixed during testing:**
  - The select strip's darkening ramp was dimming the ammo cluster to about 50%.
  - Silhouettes (silencer, Garand).
  - Glyph bearings ("Ob jectives").
  - The Mission Stats card overlapping the exit indicator on 5:4.
- **Capture caveats:**
  - The `s_*` frames predate the bearing fix.
  - The top-left "Wrote screenshots" lines are capture artifacts.
  - Ammo reserves of 999 come from `give all`.

## Not covered / known limits

- **Not captured in game:**
  - Low health (≤25 pulse).
  - The stamina boost hatching.
  - Locked-exit and breakable states.
  - The ordinary door and use hints. The test save starts at the exit, so only the exit hint was exercised. The other hints share the same chip code.
- **Small screens:** at 1280×720 the smallest labels are about 9–10 px, because everything scales with height. The real profile, at 1280×1024, is about 95% of the design size.
- **Hints:** the retail hint icons for player/team markers (multiplayer leftovers) are drawn without a label.
- **Options menu:** superseded by the remaining-screens update: HUD Style is available on the View page of both Options menus (Sigil / Classic).

## Update 2026-12-01 evening: door icon and reload ring

- **Door icon:** found by opening a real rotating door in escape1 (`t279`, from the user's latest save, via `setviewpos -2768 1000 176 270`). The rotating-door hint icon was the odd element, so `doorrotate.png` now uses the ajar-door artwork; `hud-icons.js` matches.
- **Reload:** the "RELOADING" text and its horizontal bar are gone. A label-less brass ring around the crosshair (the same ring as the grenade fuse) shows reload progress. Not shown for the knife, grenades or dynamite.
- **Deployed** with `Deploy-SigilHud.ps1 -Update`; backup `project/menu-artwork-backups/before-sigil-hud-update-20261201-191326`.
  - `Restore-BeforeSigilHud.ps1` with no argument returns to the first HUD revision.
  - Run it with `-Backup` set to the `before-sigil-hud-20261201-181550` folder to return to the retail HUD files.
- **Captures:** `sigil-hud-captures/m8c_*` (1280×1024): reload ring at four stages, and the new door hint.

## Mauser reload animation matched to the reload timer (2026-12-01)

- **Cause of the "delay":** retail data, unchanged by the HUD work. The Mauser reload timer is 2.5 s (`ammoTable` in `bg_misc.c`), but its first-person reload animation (`models/weapons2/mauser/weapon.cfg`, RELOAD1: 23 frames at 14 fps) lasts 1.64 s. It then holds its last frame (loop-frames 1) for about 0.9 s before the clip registers.
- **Change:** an override `models/weapons2/mauser/weapon.cfg` in this pack plays RELOAD1 at 9.2 fps (2.48 s). It is cosmetic only: reload time, the ammo rules, `qagame` and the EXE are untouched. The retail `pak0.pk3` is untouched (the override wins because `sp_z_menu_refresh.pk3` loads after it).
- **Left alone:**
  - Garand: its animation already runs 2.67 s against its 2.5 s timer.
  - Scoped Mauser and snooper rifle: the viewmodel is hidden while scoped, so their 3 s reloads show no animation.
- **Known trade-off:** `mauser_reload.wav` (1.24 s, triggered at reload start) now ends about halfway through the slower animation (it used to end about three-quarters through). Retail's Garand has a similar gap (1.83 s sound over 2.67 s).
- **Verified in game** (1280×1024, `door_check` save): frame-by-frame comparison against the reload ring.
  - Before: the rifle reached its ready pose at about 69% of the timer and sat frozen until the clip filled.
  - After: it keeps moving and reaches the ready pose as the count turns from 9 to 10.
  - Captures: `sigil-hud-captures/mauser_reload_{before,after}_*.jpg`.
- **Deployed** with `Deploy-SigilHud.ps1 -Update`; backup `project/menu-artwork-backups/before-sigil-hud-update-20261201-195626`. To undo only this, restore that backup, or delete `models/weapons2/mauser/weapon.cfg` from `source/` and rebuild.

### Measured sound sync (2026-12-01)

- **Method:**
  - Recorded the same Mauser reload as a demo, then played it back with the engine's `video` command (AVI with game audio, 50 fps game time).
  - Done in the test runtime with `s_useOpenAL 0`, `s_sdlBits 16`, `SDL_AUDIODRIVER=dummy` and `s_sdlSpeed 22050`. The `video` command only works during demo playback, and the recorder only accepts 16-bit stereo.
  - Played back once with the retail 14 fps animation and once with 9.2 fps.
- **Timing accuracy:** ±20 ms (one video frame).
- **Sound hits** (after the reload starts): 0.21, 0.53, 0.61, 1.12 and 1.25 s.
- **Retail:** the sound matches the animation (clip arrives, clip pushed in, bolt closes). The animation stops at 1.58 s and the rifle then sits frozen for 0.92 s.
- **9.2 fps:** the motion runs until 3 frames before the timer ends, but the matching motion now happens 1.52× later. The clip sounds are 0.1–0.3 s early, and the bolt-closing sounds play about 0.6 s before the bolt moves, while the rounds are still being pushed in.
- **Contact sheet:** `sigil-hud-captures/mauser_reload_sound_sync.jpg`.

### Retimed reload sound installed (2026-12-01)

- **Choice:** candidate A, which the user picked by ear: the original `mauser_reload.wav`, cut into its three click groups (bolt lift; clip scrape and seat; bolt forward and lock), with each group moved so its first click lands on its motion in the 9.2 fps animation.
  - The groups start at 0.119, 0.612 and 1.500 s (originally 0.030, 0.354 and 0.938 s). The new file is 1.80 s long.
  - Pitch and samples are unchanged. The sound starts about 0.14 s after the animation (server event versus predicted animation), and that delay is included.
- **Override:** `source/sound/weapons/mauser/mauser_reload.wav`. Candidates and the original are in `audio-candidates/`. The builder script is `audio-candidates/build_candidates.py`.
- **Verified** by replaying the same demo with the AVI recorder:
  - Click clusters land within about 20 ms of their motion.
  - The last clack inside each group is about 90 ms early, because the spacing within groups is the original's.
  - `sigil-hud-captures/mauser_reload_sound_retimed_sync.jpg` shows matching poses at all five hits.
- **Side effect:** AI soldiers with a Mauser play the same file over their own (unchanged) third-person reload, so for them the clicks are more spread out.
- **ElevenLabs candidate B** (not installed): four generated clicks from flow "RTCW Mauser reload SFX" in the user's ElevenLabs account, about 21 credits. The generated takes were single clicks, and 3 of 9 were nearly silent.
- **Deployed** with `Deploy-SigilHud.ps1 -Update`; backup `project/menu-artwork-backups/before-sigil-hud-update-20261201-203235` (restores the slowed animation with the original sound).


## Review clarification (2026-12-02)

Current shared pack has 149 entries; earlier counts above refer to their release. HUD update rollbacks restore runtime binaries and package only: the latest manifest contains no matching source snapshot. Do not rebuild after rollback without reconciling source. See [review](review-2026-12-02.md).
