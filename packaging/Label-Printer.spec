# -*- mode: python ; coding: utf-8 -*-
#
# PyInstaller recipe: src/label_printer -> dist/Label-Printer/Label-Printer.exe on
# Windows, dist/Label Printer.app on a Mac.
#
# Built by packaging/build.ps1 and build_mac.sh, or on its own from the
# repository root:
#   python -m PyInstaller packaging/Label-Printer.spec --noconfirm
#
# "onedir" rather than "onefile": onefile would unpack the whole app into a
# temp folder on every launch - slower, and more often flagged by antivirus
# programs.

import os
import re
import sys
from importlib import metadata

ROOT = os.path.abspath(os.path.join(SPECPATH, ".."))
SRC = os.path.join(ROOT, "src")
ICON = os.path.join(SRC, "label_printer", "assets", "label_printer.ico")
MAC_ICON = os.path.join(SPECPATH, "label_printer.icns")  # drawn by make_mac_icon.py
MANUAL = os.path.join(ROOT, "docs", "Label-Printer-Vejledning.pdf")
with open(os.path.join(SRC, "label_printer", "__init__.py"), encoding="utf-8") as file:
    VERSION = re.search(r'__version__ = "(.+)"', file.read()).group(1)

datas = []
hiddenimports = ["label_printer.web.app"]
EXCLUDES = [
    # Python's own windows, which Pillow can draw in; the app has none
    "tkinter",
    "_tkinter",
    # What else the computer it is built on may have
    "numpy",
    "scipy",
    "pandas",
    "matplotlib",
    "torch",
    "cv2",
    "IPython",
]

# The page in the window, its fonts and their licences
WEB = os.path.join("label_printer", "web", "static")
datas += [(os.path.join(SRC, WEB), WEB)]

# The icon and the labels' font, and the manual (see web.app.manual_path)
ASSETS = os.path.join("label_printer", "assets")
datas += [(os.path.join(SRC, ASSETS), ASSETS), (MANUAL, ".")]

# The licence texts of everything that is bundled (see THIRD_PARTY_NOTICES.md)
datas += [(os.path.join(ROOT, name), "licenses") for name in ("LICENSE", "THIRD_PARTY_NOTICES.md")]
for package_name in (
    "reportlab",
    "pypdfium2",
    "pillow",
    "charset-normalizer",
    "pywebview",
    "pythonnet",  # Windows only, like clr_loader
    "clr_loader",
    "bottle",
):
    try:
        files = metadata.files(package_name) or ()
    except metadata.PackageNotFoundError:
        continue
    for file in files:
        # In the package's metadata, where some have a whole folder of them
        if ".dist-info" in file.parts[0] and re.search(r"licen[cs]e|copying", str(file), re.IGNORECASE):
            folder = os.path.join("licenses", package_name, *file.parts[1:-1])
            datas.append((str(file.locate()), folder))

a = Analysis(
    [os.path.join(SPECPATH, "launcher.py")],
    pathex=[SRC],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=EXCLUDES,
    noarchive=False,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="Label-Printer",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,  # set True temporarily to see tracebacks from the frozen app
    icon=ICON,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="Label-Printer",
)

if sys.platform == "darwin":
    app = BUNDLE(
        coll,
        name="Label Printer.app",
        icon=MAC_ICON,
        bundle_identifier="dk.marcusolesen.label-printer",
        version=VERSION,
        info_plist={
            "CFBundleDisplayName": "Label Printer",
            "NSHumanReadableCopyright": "© 2026 Marcus Olesen",
            # The app is in Danish, so the Mac's own windows in it are too
            "CFBundleDevelopmentRegion": "da",
            "CFBundleLocalizations": ["da"],
            "NSHighResolutionCapable": True,
            # It has a dark look as well as a light one
            "NSRequiresAquaSystemAppearance": False,
        },
    )
