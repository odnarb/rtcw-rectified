# Escape1 environment, materials and lighting

December 12, 2026 · [Before and after](compare.html) · [RTCW master plan](../visual-remaster-plan.md) · [Play](../../game-sp/Start-SinglePlayer.cmd)

The second texture pass is installed. [Escape from Prison](captures/briefing/detailLive1.jpg) and [Escape from the Castle](captures/briefing/detailLive2.jpg) now appear on the respective briefing and ready screens. The loading bar uses the same titles in capitals. Map IDs, other missions, film cards and journal text stay unchanged. The updated UI also fits the last paragraph of the Escape orders into the briefing.

## Coverage

The [map audit](coverage.json) found 46 layered materials on 13,808 of 15,321 BSP draw surfaces (90.1%) across all 42 lightmap pages and 11 of 12 nonempty areas. The other area holds backdrop elements. Surface counts measure records in the compiled level. They do not measure visible pixels or independently loaded prop models.

The [installed pack](../../game-sp/main/sp_z_escape1_art.pk3) now contains 19 primary textures and a map-specific manifest. The 12 newest textures cover the door boards, forged iron, arch, jambs, cornice, two pillar patterns, corridor paving, flagstones, vault plaster, ashlar and gallery fresco. The remaining 27 materials combine their existing layouts with finer surface detail. The art is specific to Escape1. Geometry, scripts, save format and retail archives remain intact.

| Location | In-game sampling size |
| --- | --- |
| Dungeon | Wall courses, slate floor, cell door boards and corridor paving at 1024 x 1024, vertical timber at 256 x 1024, forged iron at 512 x 512 |
| Passageways | Arch, jambs, cornice, ashlar and plaster at 1024 x 1024, pillar faces at 512 x 1024 and 512 x 512 |
| Quarters and gallery | Studded oak door at 512 x 1024, wool runner, flagstones and fresco at 1024 x 1024 |
| Battlements | Frosted stone wall and paving at 1024 x 1024 |

The [source artwork](source/art/escape1) was created with the built-in image generation tool. [Prompts](prompts.json) record each asset. The renderer uses the original UV proportions, retains floor alpha, and keeps distance mipmaps. Rend2 derives normal and specular responses when enabled. World textures loaded alongside the pack retain their source detail, including transparent webs and signs.

The saved graphics settings requested vertex lighting and reduced texture detail. This pack uses the original baked lighting and lifts dim regions while retaining black and highlights. It leaves those preferences intact. A separate Classic fix counts light grid cells using integer endpoints. This can restore prop and character lighting on other levels where the renderer previously rejected valid grid data. The art pack only loads in Escape1.

## Verification

- [Compare 15 camera positions](compare.html) on Classic or Rend2. The default left image shows the previous pass. The first nine views can also be compared with the original appearance. The [cell door](captures/classic/detail/13_cell_door.jpg), [arch](captures/classic/detail/16_keystone.jpg), [gallery fresco](captures/rend2/detail/17_gallery_art.jpg) and [doorway in motion](captures/classic/detail/11_motion_door.jpg) show the new details.
- [Timing samples](detail-timing.json) used the same scratch save at 1280 x 800. Classic material preparation increased from 1.05 to 2.41 seconds, Rend2 from 1.18 to 2.56 seconds. In a short camera move, 74 measured frames on each renderer had median engine work of 1 ms and a 95th percentile of 2 ms, excluding the limiter. These are short samples only.
- The installed runtime loaded the save on both renderers. Both 1440 x 900 ready screens displayed the full orders, including the closing line. The [prison loading layout](captures/briefing/details1Load.jpg) and [castle loading layout](captures/briefing/details2Load.jpg) were captured with [a temporary menu in a test profile](qa_briefing.py) that holds each loading layout on the ready screen. Further checks covered [4:3](captures/briefing/details1Ready.jpg), [16:9](captures/briefing/detailWide.jpg) and the opening film card. No test menu is installed in the game.
- Escape2 and Escape1 with the pack disabled both loaded without material layers. Pre-existing shader and terrain remap warnings remain. All 13 original profile files retained their hashes.
- The earlier [prison freeze](../freeze-check/README.md) could not be reproduced. Its cause remains open. The second pass tests were windowed. A full fullscreen run, checkpoint restore and natural transition to the next mission remain to be tested.

## Build and recovery

Run from the RTCW root. The pack builder checks the installed archive against the reviewed material list.

```powershell
python project\escape1-art\build.py
& .\project\Build-SinglePlayer.ps1 -LogPath .\project\build-logs\escape1-art.log
python project\escape1-art\qa_views.py project\test-profile\escape1-review --motion
```

Stage both renderer DLLs from the release build next to the test EXE and the UI DLL in its main folder. Use the test runtime as fs_basepath and the new test profile as fs_homepath with `+spmap save/hud_check.svg +exec qa-views.cfg`. Repeat in a fresh test profile for the other renderer. Leave the QA camera pack in the test profile.

Launch with `+set r_surfacePacks 0` for a comparison without the layers. This retains the Classic grid precision fix. To roll back this second pass, close both builds and run [Restore-BeforeEscape1Detail.ps1](Restore-BeforeEscape1Detail.ps1). Use `-CheckOnly` to verify all 15 files and backups without restoring. The script preserves the outgoing versions and restores the previous source, build inputs, metadata and installed files. The new source PNGs and comparison captures stay available for review. Rebuild and restage before testing a restored version.

To remove the first pass as well, follow that restore with [Restore-BeforeEscape1Art.ps1](Restore-BeforeEscape1Art.ps1). Restore the window and HUD update last.
