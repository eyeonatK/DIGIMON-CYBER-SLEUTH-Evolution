"""In-game overlay launcher.

Starts the Streamlit app on 127.0.0.1 and shows it in a small always-on-top
window (pywebview) using the compact layout (?overlay=1).

    python overlay.py                 # start the app and open the overlay
    python overlay.py --url http://127.0.0.1:8501   # use an app that is already running
    python overlay.py --help

Global hotkeys (Windows only, configurable with --hotkey-*):
    Ctrl+Shift+D        show / hide the overlay (showing it does not take focus from the game)
    Ctrl+Shift+Up/Down  more / less opaque
    Ctrl+Shift+T        click-through on/off (clicks go to the game underneath)

The game must run in windowed or borderless-windowed mode for any window to
appear on top of it; exclusive fullscreen covers every overlay window.
"""
import argparse
import atexit
import json
import math
import os
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.parse
import urllib.request

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
APP_PATH = os.path.join(BASE_DIR, "app.py")
SETTINGS_PATH = os.path.join(os.path.expanduser("~"), ".cybersleuth_overlay.json")
# Streamlit's output goes to a file: an unread pipe could fill up and freeze the app
LOG_PATH = os.path.join(tempfile.gettempdir(), "cybersleuth_overlay_streamlit.log")
WINDOW_TITLE = "Cyber Sleuth Overlay"
IS_WINDOWS = sys.platform == "win32"

DEFAULTS = {"width": 440, "height": 860, "x": None, "y": None, "opacity": 0.92}
OPACITY_MIN, OPACITY_MAX, OPACITY_STEP = 0.3, 1.0, 0.1
MIN_W, MIN_H = 320, 300  # smallest window size
MAX_COORD = 100_000  # saved numbers beyond this are treated as broken

# Virtual-key codes / modifiers for RegisterHotKey
MODS = {"ctrl": 0x0002, "shift": 0x0004, "alt": 0x0001, "win": 0x0008}
KEYS = {"up": 0x26, "down": 0x28, "left": 0x25, "right": 0x27, "pageup": 0x21, "pagedown": 0x22,
        "home": 0x24, "end": 0x23, "insert": 0x2D, "space": 0x20,
        **{f"f{i}": 0x6F + i for i in range(1, 13)},
        **{chr(c).lower(): c for c in range(ord("A"), ord("Z") + 1)},
        **{str(d): 0x30 + d for d in range(10)}}


# ---------------------------------------------------------------------------
# settings
# ---------------------------------------------------------------------------
def load_settings(path=SETTINGS_PATH):
    settings = dict(DEFAULTS)
    try:
        with open(path, "r", encoding="utf-8") as f:
            saved = json.load(f)
        if isinstance(saved, dict):
            for k in DEFAULTS:
                v = saved.get(k)
                # json reads Infinity / NaN / 1e400 as floats: accept only finite, sane numbers
                if (isinstance(v, (int, float)) and not isinstance(v, bool)
                        and math.isfinite(v) and abs(v) <= MAX_COORD):
                    settings[k] = int(v) if k != "opacity" else v
    except (OSError, ValueError):
        pass
    if settings["x"] is None or settings["y"] is None:  # a position needs both
        settings["x"] = settings["y"] = None
    settings["width"] = max(MIN_W, int(settings["width"]))
    settings["height"] = max(MIN_H, int(settings["height"]))
    settings["opacity"] = clamp_opacity(settings["opacity"])
    return settings


def save_settings(settings, path=SETTINGS_PATH):
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump({k: settings.get(k) for k in DEFAULTS}, f, indent=2)
    except OSError as e:
        print(f"[overlay] could not save settings: {e}")


def clamp_opacity(value):
    try:
        value = float(value)
    except (TypeError, ValueError):
        return DEFAULTS["opacity"]
    return round(min(OPACITY_MAX, max(OPACITY_MIN, value)), 2)


TASKBAR_ALLOWANCE = 80  # pywebview screens are whole monitors; leave room for a taskbar/dock and title bar


