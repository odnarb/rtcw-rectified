"""Prepare fixed Escape1 comparison views for a new, isolated ioRTCW SP profile.

From RTCW, run python project/escape1-art/qa_views.py project/test-profile/escape1-baseline
Launch ioWolfSP.x64.exe with fs_homepath set to the printed absolute directory and
+spmap save/hud_check.svg +exec qa-views.cfg. Match resolution, renderer and gamma
between runs. Use a different profile name for each run to keep both sets of JPEGs.
With --motion and +set logfile 1, rtcwconsole.log includes frame timings during
the moving camera pass. The engine's "all" value measures work in milliseconds
excluding the frame limiter. Discard the first row after com_speeds turns on.
"""

import argparse
from pathlib import Path
import shutil
from zipfile import ZipFile, ZIP_DEFLATED


PROJECT = Path(__file__).resolve().parents[1]
TEST_ROOT = PROJECT / "test-profile"
SAVE = TEST_ROOT / "sigil-hud/main/save/hud_check.svg"

# Camera origin and look-at target in Escape1 BSP coordinates. Origins follow
# info_player_start and walkable map markers, raised to approximate eye level.
VIEWS = {
    "01_cell": ((1808, 1600, -727), (1725, 1460, -742)),  # lintel, stone and door
    "02_corner": ((1660, 1570, -732), (1825, 1670, -758)),  # masonry, floor and skull
    "03_threshold": ((1746, 1414, -728), (1535, 1354, -721)),  # doorway reveals and floor
    "04_corridor": ((1534, 1290, -732), (1550, 665, -708)),  # repetition down the cells
    "05_lower": ((332, 510, -511), (94, 427, -521)),  # foreground stone and metal fixtures
    "06_steps": ((-1270, 1110, -12), (-1258, 616, -6)),  # timbered storeroom from the landing
    "07_gallery": ((-1800, 725, 187), (-2480, 760, 229)),  # carpet and chandeliers
    "08_quarters": ((-3422, 666, 185), (-3830, 558, 190)),  # closed door and stone surround
    "09_roof": ((-166, 1082, 737), (12, 172, 693)),  # tower, paving and near parapet
    "13_cell_door": ((1542, 1120, -719), (1458, 1152, -719)),
    "14_piers": ((1524, 1175, -722), (1555, 1004, -680)),
    "15_corridor_floor": ((1535, 1064, -740), (1535, 955, -784)),
    "16_keystone": ((-2512, 736, 245), (-2640, 736, 289)),
    "17_gallery_art": ((-2000, 789, 240), (-2000, 896, 250)),
    "18_stonework": ((-3696, 672, 194), (-3660, 554, 138)),
    "19_shutter": ((-1216, 986, 26), (-1152, 976, 48)),
    "20_switchboard": ((68, 510, -506), (6, 512, -521)),
    "21_warning": ((65, 469, -506), (6, 470, -514)),
    "22_supply": ((-214, 124, -334), (-274, 171, -366)),
    "23_controls": ((342, -40, 512), (338, -95, 498)),
    "24_type": ((269, -33, 504), (279, -57, 492)),
    "25_desk": ((309, -25, 515), (278, -57, 492)),
    "26_skull": ((1823, 1662, -768), (1843, 1682, -778)),
    "27_wall": ((1810, 1644, -739), (1816, 1691, -736)),
    "28_cell": ((1772, 1602, -735), (1820, 1686, -762)),
    "29_handle": ((37, 482, -510), (6, 491, -517)),
    "30_crate": ((-244, 132, -335), (-274, 171, -369)),
    "31_stores": ((-1358, 742, -14), (-1452, 708, -48)),
    "32_hallskull": ((1504, 1252, -775), (1520, 1235, -789)),
    "33_bones": ((342, 307, -512), (326, 282, -520)),
    "34_detail": ((1850, 1664, -773), (1844, 1682, -777)),
    "35_desk_side": ((261, -30, 501), (285, -61, 494)),
    "36_meters": ((-936, 547, -315), (-988, 578, -331)),
    "37_mic": ((310, -46, 501), (328, -76, 495)),
    "38_iron": ((1836, 1665, -737), (1816, 1693, -739)),
    "39_keys": ((276, -44, 502), (278, -54, 491)),
    "40_chart": ((160, 543, -502), (185, 585, -505)),
    "41_lockers": ((-578, 502, -322), (-578, 412, -330)),
    "42_uniform": ((1774, 1521, -744), (1743, 1515, -778)),
    "43_cell_bones": ((1685, 1641, -756), (1651, 1678, -769)),
    "44_crateface": ((-204, 83, -351), (-222, 113, -371)),
    "45_portrait": ((-2510, 1094, 235), (-2510, 1028, 249)),
    "46_woodwork": ((-2643, 1600, 202), (-2571, 1677, 218)),
    "47_curtain": ((158, 176, -468), (95, 128, -449)),
}


