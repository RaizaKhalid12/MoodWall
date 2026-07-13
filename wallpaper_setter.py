"""
MoodWall - wallpaper_setter.py
-------------------------------
Sets the Windows desktop wallpaper via the classic Win32
SystemParametersInfoW(SPI_SETDESKWALLPAPER, ...) call.

This module is Windows-only by design (this whole app targets
Windows 10/11), so we import ctypes.wintypes unconditionally.
"""

import ctypes
import os

SPI_SETDESKWALLPAPER = 0x0014
SPIF_UPDATEINIFILE = 0x01   # write the new value to the user profile
SPIF_SENDWININICHANGE = 0x02  # broadcast WM_SETTINGCHANGE so apps/Explorer notice


def set_wallpaper(image_path):
    """
    Set the Windows desktop wallpaper to the image at `image_path`.

    Windows' SystemParametersInfoW requires an ABSOLUTE path -- a relative
    path will silently fail or wallpaper nothing. We defensively re-resolve
    to an absolute path here regardless of what the caller passed in.

    Returns True on success, raises RuntimeError on failure.
    """
    abs_path = os.path.abspath(image_path)

    if not os.path.isfile(abs_path):
        raise FileNotFoundError(f"Wallpaper image not found: {abs_path}")

    # SystemParametersInfoW expects a null-terminated wide-character string
    # for the path (the 'W' suffix = the Unicode/wide variant of the API).
    result = ctypes.windll.user32.SystemParametersInfoW(
        SPI_SETDESKWALLPAPER,
        0,
        abs_path,
        SPIF_UPDATEINIFILE | SPIF_SENDWININICHANGE,
    )

    if not result:
        error_code = ctypes.GetLastError()
        raise RuntimeError(
            f"SystemParametersInfoW failed to set wallpaper "
            f"(Win32 error code {error_code}) for path: {abs_path}"
        )

    return True
