# Return to Castle Wolfenstein: Rectified

A Windows x64 single-player mod built on ioRTCW. Rectified brings together engine fixes, the Sigil interface and HUD, and the Escape1 environment art pass.

## Start here

Start with the [Escape visual audit](project/escape1-art/quality/README.md), [project notes](project/README.md) and [open issues](project/TODO.md). The [visual remaster plan](project/visual-remaster-plan.md) tracks the remaining work. Open the [material comparison](project/escape1-art/quality/compare.html) and [prop comparison](project/escape1-props/compare.html) locally in a browser after cloning. Some links in historical notes point to local captures, deployment records or backups.

## Build without deploying

Run these commands from the repository root in PowerShell. Use the portable w64devkit toolchain described in the [project notes](project/README.md) under `project/tools/w64devkit` and Python 3 on PATH.

~~~powershell
.\project\Build-SinglePlayer.ps1
New-Item -ItemType Directory -Force project/test-runtime | Out-Null
python project/menu-refresh/Build-Pack.py project/menu-refresh/source project/test-runtime/sp_z_menu_refresh.pk3
~~~

The engine build writes to `iortcw-master/SP/build/release-mingw32-x86_64/`. The upstream Win64 SDL, OpenAL and curl dependencies under `SP/code/libs/win64/` are build inputs. See [ioRTCW](iortcw-master/README.md) and its [license](iortcw-master/LICENCE.md).

The complete Sigil pack uses `project/menu-refresh/source/`. The smaller `project/menu-assets/current/sigil/` directory contains shared assets. Regenerating individual dossier prints requires the local artwork candidates. The checked-in package inputs are sufficient to rebuild the full menu pack.

The Escape prop builder uses Python 3.11 with NumPy and Pillow. Supply your own matching retail `game-sp/main/pak0.pk3` and run the following after creating the staging folder above.

~~~powershell
python project/escape1-art/build.py --out project/test-runtime/sp_z_escape1_art.pk3
python project/escape1-props/build.py
~~~

The [prop builder](project/escape1-props/README.md) writes to `project/test-runtime/field-journal/main/sp_z_escape1_props.pk3`. These commands leave the installed game untouched. The [model inventory](project/model-review/escape_audit.json) is included. Regenerating it requires all five local single-player packs.

## Keep the installation separate

Keep both live installations, saves, profiles, repair packs, installers, test runtimes and archives outside version control. Only the launcher helpers and profile marker under `game-sp/` belong in Git. A fresh clone does not include a playable copy of the game. Refer to the [asset inventory](project/single-player-assets.json) and [repair notes](project/pak0-repairs/README.md) when preparing a local installation.

Use the scoped deployment instructions in the [menu review](project/menu-refresh/review-2026-12-02.md). The older menu rebuild helper can change the live installation and omits cgame. Preserve existing saves and backups.
