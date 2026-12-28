# Escape props

December 28, 2026 · [Compare 14 views](compare.html) · [Master plan](../visual-remaster-plan.md) · [Play single-player](../../game-sp/Start-SinglePlayer.cmd)

The new models are installed in `game-sp/main/sp_z_escape1_props.pk3`. The matching `cgame_sp_x64.dll` is in both `game-sp/main` and `project/menu-refresh`. The archive contains 13 designs, two lighter distance variants, two original material images and a shader script. [Model measurements](models.json) include triangle counts and bounds. [Release hashes](../menu-refresh/deployment.json) are under `hashes` and `escapeProps`.

## What changed

- The original 18-triangle typewriter now has separate reels, type bars, carriage, a curved sheet of paper, 43 QWERTZ keys and a full-width space bar. Its replacement stays within the original bounds. A paper stack and pencil sit beside it.
- The prison lever uses the existing scripted pivot on brush 31. A fitted switch housing, raised louvers, dials, knobs and fasteners surround it.
- Both radio desks have new gauges, microphones and telegraph keys. Nine attachments follow the breakable brushes in the server snapshot. [Fresh lower desk](captures/checks/lower.jpg) · [Fresh upper desk](captures/checks/upper.jpg)
- All seven compiled skulls and nine sets of wall irons use new silhouettes and textures. The cell gained small chips near the bedding. All ten chests with this lid have iron straps, latches, rivets and grips on the existing wood.

[Client code](../../iortcw-master/SP/code/cgame/cg_escapeprops.c) registers the models on Escape only. It binds the typewriter and switch to their original entities and adds 38 placements. Two temporary shader remaps hide the baked skulls and irons while the replacements are active. The previous map materials return at shutdown. Original retail archives, BSP, brush collision, navigation, scripts, save format, engine and renderer binaries are unchanged. The 91.2% [surface inventory](../escape1-art/coverage.json) measures materials, separately from this work.

## Build and verification

Use the existing Windows SP toolchain and Python 3.11 with NumPy. From the RTCW folder, run

```powershell
python project\escape1-props\build.py
& .\project\Build-SinglePlayer.ps1 -LogPath .\project\build-logs\escape-props.log
Copy-Item .\iortcw-master\SP\build\release-mingw32-x86_64\main\cgame_sp_x64.dll .\project\test-runtime\field-journal\main\
python project\escape1-art\qa_views.py project\test-profile\props-review --motion
```

The prop builder checks the local BSP hash, entity mappings, compiled surfaces, placement data and model registration order. It parses each new mesh with the separate [model reader](../model-review/tools/rtcw_models.py) and verifies the staged archive. The images and art prompts live beside the mesh generators. The builder writes to the test runtime only.

Use the existing test runtime as `fs_basepath` and the new review folder as `fs_homepath`. Launch with `+spmap save/hud_check.svg +exec qa-views.cfg`. Use a new directory per run. The [camera helper](../escape1-art/qa_views.py) depends on the isolated test save. The save is excluded from checkpoints.

| Check | Result |
| --- | --- |
| Classic and Rend2 at 1280 × 800, windowed | A copied save loaded on each renderer. Each stage run covered 36 fixed views and three motion frames. The installed build repeated seven fixed views and the motion pass on each renderer. No new shader warnings. |
| Short cell doorway run | [Frame samples](timing.json) cover 74 frames per run, excluding the limiter. Both installed medians were 2 ms with 3 ms at the 95th percentile. The stage results varied from 1 to 3 ms median. This samples one part of the level. |
| Fresh Escape in Classic | A test-profile menu invoked the normal mission-start script. Skipping the opening camera and moving to each desk showed all controls present. The lower bank was already gone in the copied save. |
| Installed interactions in Classic | Used a copied save and developer positioning. The [lever](captures/checks/lever1.jpg) [rotated](captures/checks/lever2.jpg) on activation. Shots destroyed the [typewriter](captures/checks/type1.jpg) and [radio bank](captures/checks/radio1.jpg). The [typewriter debris](captures/checks/type2.jpg) and [cleared desk](captures/checks/radio2.jpg) show that replacement parts disappeared. |
| Scope | With `+set r_surfacePacks 0`, the original props returned. Trainyard loaded without the Escape hook. All 13 normal profile and save files retained their SHA-256 hashes. |

The next test is [a full mission in fullscreen](../TODO.md), including the locked door and turn, actual pickups, patrols, checkpoint reload and normal exit into Castle Keep. The [earlier freeze](../freeze-check/README.md) remains unresolved.

## Restore

Restore the [subsequent quality release](../escape1-art/quality/README.md#reproduce-or-restore) before running this older restore. Close the game before restoring. From the RTCW folder, verify without changing files using

```powershell
& .\project\escape1-props\Restore-BeforeEscapeProps.ps1 -CheckOnly
```

Omitting `-CheckOnly` archives the outgoing files, restores the eight previous versions and removes the new active pack and client module source. The authoring kit, notes and captures remain available. Rebuild and restage before using build outputs again. To undo the earlier interface release as well, follow this with [Restore-BeforeEscapePolish.ps1](../menu-refresh/Restore-BeforeEscapePolish.ps1).
