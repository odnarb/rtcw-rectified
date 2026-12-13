# Sigil Split implementation — 2026-12-01

Direction: project/design-concepts/claude-2026-12-01/codex-handoff. Supersedes Listening Post/Courtyard submenu styling. Winged emblem, supplied blurred courtyard, two drifting mist layers, warm gold selection bands, Source Sans 3 Medium/SemiBold/Bold; no wordmark or selector triangle.

Implemented main, inline quit, difficulty, save/load and confirmations, settings, credits roll, live-game pause, leave/restart, and utility dialogs. Original settings and all 78 credit records retained. Canonical assets: project/menu-assets/current/sigil. Editable package: project/menu-refresh/source. Native code: iortcw-master/SP/code/ui and main/ui/menudef.h.

Approved fallbacks: settings use section pages (MORE/PREVIOUS) rather than scrolling; explicit Apply and restart confirmation rather than apply-on-exit. Driver info is a Graphics page, Defaults remains accessible, Mods is reachable through Options. Help text is generic where retail controls provide no descriptive help. Optional sheen/radial glow omitted. Front-end Load uses the supplied background; pause/save/load in-game retain the live scene. Credits use role above name as Claude specifies, superseding the earlier side-by-side preference.

Renderer fix: code/renderer/tr_image.c now allocates resampling scratch arrays for the actual output width. The supplied 2560-wide background exceeded the classic renderer's old 1024-entry stack arrays and crashed; artwork bytes are preserved. Deploy the classic renderer DLL together with the UI and pack.

Validation: production build passes; 50-entry ZIP CRC passes. Compiled harness: 125880 assertions for layout stability and resampling bounds, including 800x600 through 3840x2160. Native isolated-profile input tests cover save creation, overwrite, delete, reload, key capture/clear, Escape routing, and video/audio Apply restarts. Captures at 1920x1080, 1024x768, 2560x1440 and direct-layout 800x600. These are automated engine-handler checks, not a claim of manual playtesting or exact pixel equivalence across every state. Test-only command bridge is excluded from production. Normal profile is checked byte-for-byte. Existing retail shader warnings remain; no new menu parse errors accepted.

Rebuild: run Build-MenuRefresh.ps1 while game is closed. Rollback: Restore-PreviousMenu.ps1 restores the exact pre-Sigil pack, UI, classic renderer, menu source, engine changes and helpers after verifying backup hashes. Canonical/history assets remain preserved. Deployment hashes are in deployment.json.

TODO: better gameplay screenshots for save points; more descriptive setting-specific help; optional animated sheen. Final game is left closed.

## HUD, exit text, menu speed and shared profile repair (2026-12-01)

The three private menu faces exhausted the renderer's six-font cache. Its capacity check also incorrectly ran before cached-font lookup. This prevented cgame from retrieving its retail fonts: ammo, grenade counts and exit stats became invisible. Both classic and Rend2 now support 16 cached faces and always perform cache lookup before rejecting a new registration. Verified with a copied test_before_exit save: 32/259 ammo, 8 grenades, and the actual Mission Stats panel are visible; no font-capacity warnings with either renderer.

Menu sensitivity is now 0.35 (65% slower), including the archived value in the user's active profile. Gameplay sensitivity and all other config bytes are unchanged. This needs the user's subjective feel check.

Windows direct-EXE launch checks for rtcw-portable-profile.txt beside the executable and uses its adjacent profile directory. Explicit fs_homepath and custom com_homepath overrides remain supported. The installed marker makes EXE and CMD share game-sp/profile, including saved video settings and saves. Documents/RTCW contained only settings, no saves, and remains untouched. Tests from a different working directory verified the portable default and an explicit alternate profile; both saw the copied saves. All three real save files remain byte-identical.

Rebuild helper now deploys EXE, UI, and both renderer DLLs together. Restore-PreviousMenu.ps1 targets the exact pre-repair backup, preserves saves and current preferences, and disables the portable marker. Original pre-Sigil rollback is preserved in that backup.
