from __future__ import annotations

import ctypes
import os
from ctypes import wintypes

from wx_pay_notify.utils.logger import get_logger

logger = get_logger(__name__)

CF_HDROP = 15
GMEM_MOVEABLE = 0x0002
GMEM_ZEROINIT = 0x0040


class POINT(ctypes.Structure):
    _fields_ = [("x", wintypes.LONG), ("y", wintypes.LONG)]


class DROPFILES(ctypes.Structure):
    _fields_ = [
        ("pFiles", wintypes.DWORD),
        ("pt", POINT),
        ("fNC", wintypes.BOOL),
        ("fWide", wintypes.BOOL),
    ]


def copy_files_to_clipboard(file_paths: list[str]) -> bool:
    valid_paths = [os.path.abspath(path) for path in file_paths if os.path.exists(path)]
    if not valid_paths:
        logger.warning("no valid files for clipboard")
        return False

    file_data = ("\0".join(valid_paths) + "\0").encode("utf-16le")
    kernel32 = ctypes.windll.kernel32
    user32 = ctypes.windll.user32

    kernel32.GlobalAlloc.argtypes = [wintypes.UINT, ctypes.c_size_t]
    kernel32.GlobalAlloc.restype = wintypes.HGLOBAL
    kernel32.GlobalLock.argtypes = [wintypes.HGLOBAL]
    kernel32.GlobalLock.restype = ctypes.c_void_p
    kernel32.GlobalUnlock.argtypes = [wintypes.HGLOBAL]
    kernel32.GlobalUnlock.restype = wintypes.BOOL
    user32.OpenClipboard.argtypes = [wintypes.HWND]
    user32.OpenClipboard.restype = wintypes.BOOL
    user32.EmptyClipboard.restype = wintypes.BOOL
    user32.SetClipboardData.argtypes = [wintypes.UINT, wintypes.HANDLE]
    user32.SetClipboardData.restype = wintypes.HANDLE
    user32.CloseClipboard.restype = wintypes.BOOL

    dropfiles_size = ctypes.sizeof(DROPFILES)
    hglobal = kernel32.GlobalAlloc(GMEM_MOVEABLE | GMEM_ZEROINIT, dropfiles_size + len(file_data))
    if not hglobal:
        return False

    locked_mem = kernel32.GlobalLock(hglobal)
    if not locked_mem:
        return False

    df = DROPFILES()
    df.pFiles = dropfiles_size
    df.fWide = True
    ctypes.memmove(locked_mem, ctypes.byref(df), dropfiles_size)
    ctypes.memmove(locked_mem + dropfiles_size, file_data, len(file_data))
    kernel32.GlobalUnlock(hglobal)

    if not user32.OpenClipboard(None):
        return False

    try:
        user32.EmptyClipboard()
        return bool(user32.SetClipboardData(CF_HDROP, hglobal))
    finally:
        user32.CloseClipboard()
