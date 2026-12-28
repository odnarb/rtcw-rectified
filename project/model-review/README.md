# RTCW model review (2026-12-01)

A read-only inventory of every 3D model in the retail single-player packs, plus a local three.js dashboard for browsing them. No game files, packs, DLLs or profiles were changed.

## Escape model review, December 28

Run python -B project/model-review/escape_audit.py from RTCW to reproduce the [Escape inventory](escape_audit.json) using the local game packs. The [visual audit](../escape1-art/quality/README.md) compares these candidate materials with actual renderer uploads and documents the limits of the inventory.

## Open the dashboard

Run this command from the repository root in PowerShell.

```powershell
python -m http.server 8791 --bind 127.0.0.1 --directory project\model-review
```

Then open <http://127.0.0.1:8791/>. three.js 0.160.0 is vendored in `vendor/three-0.160.0/` (`three.module.js`, `addons/controls/OrbitControls.js` and the MIT `LICENSE`, downloaded from jsDelivr), so the page works offline. The SHA256 hashes are `76dea815…a495` (three.module.js) and `5a44a9e8…7b064` (OrbitControls.js). A link like `#models/players/bj2/body.mds` opens that model directly.

Controls:

- **List:** search, category, format and sort filters, and "Missing tex only". The ↑/↓ keys step through the list.
- **Materials:** Textured, Grayscale (lit neutral material) or Wireframe, plus a Wire overlay and a Double-sided toggle.
- **Views:** 3/4, Front (Quake +X), Side, Back and Top. Keys 1–4 pick a view and F re-frames. You can orbit, pan and zoom with the mouse.
- **Animation:** a frame scrubber, play/pause (Space) and fps.
- **Skins:** a skin selector for models with `.skin` files. For MDS bodies there is also "Attach head", which places `head.mdc` at `tag_head`, and a Skeleton overlay.
- **Texture panel:** each surface shows its shader name, how it resolved (shader script or direct image, `.tga`→`.jpg` fallback), the source pack, size and alpha, blend/cull notes and a thumbnail. Missing textures are flagged. Click a thumbnail to open the full image.
- **Copy path** copies `pack:virtual/path`. **Screenshot** saves a PNG.

## Files

- `tools/rtcw_models.py` is the inventory and converter, read-only over the packs. It takes about 3 s:
  `python -I project/model-review/tools/rtcw_models.py` (add `--no-export` for the inventory only).
- `inventory.json` is the full inventory: per model, its pack, format, frames, surfaces, shaders, skin mappings, resolution results, tags, bones and the decode check.
- `inventory-summary.md` has counts, unresolved references, menu model references and the parse/decode check.
- `data/models/**.json|.bin` hold browser geometry (66.6 MB). `data/tex/**` holds 551 referenced textures: TGA files are converted to PNG and JPG files are copied as-is. All paths are lowercase.
- `index.html`, `app.js` and `style.css` are the dashboard.

## Findings (see inventory-summary.md for detail)

- The retail packs contain 711 models, all in `pak0.pk3`: 664 MDC, 15 MD3 and 32 MDS. By category: 276 characters (MDC heads/parts plus 32 MDS bodies), 189 weapons, 123 mapobjects, 56 items, 51 gibs/debris, 10 furniture, 2 flags and 4 main-menu UI models.
- Main menu: `ui/main.menu` asks for `.MD3`; the engine loads `.MDc` first. The four menu models are `bjui_b`, `flag_americanui`, `flag_naziui` and `icon_burn`. The Nazi flag texture is the `sp_pak2` override.
- Every model file parses. Decoded geometry matches the stored frame bounds within 0.1 unit for 668 of 674 checkable files. 37 files store placeholder bounds. The six misses are all MDS bodies, off by 0.12–3 units (largest: `director`), probably because of torso blending at export.
- 706 of 711 models have all their textures. Most models ask for `.tga` but ship `.jpg`, which the engine swaps the same way. The resolver follows the engine's lookup rules (2026-12-01 fix): any extension is stripped, shader names are compared literally (separators must match), and file lookups treat `\` and `/` as the same.
  - In the engine, a missing image becomes the built-in placeholder: a 16×16 dark grey square with a black border. Missing textures are cosmetic and never crash the game.
