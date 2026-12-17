"""Observe Windows process names only. No handles to game processes."""
import ctypes as ct
from ctypes import wintypes as w
import sys

GAME_NAMES = {"valorant-win64-shipping.exe", "valorant.exe"}


class ProcessEntry(ct.Structure):
    _fields_ = [("size", w.DWORD), ("usage", w.DWORD), ("pid", w.DWORD),
                ("heap", ct.c_size_t), ("module", w.DWORD), ("threads", w.DWORD),
                ("parent", w.DWORD), ("priority", w.LONG), ("flags", w.DWORD),
                ("name", w.WCHAR * 260)]


def game_running():
    if sys.platform != "win32":
        return False
    kernel = ct.WinDLL("kernel32", use_last_error=True)
    snapshot = kernel.CreateToolhelp32Snapshot
    snapshot.argtypes = [w.DWORD, w.DWORD]
    snapshot.restype = w.HANDLE
    first, more = kernel.Process32FirstW, kernel.Process32NextW
    first.argtypes = more.argtypes = [w.HANDLE, ct.POINTER(ProcessEntry)]
    kernel.CloseHandle.argtypes = [w.HANDLE]
    handle = snapshot(2, 0)  # TH32CS_SNAPPROCESS
    if handle == w.HANDLE(-1).value:
        raise ct.WinError(ct.get_last_error())
    try:
        entry = ProcessEntry(ct.sizeof(ProcessEntry))
        found = first(handle, ct.byref(entry))
        while found:
            if entry.name.casefold() in GAME_NAMES:
                return True
            found = more(handle, ct.byref(entry))
        if ct.get_last_error() != 18:  # ERROR_NO_MORE_FILES
            raise ct.WinError(ct.get_last_error())
        return False
    finally:
        kernel.CloseHandle(handle)
