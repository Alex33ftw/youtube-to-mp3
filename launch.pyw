"""Open Tape Deck in the default Windows browser, starting the server if needed."""
import ctypes
from http.client import HTTPConnection, HTTPException
from pathlib import Path
import os
import subprocess
import sys
import time


ROOT = Path(__file__).resolve().parent
PORT = 8765


def is_running():
    connection = HTTPConnection("127.0.0.1", PORT, timeout=1)
    try:
        connection.request("GET", "/")
        response = connection.getresponse()
        if response.status != 200 or b"<title>Tape Deck" not in response.read(4096):
            raise RuntimeError(f"Another app is using port {PORT}. Close it and open Tape Deck again.")
        return True
    except (OSError, HTTPException):
        return False
    finally:
        connection.close()


def open_app():
    if not is_running():
        server = subprocess.Popen(
            [sys.executable, str(ROOT / "app.py")], cwd=ROOT,
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
        for _ in range(80):
            time.sleep(0.25)
            if is_running():
                break
            if server.poll() is not None:
                raise RuntimeError("Tape Deck could not start. Run the Windows setup in the README to check the installation.")
        else:
            raise RuntimeError("Tape Deck took too long to start. Open the shortcut again in a moment.")
    os.startfile(f"http://127.0.0.1:{PORT}/")


if __name__ == "__main__":
    # Keep rapid double-clicks from launching competing servers on the same port.
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateMutexW.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_wchar_p]
    kernel.CreateMutexW.restype = ctypes.c_void_p
    mutex = kernel.CreateMutexW(None, False, "Local\\TapeDeckLauncher-8765")
    if mutex and ctypes.get_last_error() == 183:  # ERROR_ALREADY_EXISTS
        sys.exit(0)
    try:
        open_app()
    except (RuntimeError, OSError) as error:
        ctypes.windll.user32.MessageBoxW(None, str(error), "Tape Deck", 0x10)
