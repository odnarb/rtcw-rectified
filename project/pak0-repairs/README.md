# pak0 repairs

Four entries in retail `pak0.pk3` are damaged in the source pack (found 2026-12-01; see `../TODO.md`). Retail packs are never modified; repairs live outside them.

## boss2_b1.rcd: fixed and installed (2026-12-01)

The pak's `maps/boss2_b1.rcd` (bot route cache) has an intact header, so botlib accepts it and then crashes reading the damaged data (signal 11 right after `AAS initialized`, reproduced twice).

The route cache is generated data. If botlib rejects it, the engine rebuilds it from the map's AAS files and writes it to the profile's `main/maps/`, which takes priority over `pak0`. Test on 2026-12-01 in `../test-profile/castle-check`:

1. Wrote a 33-byte dummy `main/maps/boss2_b1.rcd`.
2. `+spdevmap boss2`: `is not a route cache dump`, then `AAS_CreateAllRoutingCache`, then `route cache written to maps/boss2_b1.rcd` (869,996 bytes; the damaged original is 874,677).
3. The level ran: AI spawned, `rockandroll`, autosave written, music started, no errors, no crash after more than 25 s. Not played through.

The regenerated file is `boss2_b1.rcd` here, SHA256 `EFED6D0E5D5E7FFFAC4B20FFD9F337C6BAD240B37B6E75DA70F9C56E5C3A9035`.

**Installed** at `game-sp/profile/main/maps/boss2_b1.rcd` (the folder was new; nothing was overwritten). Install check: a fresh profile containing only an identical copy loaded boss2 using the file as-is (no rebuild, hash unchanged after the run), reached `rockandroll` and did not crash. The real profile was not launched, so its saves were not touched. To undo, delete that file. Alternatively, package it as `maps/boss2_b1.rcd` in a separate override pack.

## Source check: wolfplat_1.iso (2026-12-01)

`RTCW/wolfplat_1.iso` is Platinum edition disc 1 (ISO dated 2003-09-24, 572 files). Read with 7-Zip, without mounting.

- `Setup/Data/Main/` contains only `sp_pak1`–`sp_pak4`. All four are byte-identical to the installed packs (SHA256 in `../single-player-assets.json`).
- There is **no RTCW `pak0.pk3`** on this disc. It is presumably on disc 2 (`wolfplat_2.iso`), which was not found locally. The `ET/etmain/pak0.pk3` on the disc belongs to Enemy Territory and does not contain these maps.

## rtcw-binary-install (checked 2026-12-01, not run)

`RTCW/rtcw-binary-install/` is the third-party "Return.to.Castle.Wolfenstein.REPACK-KaOs" (ReMiX) package, not a retail installer:

- `Install.exe`: 6,464,744 bytes, unsigned Inno Setup 5.5.0, SHA256 `8608575A9A3A4C3E6E37C96EF55697C0FC6C2DF8F444EF90E68CB794C479F0D0`.
- `KaOs01.bin`: 470,983,464 bytes, FreeArc archive, SHA256 `CBDF7B14A34126DAD30B6E70356DF4C3A6753D7EBD3E6D57DD602D19A0D63734`.

Microsoft Defender custom scan (signatures 1.463.556.0, real-time protection on) found no threats. Defender cannot look inside the FreeArc archive, and the Inno installer script is compressed. The files the installer would write, and what it does when run, were therefore not inspected. It is not a verified source for the pak0 repair. Its pak0 would only be trustworthy if its `sp_pak*` matched the retail hashes and its `maps/castle.bsp` passed CRC checks.

## Fixed: sp_pak0_repair.pk3 installed (2026-12-01)

Clean source: `RTCW/rtcw-binary-install/game-files/Main/pak0.pk3` (a GOG-layout install the user supplied).

- Same size as the retail pak0, SHA256 `1DFCFC3187BA09FE32CD8A7921A09CD15DD789816186C89B11E5E0D954C55E6C`.
- All 4,458 entries decompress and pass CRC. Every entry is identical to the damaged pak0 except the four damaged ones.
- For those four, the CRCs recorded in the damaged pak's own directory match this copy's data, so this is the original retail content.
- Its `sp_pak1`–`sp_pak4` are identical to the installed copies (and to Platinum disc 1).
- The pack contains no code (`.dll`/`.qvm`/`.exe`). Only data was copied; nothing from that folder was run.
- Microsoft Defender has since been turned off: AVG is now the active antivirus, and it has no command-line scanner. AVG's real-time protection did not object while the pack was read.

Overwriting the retail `pak0.pk3` was declined (it replaces a retail file). The fix is a separate override pack instead:

- `clean-entries/maps/` holds the four clean files: `castle.bsp`, `castle_b0.aas`, `boss1_b0.aas`, `boss2_b1.rcd`.
- `sp_pak0_repair.pk3` (3,541,833 bytes, SHA256 `9FBEA432944EAE322AD78354E31D508B5EB513ED6D842E03AA94A78D37A54410`) contains those four files, with CRCs equal to retail. It sorts after `pak0.pk3`, so it wins.
- It is installed at `game-sp/main/sp_pak0_repair.pk3` (a new file). Every retail pack is unchanged.
- Tested with fresh test profiles (`../test-profile/pak0-repair-check`, `pak0-installed-check`), using `+spdevmap`. `castle`, `boss1` and `boss2` all load their clean AAS, start (`rockandroll`) and run without errors or crashes. No route-cache rebuild was needed. The levels were not played through.
- Rollback: delete `game-sp/main/sp_pak0_repair.pk3`.
- `game-sp/profile/main/maps/boss2_b1.rcd` (the regenerated workaround above) is still installed. It overrides the clean retail one with an equivalent cache; deleting it is optional and returns to the exact retail route data.
