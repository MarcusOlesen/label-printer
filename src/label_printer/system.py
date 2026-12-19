"""What differs between Windows and the Mac - everything else is the same code.

(Linux works too, for development: it takes the Mac's way of doing things.)
"""

import contextlib
import os
import subprocess
import sys
from pathlib import Path

IS_WINDOWS = sys.platform == "win32"
IS_MAC = sys.platform == "darwin"


def is_dark() -> bool:
    """Whether the computer is set to a dark look. If that can't be told, yes:
    the look the app had before it followed the computer."""
    if IS_MAC:
        from . import mac

        return mac.is_dark()
    if IS_WINDOWS:
        import winreg

        path = r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"
        with contextlib.suppress(OSError), winreg.OpenKey(winreg.HKEY_CURRENT_USER, path) as key:
            return not winreg.QueryValueEx(key, "AppsUseLightTheme")[0]
    return True


def work_area() -> tuple[int, int] | None:
    """The main screen without the taskbar, or the Mac's menu bar and Dock, in
    the units windows are sized in: on a laptop set to 150 % there is room for
    1280 x 672, not 1920 x 1008. None if it can't be told."""
    with contextlib.suppress(Exception):
        if IS_MAC:
            from AppKit import NSScreen

            size = NSScreen.mainScreen().visibleFrame().size
            return int(size.width), int(size.height)
        if IS_WINDOWS:
            import ctypes
            from ctypes import wintypes

            SPI_GETWORKAREA = 48
            area = wintypes.RECT()
            if ctypes.windll.user32.SystemParametersInfoW(SPI_GETWORKAREA, 0, ctypes.byref(area), 0):
                # 96, and the area already divided, as long as the program
                # hasn't said that it scales by itself
                scale = ctypes.windll.user32.GetDpiForSystem() / 96
                return int((area.right - area.left) / scale), int((area.bottom - area.top) / scale)
    return None


def show_appearance(window, appearance: str) -> None:
    """Give a pywebview window's frame - on a Mac, everything the system draws
    for the app - the look of the setting "appearance"; "system" follows the
    computer again."""
    if IS_MAC:
        from AppKit import NSAppearance, NSApplication
        from PyObjCTools import AppHelper

        name = {"dark": "NSAppearanceNameDarkAqua", "light": "NSAppearanceNameAqua"}.get(appearance)
        look = NSAppearance.appearanceNamed_(name) if name else None
        AppHelper.callAfter(NSApplication.sharedApplication().setAppearance_, look)
    elif IS_WINDOWS:
        # pywebview asks this each time the computer's look changes
        form = window.native
        form.is_dark_theme = lambda: is_dark() if appearance == "system" else appearance == "dark"
        form.update_title_bar_theme()


def open_file(path: Path) -> None:
    """Open a file in the program the user has chosen for it. Raises OSError
    if that isn't possible."""
    if IS_WINDOWS:
        os.startfile(path)
        return
    result = subprocess.run(["open" if IS_MAC else "xdg-open", str(path)], capture_output=True, text=True)
    if result.returncode:
        raise OSError(result.stderr.strip() or f"could not open {path}")


def show_in_folder(path: Path) -> None:
    """Show a file where it is, in Explorer or Finder."""
    if IS_WINDOWS:
        subprocess.Popen(f'explorer /select,"{path}"')
    elif IS_MAC:
        subprocess.run(["open", "-R", str(path)])
    else:
        open_file(path.parent)


def data_dir() -> Path:
    """The folder for the user's settings. It survives updates."""
    appdata = os.environ.get("APPDATA")
    if appdata:
        return Path(appdata) / "LabelPrinter"
    if IS_MAC:
        return Path.home() / "Library" / "Application Support" / "Label Printer"
    return Path.home() / ".config" / "label-printer"


def clipboard_text() -> str:
    """The text that was copied last, or "" if it isn't text."""
    if IS_WINDOWS:
        return _windows_clipboard_text()
    command = ["pbpaste"] if IS_MAC else ["xclip", "-selection", "clipboard", "-o"]
    environment = {**os.environ, "LC_ALL": "en_US.UTF-8"}  # or pbpaste loses æ, ø and å
    result = subprocess.run(command, capture_output=True, env=environment)
    return result.stdout.decode("utf-8", errors="replace")


def _windows_clipboard_text() -> str:
    import ctypes
    import time
    from ctypes import wintypes

    CF_UNICODETEXT = 13
    user32, kernel32 = ctypes.WinDLL("user32"), ctypes.WinDLL("kernel32")
    user32.OpenClipboard.argtypes = [wintypes.HWND]
    user32.GetClipboardData.argtypes = [wintypes.UINT]
    user32.GetClipboardData.restype = wintypes.HANDLE
    kernel32.GlobalLock.argtypes = kernel32.GlobalUnlock.argtypes = [wintypes.HGLOBAL]
    kernel32.GlobalLock.restype = wintypes.LPVOID
    for _ in range(10):  # another program may be using it just now
        if user32.OpenClipboard(None):
            break
        time.sleep(0.03)
    else:
        raise OSError("the clipboard is in use by another program")
    try:
        handle = user32.GetClipboardData(CF_UNICODETEXT)
        memory = kernel32.GlobalLock(handle) if handle else None
        if not memory:
            return ""
        try:
            return ctypes.wstring_at(memory)
        finally:
            kernel32.GlobalUnlock(handle)
    finally:
        user32.CloseClipboard()
