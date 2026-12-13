# Shared modal backdrop repair

Installed November 30, 2026. The new design dashboard is a separate review artifact; this release repairs the existing game's backing panels while preserving layouts, copy and behavior.

The Window_Paint path skipped ordinary textured filled panels when cg_fixedAspect was 2. It now draws those panels once and centers them correctly, while only the widescreen fade stretches. Regression checks using the actual function passed 37 cases across aspect settings, screen shapes and panel variants; the baseline reproduced 10 failures.

20 retail menu overrides provide explicit near-opaque charcoal backdrops for all 18 dialog/confirmation definitions and six additional in-game panels. This includes nested delete/overwrite/name prompts and embedded leave/restart/quit states. 47 backing layers were adjusted. Only backcolor and bordercolor property lines changed in those definitions; actions, rectangles, fonts, fields, conditions and mouse behavior are preserved.

Package: game-sp/main/sp_z_menu_refresh.pk3 — 31 files. UI module: game-sp/main/ui_sp_x64.dll. The engine executable and game modules were not replaced. The user's configuration remained byte-identical through deployment and isolated verification.

Runtime captures confirmed Quit at 2560x1440 and 1024x768, renderer-restart prompts at both sizes, and a nested overwrite prompt at 2560x1440. No save/delete/overwrite confirmation was executed. No new manual click-through was performed. Existing retail warning messages and legacy asset fallbacks remain.

The complete submenu redesign remains proposed in the review dashboard. It is not yet a native implementation of the new layouts or Source Sans body font. The main-menu Cormorant font and mouse fix remain installed.

Backup: project\menu-artwork-backups\before-modal-repair-20261130-191542

UI SHA256: 3734f91c5bc6bca6d9356eeb35e04ac0d114c2b29f281343ab6e2c8460e2545b

Pack SHA256: ad5a2457c007f8139ef3a6107dcd2734ff25ecb0916ce1120d23645f58fcee8c

Build-MenuRefresh.ps1 packages the current source directory and rebuilds/deploys UI. Restore-PreviousMenu.ps1 restores the immediately preceding pack and UI module. Source files remain available after rollback.