def camera(origin, target):
    parts = ["cameraPathDef {", "time 30"]
    for role, name, xyz in (("camera", "position", origin), ("target", "focus", target)):
        parts.extend([f"{role}_Fixed {{", "time 30000", "type 0", f"name {name}",
                      "baseVelocity 0", "pos ( %d %d %d )" % xyz, "}"])
    parts.extend(["event { type 4 param focus time 0 }",
                  "fov { fov 84 startFOV 84 endFOV 84 time 0 }", "}"])
    return "\n".join(parts) + "\n"


def motion_camera():
    # The door spans x=1712..1776 at y=1444..1472. Cross near x=1745.
    # Both travel and aim use native interpolated positions over five seconds.
    parts = ["cameraPathDef {", "time 5"]
    for role, name, start, end in (
        ("camera", "position", (1790, 1620, -727), (1729, 1396, -727)),
        ("target", "focus", (1829, 1374, -714), (1535, 1340, -734)),
    ):
        parts.extend([f"{role}_Interpolated {{", "time 5000", "type 1", f"name {name}",
                      "baseVelocity 0", "startPos ( %d %d %d )" % start,
                      "endPos ( %d %d %d )" % end, "}"])
    parts.extend(["event { type 4 param focus time 0 }",
                  "fov { fov 84 startFOV 84 endFOV 84 time 0 }", "}"])
    return "\n".join(parts) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile", type=Path)
    parser.add_argument("--views", nargs="+", choices=VIEWS, default=list(VIEWS))
    parser.add_argument("--motion", action="store_true",
                        help="Append a five-second cell-to-hall move, three screenshots and a timing sample.")
    args = parser.parse_args()
    profile = args.profile.resolve()
    if TEST_ROOT.resolve() not in profile.parents or profile.exists():
        parser.error("Choose a new directory inside project/test-profile.")
    if not SAVE.is_file():
        parser.error(f"Missing isolated Escape1 test save at {SAVE}")
    base = profile / "main"
    (base / "save").mkdir(parents=True)
    shutil.copy2(SAVE, base / "save/hud_check.svg")
    commands = ["wait 250", "set cg_draw2D 0", "set cg_drawGun 0", "set con_notifytime 0",
                "set cg_drawFPS 0", "set cg_viewsize 100", "fade 0 0 0 0 0"]
    with ZipFile(base / "sp_zz_escape1_views.pk3", "x", ZIP_DEFLATED) as pack:
        for name in dict.fromkeys(args.views):
            pack.writestr(f"cameras/qa_{name}.camera", camera(*VIEWS[name]))
            commands.extend([f"camera qa_{name}", "set cg_letterbox 0", "wait 24",
                             f"screenshotJPEG {name}", "wait 5"])
        if args.motion:
            pack.writestr("cameras/qa_cell_walk.camera", motion_camera())
            # Com_Frame executes the command buffer twice. At 50 fps each
            # wait unit is about 10 ms. Keep JPEG readbacks out of the sample.
            commands.extend([
                "set com_maxfps 50", "set com_maxfpsUnfocused 50", "set com_maxfpsMinimized 50",
                "wait 12", "camera qa_cell_walk", "set cg_letterbox 0",
                "wait 50", "screenshotJPEG 10_motion_cell",
                "wait 25", "echo QA_TIMING_BEGIN", "set com_speeds 1",
                "wait 150", "set com_speeds 0", "echo QA_TIMING_END",
                "wait 25", "screenshotJPEG 11_motion_door",
                "wait 195", "screenshotJPEG 12_motion_hall", "wait 45",
            ])
    commands.append("quit")
    (base / "qa-views.cfg").write_text("\n".join(commands) + "\n", encoding="ascii")
    print(profile)


if __name__ == "__main__":
    main()
