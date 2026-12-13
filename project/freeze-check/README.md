# Escape1 prison freeze

December 12, 2026 · [Run the prison check](../../game-sp/Check-Prison-Freeze.cmd) · [Normal single-player](../../game-sp/Start-SinglePlayer.cmd) · [Master plan](../visual-remaster-plan.md)

## Replay

Run **Check-Prison-Freeze.cmd** from game-sp. It goes straight to the opening cell with the installed art, using copies of the save and settings preserved from the incident. It skips the intro and briefing. Each run has a fresh profile under `project/crash-logs/prison-*/main`. Progress made here stays separate from the campaign. Only the automated smoke test takes screenshots.

Walk down the corridor, try the cell door and turn around. If the picture sticks, wait a few seconds, tap Escape once and note any audio or menu response. Leave the window open if practical. A normal quit or Alt+F4 can still preserve useful evidence. The alternate argument `--no-art` disables map surface packs for one run and retains the Classic light grid fix.

## Reading the evidence

The [original console log](../crash-logs/20261212-082953/rtcwconsole.log) ends at 8:29:53 AM with the SDL close event after Alt+F4. It contains no fatal error. Windows had no corresponding crash or hang event. The cause of the earlier freeze remains unknown.

- Open the newest run's `main/rtcwconsole.log`. The client writes unbuffered samples about four times per second, on state changes and at shutdown. Check `frame`, game time (`game`), server snapshot time (`snap`), input command number (`cmd`), pause, focus, input routing (`catcher`), Use, position and yaw. Times are milliseconds from engine startup. Pause with catcher 2 is expected in the journal.
- During a freeze, read `main/freeze-phase.txt` twice a second apart. It is a 64-byte memory-mapped file. A stationary frame number and stage across multiple reads identify the last point reached. A single sample often catches the normal frame limiter. Normal shutdown replaces the stage with `quit`.
- `TRACE slow` records intervals of at least 150 ms between stage markers when the loop resumes. Loading screens also draw frames, so check for slow intervals during actual play. Advancing frame counts indicate that engine calls returned. They cannot confirm what appeared on the monitor.

## Tests and rebuild

The installed game ran for 124 seconds on a copy of the incident save. A separate test placed the player at three prison doors and one explicitly locked door elsewhere on the map, then issued Use and a turn four times per position. Both windowed tests completed. The first timing sample after enabling the engine timer includes startup time and is excluded.

The diagnostic build also [walked from the cell](../crash-logs/prison-21204-7883/main/rtcwconsole.log) to a [corridor door](../crash-logs/prison-21204-7883/main/screenshots/door.jpg), attempted Use, [turned around](../crash-logs/prison-21204-7883/main/screenshots/turn.jpg), opened the journal and resumed. The log captured the input, pause and resumption. The live phase file advanced while running. This muted, windowed test uses timed commands and cannot reproduce every physical input or fullscreen condition. The original 13 profile files matched their pre-test hashes.

From the RTCW root, run `& .\project\freeze-check\Build.ps1` to rebuild and `.\game-sp\Check-Prison-Freeze.cmd --smoke` to repeat the walk. The probe installer checks each source insertion and works in `project/test-runtime/freeze-build`. Only the diagnostic executable and its SDL and OpenAL dependencies go into `project/freeze-check/bin`. The engine loads the installed game modules and renderer from game-sp. The launcher depends on the archived local save and configuration under `project/crash-logs/20261212-082953/repro`. Keep those files private.
