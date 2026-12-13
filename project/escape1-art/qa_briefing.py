"""Hold the regular loading layout in the ready slot for a test-only screenshot."""
from pathlib import Path
import sys
from zipfile import ZipFile


def prepare(profile):
    project = Path(__file__).resolve().parents[1]
    if (project / "test-profile").resolve() not in profile.parents:
        raise ValueError("Use an isolated test profile")
    menu = (project / "menu-refresh/source/ui/briefing.menu").read_text(encoding="ascii")
    for before, after in (
        ('name "briefing"', 'name "pregame"'),
        ("fullScreen MENU_FALSE", "fullScreen MENU_TRUE"),
        ("visible MENU_FALSE", "visible MENU_TRUE"),
    ):
        if menu.count(before) != 1:
            raise ValueError("Check the current briefing layout")
        menu = menu.replace(before, after)
    with ZipFile(profile / "main/sp_zz_loading_test.pk3", "x") as pack:
        pack.writestr("ui/pregame.menu", menu)


if __name__ == "__main__":
    prepare(Path(sys.argv[1]).resolve())
