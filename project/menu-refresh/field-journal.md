# Field journal and cinematic presentation

## Escape polish, December 28, 2026

Installed in [game-sp](../../game-sp/Start-SinglePlayer.cmd) with the [Escape1 material pass](../escape1-art/README.md). The [master plan](../visual-remaster-plan.md) tracks the remaining work.

- **Options → Controls** starts with [Invert Mouse, sensitivity and smoothing](escape-polish-captures/controls.jpg). The [pause menu](escape-polish-captures/options.jpg) has the same order. Reopening the page reads the current pitch. Changing direction preserves its magnitude and uses 0.022 if pitch was zero. Zoom bindings now sit together. The [tab labels](escape-polish-captures/graphics.jpg) have a nine-unit inset and separate hit areas.
- **Options → Game → View** shows [the new preview](escape-polish-captures/preview.jpg). Sigil's default crosshair 4 uses a fixed center and outlined marks drawn in display pixels. The gap follows weapon spread. Size, opacity, health color and offsets remain adjustable. [Sigil](escape-polish-captures/hud.jpg) and [Classic](escape-polish-captures/classic.jpg) retain separate looks. Other slots, scopes, friendly indicators and stereo targeting use their existing paths.
- **N** opens the journal with the current profile. Its footer sits 23 logical units higher. [Objectives and route](escape-polish-captures/journal.jpg) and [orders, contact and courtyard](escape-polish-captures/second.jpg) use complete paragraphs from the shipped Escape mission text. All three illustrations are new interpretations. Treat the courtyard as atmospheric art. The journal uses 248 of 256 menu items.
- [Watch Orders](escape-polish-captures/watch.jpg) and [Interrogation](escape-polish-captures/report.jpg) use the new clipboard. The reader sets each original text once, preserves address blocks, adapts type to the page and keeps [illustrated steps](escape-polish-captures/kobra.jpg) and [training notes](escape-polish-captures/long.jpg). Any key closes it. [Image prompts](escape-reader-prompts.json) cover the three journal illustrations and board created with the built-in image generator.
- Loading titles now read [Escape](escape-polish-captures/load1.jpg) and [Castle Keep](escape-polish-captures/load2.jpg). Their [first](escape-polish-captures/ready1.jpg) and [second](escape-polish-captures/ready2.jpg) ready screens agree. Other mapped campaign levels use their briefing titles in the loading bar, including [Tram Ride](escape-polish-captures/tram.jpg). Film labels and internal map IDs are unchanged.

### Checks and recovery

Test profiles are under `project/test-profile/escape-polish`. A development-only command drove the two menu paths, page turns, preview and clipboard cases. The custom pitch test went from -0.033 to +0.033 and back. The 4:3 run measured all 48 clipboard groups against the available height, with the two-part launch sheet also inspected visually. Tested layouts included 1024 × 768, 1920 × 1080 and 2160 × 1350. The latter was the fitted window for a 2560 × 1600 request. The test command and logging were removed before rebuilding. The loading captures used a test-only menu override to hold the real layout for inspection.

Both installed renderers opened a copied save, displayed the journal, returned to play and showed crosshair Off, Classic and Sigil again. All 153 packaged files matched source. All 13 live profile and save files matched the pre-install hashes. Existing retail shader warnings remained. Fullscreen play, physical input, natural pickups, checkpoint progression and the level exit still need a playthrough.

Restore the [quality release](../escape1-art/quality/README.md#reproduce-or-restore) first and then the [prop release](../escape1-props/README.md#restore). [Restore-BeforeEscapePolish.ps1](Restore-BeforeEscapePolish.ps1) with `-CheckOnly` verifies 30 paths, including five new files. For rollback close the game and omit the switch. It archives outgoing files before restoring the 25 earlier versions and removing the five additions from the active inputs. No save or profile files participate. Rebuild and restage after rollback. Use this restore before the earlier Escape1 detail restore.

## December 12 baseline

The following notes describe the earlier journal and cinematic work.

## In the game

- [Single-player menu](field-journal-captures/main.jpg) keeps the Sigil artwork, replaces the disabled multiplayer entry with a section heading and shows Enter and Escape hints. Short fades run on the UI clock, including during pause. Choose **Options → Game → View → Menu Motion** for reduced motion (`ui_reduceMotion 1`).
- [Journal](field-journal-captures/journal.jpg) shows mission, page number and live objective progress. [Dossier prints](field-journal-captures/dossier.jpg) fill otherwise blank right pages. Existing mission notes and maps take priority. The journal uses 253 of 256 menu items. Check this limit before adding more.
- Turn pages with left and right, Page Up and Page Down, the wheel or the page buttons. [Zemph's journal](field-journal-captures/zemph.jpg) now uses a registered font. [Report annotations](field-journal-captures/report.jpg) have room below the body.
- Six cutscene maps get ready screens with dossier artwork, including the [opening briefing](field-journal-captures/chapter.jpg) and [epilogue](field-journal-captures/epilogue.jpg). The [Sigil skip hint](field-journal-captures/cutscene.jpg) follows fades and stays hidden in scenes without a working skip. The [intro movie](field-journal-captures/intro.jpg) preserves the authored presentation ratio on widescreen.

## Verification

Isolated test profiles and screenshots are in `project/test-profile/field-journal`. Tested the menu, chapter cards, real-time intro and epilogue, movie fit, reports, journal and page controls. Navigation tests used the engine's input handler via a temporary development command, removed before the release build. Physical keyboard and mouse feel and a full campaign playthrough remain untested. Checked objective counts against 26 mission scripts. Village2 groups objectives in the briefing. SFM and Trainyard include an explanatory note.

The release build loaded a scratch save and displayed the journal in Classic at 1920 × 1200 and [Rend2 at 1024 × 768](field-journal-captures/journal-rend2.jpg) with reduced motion. Repeated the scratch save and journal check in the installed game with an isolated profile at 1280 × 800. All 149 package files passed CRC and source comparison. The 13 normal profile files matched their original hashes after testing.

## Rebuild and restore

Run from the RTCW root. Regenerate readers only when editing the generator. The following build stages the package in the test runtime.

```powershell
python project\menu-refresh\Build-ReaderMenus.py
& .\project\Build-SinglePlayer.ps1 -LogPath .\project\build-logs\field-journal.log
python project\menu-refresh\Build-Pack.py project\menu-refresh\source project\test-runtime\field-journal\main\sp_z_menu_refresh.pk3
```

The build leaves binaries in `iortcw-master/SP/build/release-mingw32-x86_64`. Stage the EXE at the test runtime root and the UI and cgame DLLs under its `main` folder. Run with `fs_basepath` set to the test runtime and `fs_homepath` set to a dedicated test profile. Use the tested EXE, UI DLL, cgame DLL and package together for installation and the matching release copies in `project/menu-refresh`. Record their hashes in [deployment.json](deployment.json) and preserve earlier entries. The generic Build-MenuRefresh script omits cgame.

[Restore-BeforeFieldJournal.ps1](Restore-BeforeFieldJournal.ps1) checks the 24 changed code, menu, deployment and release files against `project/menu-artwork-backups/before-field-journal-20261212/changes.json`. Run the check with the following command.

```powershell
& .\project\menu-refresh\Restore-BeforeFieldJournal.ps1 -CheckOnly
```

To restore, close RTCW and omit `-CheckOnly`. The script refuses mismatched files, saves the outgoing copies, then restores the previous version. Profile files, saves, documentation, QA captures and build intermediates stay in place. Rebuild from source before using build outputs again.
