"""Reserve only the configured Alt chords while Arena has focus."""
import ctypes
from ctypes import wintypes

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QWidget

from shortcuts import KEYS

WM_HOTKEY = 0x0312
MOD_ALT = 1
MOD_NOREPEAT = 0x4000
BASE_ID = 0x4900

user32 = ctypes.WinDLL('user32', use_last_error=True)
user32.RegisterHotKey.argtypes = (wintypes.HWND, ctypes.c_int, wintypes.UINT, wintypes.UINT)
user32.UnregisterHotKey.argtypes = (wintypes.HWND, ctypes.c_int)


class ArenaHotkeys(QWidget):
    """A hidden native window receives WM_HOTKEY without taking focus."""
    activated = Signal(int)

    def __init__(self):
        super().__init__()
        self.bound = {}
        self.requested = ()
        self.hwnd = int(self.winId())

    def configure(self, keys):
        if keys == self.requested:
            return
        self.clear()
        self.requested = keys
        for index, key in enumerate(keys):
            token = BASE_ID + index
            if user32.RegisterHotKey(self.hwnd, token, MOD_ALT | MOD_NOREPEAT, KEYS[key]):
                self.bound[token] = KEYS[key]

    def clear(self):
        for token in self.bound:
            user32.UnregisterHotKey(self.hwnd, token)
        self.bound.clear()
        self.requested = ()

    def nativeEvent(self, event_type, message):
        msg = wintypes.MSG.from_address(int(message))
        if msg.message == WM_HOTKEY and msg.wParam in self.bound:
            if msg.lParam == (self.bound[msg.wParam] << 16) | MOD_ALT:
                self.activated.emit(msg.wParam - BASE_ID)
            return True, 0
        return False, 0
