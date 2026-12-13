# Window fit and Sigil HUD

Installed December 12, 2026. [Launch single-player](../../game-sp/Start-SinglePlayer.cmd) or see the [RTCW master plan](../visual-remaster-plan.md).

## Window fit

The game requested a 2560 × 1600 window on a 2560 × 1440 desktop with 2560 × 1392 available above the taskbar. The bottom menu controls were outside that area. The frame captured by the game alone could still look complete.

Both renderers now measure the monitor work area and window frame on launch and video restart. An oversized framed window shrinks proportionally and centers with room to grab its edges. Borderless mode uses the full monitor bounds. Fullscreen bypasses this adjustment. The requested resolution stays in the profile. The [Graphics page](window-hud-captures/display.jpg) displays the actual fitted size when the adjustment takes effect.

In the tested configuration the client was 2160 × 1350 at (200, 32) with left, top, right and bottom borders of 3, 26, 3 and 3 pixels. The outer window ran from y=6 to y=1385 inside the usable 1392 pixels. The [main menu](window-hud-captures/menu.jpg) and [journal](window-hud-captures/journal.jpg) retain the selected 16:10 aspect ratio. To fill this 16:9 monitor instead, choose **Desktop (native)** and **Fullscreen** under Graphics and apply.

## HUD

The [Sigil layout](window-hud-captures/hud.jpg) keeps the existing artwork and placement. In **Options → Game → View**, HUD Alpha now affects the persistent readouts. It also dims their journal notice. Context prompts, statistics, transient selection and failure screens keep independent opacity. The existing 0.8 setting can look slightly dimmer than the previous release. Use the maximum for the previous full intensity.

Small captions use a 13-pixel minimum font size at 720p. Key outlines align to whole pixels. The notebook and objective notices use the first key bound to `notebook`. Letters, numbers, printable punctuation, Tab, Enter, Space, function keys and the first five mouse buttons have labels. Unbound or unsupported shortcuts leave the prompt unlabeled. The failure panel displays all reason lines supplied by the original four-line message reader.

## Evidence

- An isolated profile reproduced saved mode 29 on Classic and [Rend2](window-hud-captures/rend2.jpg). The Classic video restart retained mode 29 and the same fitted bounds. A 3840 × 2160 window fit at 2400 × 1350. Switching to 1920 × 1080 kept the exact requested size and cleared the notice.
- The installed runtime opened the menu, loaded an isolated scratch save and opened the journal. The original profile's 13 files, including seven save files, matched pre-test SHA-256 hashes. All six tracked runtime files matched [deployment.json](deployment.json). All 149 menu package entries passed CRC and source comparison.
- Tested [J after rebinding](window-hud-captures/small.jpg), [lower opacity](window-hud-captures/dimmed.jpg) and [no binding](window-hud-captures/unbound.jpg) at 1280 × 720. A temporary test-profile script delivered the original Forest [two-line failure reason](window-hud-captures/failure.jpg) in Escape1 at 1024 × 768. This checks rendering only. No test overrides shipped.
- Manual fullscreen switching, mixed-DPI monitor moves, full campaign coverage and physical input remain open. See [TODO](../TODO.md).

## Maintenance

The shared window code is in `iortcw-master/SP/code/sdl/sdl_glimp.c` and the HUD in `code/cgame/cg_sigilhud.c`. Regenerate the two display menus with `Build-GraphicsPages.py`. Build with `project/Build-SinglePlayer.ps1` and package the full `project/menu-refresh/source` tree with `Build-Pack.py`. Stage and test both renderer DLLs, `main/cgame_sp_x64.dll` and `main/sp_z_menu_refresh.pk3` as a set. The generic menu-only deployment skips cgame.

From the RTCW root, run the following to verify the [rollback](Restore-BeforeWindowHud.ps1) without restoring anything.

```powershell
& .\project\menu-refresh\Restore-BeforeWindowHud.ps1 -CheckOnly
```

To restore, close RTCW and omit `-CheckOnly`. The script checks all 14 matching source, metadata, release and installed files, backs up the outgoing versions, and restores the pre-window-fit snapshot. It refuses changed files and leaves profiles, saves, documentation and build intermediates alone. Restore this update first if rolling back the earlier field journal release as well.