def fit_to_screens(settings, screens):
    """Return (x, y, width, height) that fit on one of screens [(sx, sy, sw, sh), ...].

    x/y None means "let the window system place it". A saved position whose top-left area is
    not on any screen (monitor unplugged) is dropped. The size is reduced to fit the screen.
    """
    x, y, w, h = settings.get("x"), settings.get("y"), int(settings["width"]), int(settings["height"])
    if x is None or y is None:
        x = y = None
    screens = [tuple(int(v) for v in sc) for sc in screens if sc and sc[2] > 0 and sc[3] > 0]
    if not screens:
        return x, y, w, h
    target = None
    if x is not None and y is not None:
        for sc in screens:
            sx, sy, sw, sh = sc
            if sx <= x + 40 < sx + sw and sy <= y + 10 < sy + sh:
                target = sc
                break
        if target is None:
            x = y = None
    sx, sy, sw, sh = target or screens[0]
    w = max(min(MIN_W, sw), min(w, sw))
    h = max(min(MIN_H, sh), min(h, sh - TASKBAR_ALLOWANCE))
    if x is not None:
        x = int(min(max(x, sx), sx + sw - w))
        y = int(min(max(y, sy), sy + sh - TASKBAR_ALLOWANCE - h))
        y = max(y, sy)
    return x, y, w, h


def split_url(url):
    """'http://h:1/app/?a=1' -> ('http://h:1/app', 'http://h:1/app/?a=1&overlay=1').
    Returns (server base for /_stcore/health, page URL with overlay=1). Raises ValueError."""
    parts = urllib.parse.urlsplit(str(url).strip())
    if parts.scheme not in ("http", "https") or not parts.netloc:
        raise ValueError(f"not an http(s) URL: {url!r}")
    path = parts.path.rstrip("/")
    base = urllib.parse.urlunsplit((parts.scheme, parts.netloc, path, "", ""))
    query = [(k, v) for k, v in urllib.parse.parse_qsl(parts.query, keep_blank_values=True) if k != "overlay"]
    query.append(("overlay", "1"))
    page = urllib.parse.urlunsplit((parts.scheme, parts.netloc, path + "/", urllib.parse.urlencode(query), ""))
    return base, page


def parse_hotkey(text):
    """'ctrl+shift+d' -> (modifier_flags, virtual_key). Raises ValueError if invalid."""
    parts = [p.strip().lower() for p in str(text).split("+") if p.strip()]
    if len(parts) < 2:
        raise ValueError(f"hotkey needs at least one modifier and a key: {text!r}")
    *mods, key = parts
    if key not in KEYS or any(m not in MODS for m in mods) or len(set(mods)) != len(mods):
        raise ValueError(f"unknown hotkey: {text!r}")
    flags = 0
    for m in mods:
        flags |= MODS[m]
    return flags, KEYS[key]


# ---------------------------------------------------------------------------
# Streamlit server
# ---------------------------------------------------------------------------
def free_port():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def start_streamlit(port, log_path=LOG_PATH):
    cmd = [sys.executable, "-m", "streamlit", "run", APP_PATH,
           "--server.address", "127.0.0.1", "--server.port", str(port),
           "--server.headless", "true", "--browser.gatherUsageStats", "false"]
    flags = 0x08000000 if IS_WINDOWS else 0  # CREATE_NO_WINDOW: no extra console window
    log = open(log_path, "w", encoding="utf-8", errors="replace")
    try:
        proc = subprocess.Popen(cmd, cwd=BASE_DIR, creationflags=flags, stdout=log, stderr=subprocess.STDOUT)
    except Exception:
        log.close()
        raise
    proc.log_file = log
    return proc


def read_log_tail(path=LOG_PATH, limit=2000):
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            return f.read()[-limit:]
    except OSError:
        return ""


def wait_for_server(base_url, proc=None, timeout=90):
    deadline = time.time() + timeout
    while time.time() < deadline:
        if proc is not None and proc.poll() is not None:
            raise RuntimeError(f"Streamlit exited with code {proc.returncode}. Log ({LOG_PATH}):\n{read_log_tail()}")
        try:
            with urllib.request.urlopen(base_url + "/_stcore/health", timeout=2) as r:
                if r.status == 200:
                    return
        except OSError:
            pass
        time.sleep(0.3)
    raise RuntimeError(f"Streamlit did not answer at {base_url} within {timeout}s")


def stop_process(proc):
    if proc is None:
        return
    if proc.poll() is None:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
    log = getattr(proc, "log_file", None)
    if log and not log.closed:
        log.close()


