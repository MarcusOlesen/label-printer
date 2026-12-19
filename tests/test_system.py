"""What differs between Windows and the Mac (system.py)."""

import os
import subprocess

import pytest

from label_printer import system


# It would replace what the person running the tests has copied
@pytest.mark.skipif(not os.environ.get("CI"), reason="changes the clipboard: only on GitHub")
def test_clipboard_with_danish_letters():
    text = "1234\tVika spisebordsstol, egetræ | Ø90\t\n1235\tBlå stol\t"
    if system.IS_WINDOWS:
        command = ["powershell", "-NoProfile", "-c", "Set-Clipboard -Value $env:COPIED"]
        subprocess.run(command, env={**os.environ, "COPIED": text}, check=True)
    else:
        environment = {**os.environ, "LC_ALL": "en_US.UTF-8"}
        subprocess.run(["pbcopy"], input=text.encode(), env=environment, check=True)
    assert system.clipboard_text().replace("\r\n", "\n").rstrip("\n") == text


def test_work_area_and_look_can_be_asked():
    area = system.work_area()
    assert area is None or min(area) > 0
    assert system.is_dark() in (True, False)
