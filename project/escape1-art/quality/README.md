# Escape visual audit and release

December 28, 2026 · [Compare the two builds](compare.html) · [Master plan](../../visual-remaster-plan.md) · [Play](../../../game-sp/Start-SinglePlayer.cmd)

**Keep ioRTCW for the current remaster.** The most visible loss came from throwing away texture and mesh detail before drawing the frame. The installed release improves the first mission within the existing campaign. The next large visual gain needs a hand-built character test with an animation review. A different engine would still need that art.

Brandon completed a playthrough of the preceding prop release and liked the result. This release received windowed checks on both renderers. There has been no full route sign-off on this version. The earlier [locked-door freeze](../../freeze-check/README.md) has no confirmed cause.

## What the audit found

| Area | Prior build | Installed change | Remaining risk |
| --- | --- | --- | --- |
| World materials | The 64-material layer pack covered 13,970 of 15,321 draw surfaces. Only 19 were dedicated primary textures. The remaining 45 relied on secondary detail, sometimes slate over painted metal. | Keep the 19 primary textures. Give secondary materials sharper sampling and matched stone, oak or steel detail where appropriate. Keep the engraved text clean. Process the original stages of additional diffuse maps, including decals, shutters, cloth, maps and model scenery. | Masks, reflected layers, animated lights and transparent surfaces need their original stage order. Small printed lettering cannot be recovered from interpolation. |
| Model surfaces | Saved Classic settings used texture reduction levels 2 and 3. A shared 128-pixel hand texture reached the GPU at just 32 pixels per side. | Retain original resolution before filtering. Use bounded cubic interpolation, linear alpha and restrained material grain. Add a dedicated high-resolution MP40 receiver with original shading underneath. | The original uniform art remains under the fabric detail. An attempted separate redraw was declined by the image tool. Original faces, hand shapes, seams and poses remain visible. |
| Model geometry | A positive model bias of 2 pushed even close objects toward their lower-detail versions. | Remove the positive preset penalty for MD3, MDC and skinned MDS geometry while the detail pack is active. Keep distance selection, model bias, special LOD flags and the [previous 13 prop designs](../../escape1-props/README.md). | A mesh with a single coarse silhouette still has that silhouette. This release adds no new geometry or bones. |
| Controls and graphics | Small dim paging labels were easily missed. | All 58 page buttons across six main and pause menu files now use larger text, taller targets and clearer brass labels. The graphics generator carries the same changes. | The graphics preference values remain saved. Escape overrides positive LOD bias and texture reduction on the affected resources while the pack is active. |
| HUD and scope | The same soft weapon silhouette appeared twice. The training sheet described red and green while the indicator used red and brass. | Give all 16 Sigil weapon masks 4× the pixels along each axis, reconstruct their alpha contours and retain a length cue with green for steady aim. Keep Classic, the crosshair options and existing icon placement. | The scoped steady color was checked in code. A live steadiness cycle still needs review. |
| Briefing and readers | The ready prompt faded to 50% and the body text to 72%. The journal already used 248 of the 256 menu item slots. | Keep the existing layouts and the illustrated spreads. Body text uses 91% opacity. The ready prompt stays at or above 80% apart from screen transitions. Reduced motion remains supported. | Keep more journal art data-driven. Actual save thumbnails need a separate capture and persistence design. |

[Options](captures/ui/after/controls.jpg) · [Mission brief](captures/ui/after/ready.jpg) · [4:3 loading](captures/other/load.jpg) · [Knife](captures/other/knife.jpg) · [Luger](captures/other/luger.jpg) · [Previous reader review](../../menu-refresh/field-journal.md)

## What the numbers mean

The [compiled-map audit](../coverage.json) counts 172 drawn material names and 42 lightmap pages. The 91.2% figure still describes the 64 named world layers. Per-image filtering leaves this count unchanged. It would be misleading to call this a percentage of the mission completed.

The [model inventory](../../model-review/escape_audit.json) resolves 99 separate retail model files, 94 MDC and five MDS, with 113 combinations of models and skins. It also identifies 145 baked misc_model placements. Variants include optional equipment and cinematic assets. Some registered resources never appear on screen. The audit lists 75 materials and 78 distinct stage images, including five paths under textures. Both renderer logs confirm all 78 reached source resolution or higher. **75 exceeded source size. Three reflection or environment images retained their native size.** The audit excludes global effects and later animation frames.

[Measured upload dimensions](measurements.json) compare the same copied save at 1440 × 900. The game reported 336 distinct names in the selected groups on both renderers. All 336 matched the staged dimensions in the installed game. These groups overlap the model inventory.

| Example | Previous GPU size, Classic | Current GPU size, both renderers |
| --- | --- | --- |
| MP40 receiver | 64 × 64 | 1024 × 1024 |
| Shared weapon hand | 32 × 32 | 512 × 512 |
| Infantry tunic | 128 × 128 | 1024 × 1024 |
| Infantry head 2 | 64 × 32 | 1024 × 512 |
| Switch face | 64 × 64 | 256 × 512 |
| MP40 HUD silhouette | 128 × 64 | 512 × 256 |