# ---------------------------------------------------------------------------
# Win32: opacity, click-through, show/hide without focus, global hotkeys
# ---------------------------------------------------------------------------
class Win32Overlay:
    GWL_EXSTYLE = -20
    WS_EX_LAYERED = 0x00080000
    WS_EX_TRANSPARENT = 0x00000020
    LWA_ALPHA = 0x2
    SW_HIDE, SW_SHOWNOACTIVATE = 0, 4
    WM_HOTKEY, WM_QUIT = 0x0312, 0x0012

    def __init__(self, opacity):
        import ctypes
        from ctypes import wintypes
        self.ctypes, self.wintypes = ctypes, wintypes
        self.user32 = ctypes.WinDLL("user32", use_last_error=True)
        self.user32.GetWindowLongW.restype = ctypes.c_long
        self.user32.SetWindowLongW.restype = ctypes.c_long
        self.user32.SetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_long]
        self.user32.GetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int]
        self.user32.SetLayeredWindowAttributes.argtypes = [wintypes.HWND, wintypes.COLORREF, wintypes.BYTE, wintypes.DWORD]
        self.hwnd = None
        self.opacity = opacity
        self.click_through = False
        self.visible = True
        self._hotkey_thread_id = None

    # -- window lookup -----------------------------------------------------
    def find_window(self, timeout=15):
        """Top-level visible window of this process with our title."""
        ctypes, wintypes, user32 = self.ctypes, self.wintypes, self.user32
        pid = os.getpid()
        found = []

        @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
        def cb(hwnd, _):
            owner = wintypes.DWORD()
            user32.GetWindowThreadProcessId(hwnd, ctypes.byref(owner))
            if owner.value == pid and user32.IsWindowVisible(hwnd):
                buf = ctypes.create_unicode_buffer(256)
                user32.GetWindowTextW(hwnd, buf, 256)
                if buf.value == WINDOW_TITLE:
                    found.append(hwnd)
            return True

        deadline = time.time() + timeout
        while time.time() < deadline and not found:
            user32.EnumWindows(cb, 0)
            if not found:
                time.sleep(0.2)
        self.hwnd = found[0] if found else None
        return self.hwnd

    # -- styles ------------------------------------------------------------
    def _apply(self):
        if not self.hwnd:
            return
        style = self.user32.GetWindowLongW(self.hwnd, self.GWL_EXSTYLE) | self.WS_EX_LAYERED
        if self.click_through:
            style |= self.WS_EX_TRANSPARENT
        else:
            style &= ~self.WS_EX_TRANSPARENT
        self.user32.SetWindowLongW(self.hwnd, self.GWL_EXSTYLE, style)
        self.user32.SetLayeredWindowAttributes(self.hwnd, 0, int(round(self.opacity * 255)), self.LWA_ALPHA)

    def set_opacity(self, value):
        self.opacity = clamp_opacity(value)
        self._apply()

    def toggle_click_through(self):
        self.click_through = not self.click_through
        self._apply()

    def toggle_visible(self):
        if not self.hwnd:
            return
        self.visible = not self.visible
        self.user32.ShowWindow(self.hwnd, self.SW_SHOWNOACTIVATE if self.visible else self.SW_HIDE)

    def is_minimized_or_maximized(self):
        """True when the window's current size/position is not its normal one (do not save it)."""
        if not self.hwnd:
            return False
        return bool(self.user32.IsIconic(self.hwnd) or self.user32.IsZoomed(self.hwnd))

    # -- hotkeys -----------------------------------------------------------
    def run_hotkeys(self, bindings):
        """bindings: {(mods, vk): callback}. Blocks; run in a thread."""
        ctypes, wintypes, user32 = self.ctypes, self.wintypes, self.user32
        self._hotkey_thread_id = ctypes.windll.kernel32.GetCurrentThreadId()
        MOD_NOREPEAT = 0x4000
        ids = {}
        for i, ((mods, vk), (name, fn)) in enumerate(bindings.items(), start=1):
            if user32.RegisterHotKey(None, i, mods | MOD_NOREPEAT, vk):
                ids[i] = fn
            else:
                print(f"[overlay] hotkey {name} is already used by another program; skipped")
        msg = wintypes.MSG()
        while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            if msg.message == self.WM_HOTKEY and msg.wParam in ids:
                try:
                    ids[msg.wParam]()
                except Exception as e:  # keep the hotkey loop alive
                    print(f"[overlay] hotkey action failed: {e}")
        for i in ids:
            user32.UnregisterHotKey(None, i)

    def stop_hotkeys(self):
        if self._hotkey_thread_id:
            self.user32.PostThreadMessageW(self._hotkey_thread_id, self.WM_QUIT, 0, 0)