- The gaps that remain, and whether the game uses them (searched in the game source and the entity lists of every readable map; `castle.bsp` can't be read, see below):

  | Model | Gap | Used? | Effect |
  |---|---|---|---|
  | `ammo/rocket/rocket.mdc` | `bomb` surface: `panzerfast1a.tga` doesn't exist | Yes: Panzerfaust projectile (`cg_weapons.c`); also `misc_firetrails` in `assault` | The rocket body in flight shows the placeholder; its flare and flash surfaces are fine. Small, fast and dark, so easy to miss. |
  | `mapobjects/letters/type.mdc` | Shader `models\mapobjects\letters\OSA` maps `osa2.tga`, which doesn't exist (`osa.jpg` does) | Yes: `cutscene19.bsp` | Typewriter letters in that cutscene show the placeholder. |
  | `players/skel/{head,upper,lower}.mdc` | Skins point at `models/players/zombie/sk_*.tga`, which don't exist | Loaded for zombie levels (`cg_players.c`), but the code that draws them is commented out | Never drawn. |
  | `powerups/health/health_wallbox2.mdc` | `door` surface has no shader | `item_health_wall_box` exists in code but no readable map places it | Probably unused. |

  - False alarms in the first report, now fixed: `barrel_c` (used by `props_flamebarrel` in `tram`, `village1`, `swf` and `sfm`) resolves through the backslash shader `models\furniture\barrel\barrel_m01g` to `barrel_m01.jpg` (`sp_pak2`). `chandlier_new` (used in `chateau`) resolves its `.psd` name through a shader to `chandlier4l.jpg`.
- **Damaged pack entries (more serious than any texture):** four entries in `pak0.pk3` fail to decompress in both Python and .NET: `maps/castle.bsp`, `maps/castle_b0.aas`, `maps/boss1_b0.aas` and `maps/boss2_b1.rcd`. No later pack overrides them. The `game-sp` copy matches the recorded SHA256 and is byte-identical to `game/Main/pak0.pk3`, so the original source pack was already damaged. In-game test: `castle` does not load (`CMod_LoadBrushSides: bad shaderNum`), `boss2` crashes the game (signal 11) and `boss1` loads; see `../TODO.md`.
- 147 embedded MDS/MDC character shader names are empty or stale, but the skins replace them with textures that resolve.
- 32 MDC files are tag-only: hand and stand models with 0 triangles.

## Viewer limitations

- MDS bodies are posed with legs frame = torso frame and an identity torso axis. In-game legs/torso blending and the `wolfanim.cfg` animation names are not shown. Only `head.mdc` is attached; `md3_*` accessories from skins (helmets, backpacks) are listed but not attached.
- Shader effects are approximated. The viewer uses the first image stage, alpha test, blend or additive blending, and the `cull none` setting. tcMod scroll/turb, animMap, environment maps, multi-stage blends and deformVertexes are listed in the panel but not simulated.
- Normals are recomputed per frame, so stored MD3 normals are ignored and UV seams can look slightly harder than in game. LOD files (`_1`/`_2`) are separate list entries.
- `sp_z_menu_refresh.pk3` (the menu mod) and the loose Rend2 `scripts/*.mtr` files are excluded. The menu pack contains no models.

## Menu concepts (2026-12-01)

`concepts/index.html` (linked from the dashboard header) shows Sigil concepts for the screens the Sigil pack doesn't cover yet: mission load, mission stats, mission failed, notices, cutscene letterbox, notebook, clipboard, books, in-game help and the HUD. Each is shown next to the current look, with 16:9 and 4:3 views and implementation notes. Design only; see `concepts/PLAN.md`.

HUD lab (2026-12-01): `concepts/hud.html` has a deeper HUD redesign. It covers vitals and ammo with icons, 10 gameplay states, cursor hints in context, the reworked exit-distance bar and a 36-glyph SVG icon set (`concepts/hud-icons.js`), compared against real captures. See `concepts/PLAN.md`.
