# Main-menu text readability update

Updated November 30, 2026. The six main-menu option labels now use real Cormorant Garamond SemiBold 600 rather than Regular 400, and text scale 0.32 rather than 0.27 (18.5% larger). The option rectangles, baselines, stock actions, selector geometry and mouse-input code remain unchanged.

The package still has 31 files. Only ui/main.menu and fonts/refresh/serif.ttf changed. The font was instantiated from the existing Google Fonts variable source under its bundled SIL Open Font License. No binary rebuild was required.

The identical staged pack was visually inspected in isolated engine captures at 2560 x 1440 and 1024 x 768. Labels fit without clipping and the selection marker remains aligned. Package CRC passed. Installed package bytes match the tested pack. The native UI DLL and user's wolfconfig.cfg remained byte-identical. No manual click-through was performed; action and interaction rectangle bytes are preserved.

Use Restore-PreviousMenu.ps1 with the game closed to restore the immediately preceding menu package and UI DLL. The source remains available for future builds. The broader Save/Load redesign remains a separate dashboard concept.