# ---------------------------------------------------------------------------
def build_parser():
    p = argparse.ArgumentParser(description="Digimon Cyber Sleuth helper as an always-on-top overlay window.")
    p.add_argument("--url", help="use an already running app at this URL instead of starting one")
    p.add_argument("--port", type=int, default=0, help="port for the app it starts (default: a free port)")
    p.add_argument("--width", type=int, help="window width in pixels")
    p.add_argument("--height", type=int, help="window height in pixels")
    p.add_argument("--opacity", type=float, help=f"window opacity {OPACITY_MIN}-{OPACITY_MAX} (Windows)")
    p.add_argument("--no-on-top", action="store_true", help="do not keep the window above other windows")
    p.add_argument("--no-hotkeys", action="store_true", help="do not register global hotkeys")
    p.add_argument("--hotkey-toggle", default="ctrl+shift+d")
    p.add_argument("--hotkey-more-opaque", default="ctrl+shift+up")
    p.add_argument("--hotkey-less-opaque", default="ctrl+shift+down")
    p.add_argument("--hotkey-click-through", default="ctrl+shift+t")
    p.add_argument("--reset", action="store_true", help="forget the saved window position, size and opacity")
    p.add_argument("--settings", default=SETTINGS_PATH, help=f"settings file (default: {SETTINGS_PATH})")
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    if not 0 <= args.port <= 65535:
        sys.exit(f"[overlay] --port must be 0-65535 (0 = pick a free port), got {args.port}")

    try:
        import webview
    except ImportError:
        sys.exit("pywebview is not installed. Run: pip install -r requirements-overlay.txt")

    hotkeys = {}
    if IS_WINDOWS and not args.no_hotkeys:
        try:
            for name in ("toggle", "more_opaque", "less_opaque", "click_through"):
                hotkeys[name] = parse_hotkey(getattr(args, f"hotkey_{name}"))
        except ValueError as e:
            sys.exit(f"[overlay] {e}")
        if len(set(hotkeys.values())) != len(hotkeys):
            sys.exit("[overlay] two hotkeys are the same")

    settings = dict(DEFAULTS) if args.reset else load_settings(args.settings)
    if args.width:
        settings["width"] = max(MIN_W, args.width)
    if args.height:
        settings["height"] = max(MIN_H, args.height)
    if args.opacity is not None:
        settings["opacity"] = clamp_opacity(args.opacity)

    proc = None
    if args.url:
        try:
            base_url, page_url = split_url(args.url)
        except ValueError as e:
            sys.exit(f"[overlay] {e}")
    else:
        port = args.port or free_port()
        base_url, page_url = split_url(f"http://127.0.0.1:{port}")
        print(f"[overlay] starting app at {base_url} (log: {LOG_PATH}) ...")
        proc = start_streamlit(port)
        atexit.register(stop_process, proc)
    try:
        wait_for_server(base_url, proc)
    except RuntimeError as e:
        stop_process(proc)
        sys.exit(f"[overlay] {e}")

    win32 = Win32Overlay(settings["opacity"]) if IS_WINDOWS else None
    try:
        screens = [(sc.x, sc.y, sc.width, sc.height) for sc in webview.screens]
    except Exception:  # screen info is not available on every backend
        screens = []
    x, y, width, height = fit_to_screens(settings, screens)

    window = webview.create_window(
        WINDOW_TITLE, url=page_url,
        width=width, height=height, x=x, y=y,
        on_top=not args.no_on_top, min_size=(MIN_W, MIN_H), background_color="#030712",
    )

    def on_closing():
        # A minimized window reports a caption-bar size at -32000: keep the last normal geometry
        if not (win32 and win32.is_minimized_or_maximized()):
            try:
                settings.update(width=window.width, height=window.height, x=window.x, y=window.y)
            except Exception:
                pass
        if win32:
            settings["opacity"] = win32.opacity
            win32.stop_hotkeys()
        save_settings(settings, args.settings)

    window.events.closing += on_closing

    def after_start():
        if not win32:
            return
        if not win32.find_window():
            print("[overlay] window handle not found; opacity and hotkeys are off")
            return
        win32.set_opacity(settings["opacity"])
        if hotkeys:
            bindings = {
                hotkeys["toggle"]: ("toggle", win32.toggle_visible),
                hotkeys["more_opaque"]: ("more_opaque", lambda: win32.set_opacity(win32.opacity + OPACITY_STEP)),
                hotkeys["less_opaque"]: ("less_opaque", lambda: win32.set_opacity(win32.opacity - OPACITY_STEP)),
                hotkeys["click_through"]: ("click_through", win32.toggle_click_through),
            }
            threading.Thread(target=win32.run_hotkeys, args=(bindings,), daemon=True).start()
            print("[overlay] hotkeys: " + ", ".join(
                f"{getattr(args, 'hotkey_' + n)} = {n}" for n in hotkeys))

    try:
        webview.start(after_start)
    finally:
        stop_process(proc)


if __name__ == "__main__":
    main()
