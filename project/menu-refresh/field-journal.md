# Field journal and cinematic presentation

Installed December 12, 2026 in `game-sp`. Launch with [Start-SinglePlayer.cmd](../../game-sp/Start-SinglePlayer.cmd). The [Escape1 art pilot](../visual-remaster-plan.md) is a separate proposal. The maps, character models, scene choreography and movie files are unchanged.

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