Of 164 registered names under models, 162 uploaded larger. The other two are the existing 1024² prop atlases. Of 92 names under textures, 65 grew on Classic and 63 on Rend2. Thirteen of the 64 world layers grew. The other layers already had higher sampling or received different fine detail at the same size. Image sizes alone say nothing about new mesh topology or recovered information.

## Cost and testing

| 1440 × 900, copied save | Classic | Rend2 |
| --- | --- | --- |
| Renderer image estimate, previous → staged | 199 → 557 MiB | 520 → 890 MiB |
| Client initialization, previous → staged | 4.76 → 5.56 s | 5.24 → 6.17 s |
| 95th percentile engine work, previous → staged | 3 → 3 ms | 3 → 3 ms |

These are single runs on the local RTX 5090. The estimate includes all listed image allocations. It is not measured total VRAM usage. The timing window samples 74 frames through the cell doorway, excluding the frame limiter. Startup varies with caching and system load. There is no full-level frame pacing or low-memory hardware result.

- Both staged renderers loaded 44 fixed views, three motion frames and a normal gameplay view. The installed builds repeated eight fixed views, motion and gameplay. Screenshots were sampled visually. The comparison viewer uses 13 paired views per renderer plus two UI pairs. Idle animation, flicker and HUD timing can differ slightly.
- The Classic test created a new scratch save, loaded it and verified the current save matched its bytes. A command-driven installed map change to Castle Keep returned the shared hand to its old 32 × 32 upload. The disabled-pack test and separate Rend2 Castle Keep load also bypassed the new layer. This did not exercise the scripted mission exit.
- Checked the Controls page at 1920 × 1080, ready state at 1440 × 900 and test-held loading screen at 1024 × 768. The special navigation and loading overrides existed only in temporary profiles. The pre-existing common.shader, ui_wolf.shader and terrain remap warnings remained. No new warnings appeared in the comparison runs.
- All 13 campaign profile and save files matched their pre-install hashes. Retail packs, BSP, visibility, collision, scripts, input bindings, AI, save format, executable and server game module are unchanged.

## Decisions deferred for review

1. **Character close-ups.** Start with one common infantry head and collar. A true high-poly replacement needs frame correspondence, mouth and eyelid motion, attachment tags, weight painting and checks against every pose and death animation. Test one actor at conversation distance before committing to all variants.
2. **Hands and weapons.** A separately authored first-person hand mesh needs matching grip, reload poses, weapon tags and field-of-view checks. Approve a single matched kit before expanding to all weapon families. Inspect the current MP40 receiver in recoil and reload first.
3. **Architecture and lighting.** Changing the cell silhouette, stairs, navigable props or structural shadows requires editable level geometry, a BSP and lighting rebuild, and navigation and script verification. No editable Escape map source has been found. Moving to physically based dynamic lighting would require a coordinated renderer and material pipeline review.
4. **Campaign coverage.** Keep the new visual treatment scoped to Escape. The menu readability and steady-color fixes are shared. Castle Keep needs its own inventory, outdoor lighting comparisons and memory budget before enabling the material pass there. Keep the existing campaign, maps and progression intact.

## Reproduce or restore

From the RTCW folder with the existing SP toolchain, Python 3.11 and Pillow, run

```powershell
python -B project/model-review/escape_audit.py
python project/escape1-art/build.py
python project/menu-refresh/Build-Pack.py project/menu-refresh/source project/test-runtime/field-journal/main/sp_z_menu_refresh.pk3
& ./project/Build-SinglePlayer.ps1 -LogPath ./project/build-logs/escape-quality.log
```

Stage both renderer DLLs next to the test executable and the UI and cgame DLLs under its main directory. The [shared filter](../../../iortcw-master/SP/code/renderer/tr_materialdetail.h) is enabled by the map manifest. [Prompts](../prompts.json) identify the detail atlas and receiver. The 22-entry material pack includes the manifest, existing 19 plates and two new images.

For the comparison use [qa_views.py](../qa_views.py) with a fresh scratch directory and --motion. Run imagelist after the save loads and before executing qa-views.cfg. Use separate fs_homepath values, logfile 2, the same window size, vertex lighting, r_picmip 2, r_picmip2 3 and r_lodbias 2. [measure.py](measure.py) accepts the profiles directory and prefixes for the baseline and final sessions, each followed by opengl1 or rend2. Local profiles and the test save stay outside the checkpoint.

To disable the entire Escape art and prop treatment for a session, launch with `+set r_surfacePacks 0`. To return to the preceding prop build, check the rollback from the RTCW folder.

```powershell
& ./project/escape1-art/Restore-BeforeEscapeQuality.ps1 -CheckOnly
```

Close the game and omit the switch to restore. The script verifies 38 current paths and 35 backups, archives outgoing files and removes only the three additions to active build inputs. It keeps audit data and screenshots. Rebuild and restage before using intermediate outputs again. For older releases restore quality first, then props, then Escape polish.
