# -*- coding: utf-8 -*-
"""牛马计算器 —— 桌面版启动器。

界面是一份自包含 HTML，通过本地固定端口的轻量服务交给 WebView2 渲染。
数据保存在 WebView2 的持久化配置目录里（按 origin 存 localStorage），
所以关掉再开，月薪、工时、支出记录都还在。

外壳额外负责：窗口置顶、关闭后收到托盘常驻、记住窗口位置大小、
备份/恢复/账单 CSV 的文件读写。
"""

import json
import os
import sys
import threading
import http.server
import traceback

APP_NAME = "牛马计算器"
APP_ID = "NiumaCalc"
MUTEX_NAME = "Local\\NiumaCalc_SingleInstance"
PORTS = range(8765, 8820)
_hold = []

MAIN_WINDOW = None
WIN_STATE = {"x": None, "y": None, "w": 1020, "h": 760, "top": False}
STATE_LOCK = threading.Lock()
TRAY = {"icon": None, "ready": False, "quitting": False}


def data_dir():
    root = os.path.join(os.environ.get("LOCALAPPDATA", os.path.expanduser("~")), APP_ID)
    try:
        os.makedirs(root, exist_ok=True)
    except Exception:
        pass
    return root


def base_dir():
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        return meipass
    return os.path.dirname(os.path.abspath(__file__))


def icon_path():
    for name in (os.path.join("ui", "app.ico"), os.path.join("assets", "app.ico")):
        p = os.path.join(base_dir(), name)
        if os.path.exists(p):
            return p
    return None


def read_ui():
    names = (
        os.path.join("ui", "app.html"),
        os.path.join("ui", "app_ui.html"),
        os.path.join("ui", "牛马计算器.html"),
        "app_ui.html",
        "牛马计算器.html",
    )
    for name in names:
        path = os.path.join(base_dir(), name)
        if os.path.exists(path):
            with open(path, "rb") as fh:
                return fh.read()
    raise RuntimeError("找不到界面文件")


# ---------------------------------------------------------------- 窗口状态

def state_path():
    return os.path.join(data_dir(), "window.json")


def load_state():
    try:
        with open(state_path(), "r", encoding="utf-8") as fh:
            obj = json.load(fh)
        if isinstance(obj, dict):
            for k in ("x", "y", "w", "h"):
                if obj.get(k) is not None:
                    WIN_STATE[k] = int(obj[k])
            WIN_STATE["top"] = bool(obj.get("top"))
    except Exception:
        pass


def save_state():
    try:
        with STATE_LOCK:
            tmp = state_path() + ".tmp"
            with open(tmp, "w", encoding="utf-8") as fh:
                json.dump(WIN_STATE, fh)
            os.replace(tmp, state_path())
    except Exception:
        pass


def clamp_state():
    """窗口位置落到屏幕外时拉回来，避免下次打开看不见。"""
    try:
        import ctypes
        user32 = ctypes.windll.user32
        sw = user32.GetSystemMetrics(0)
        sh = user32.GetSystemMetrics(1)
        w = min(max(int(WIN_STATE["w"]), 380), sw)
        h = min(max(int(WIN_STATE["h"]), 560), sh)
        WIN_STATE["w"], WIN_STATE["h"] = w, h
        if WIN_STATE["x"] is None or WIN_STATE["y"] is None:
            return None
        x, y = int(WIN_STATE["x"]), int(WIN_STATE["y"])
        x = min(max(x, -w + 120), sw - 120)
        y = min(max(y, 0), sh - 80)
        WIN_STATE["x"], WIN_STATE["y"] = x, y
        return x, y
    except Exception:
        return None


def apply_top():
    """把置顶状态同步到真实窗口。"""
    if not MAIN_WINDOW:
        return False
    try:
        MAIN_WINDOW.on_top = bool(WIN_STATE["top"])
        return True
    except Exception:
        try:
            import ctypes
            hwnd = ctypes.c_void_p(int(MAIN_WINDOW.native.Handle.ToInt64()))
            user32 = ctypes.windll.user32
            insert_after = -1 if WIN_STATE["top"] else -2
            user32.SetWindowPos(hwnd, insert_after, 0, 0, 0, 0, 0x0001 | 0x0002)
            return True
        except Exception:
            return False


def ftype(kind):
    """pywebview 6 用 FileDialog 枚举，旧版用整数常量。"""
    try:
        import webview
        return int(getattr(webview.FileDialog, kind))
    except Exception:
        return {"SAVE": 30, "OPEN": 10}.get(kind, 10)


# ---------------------------------------------------------------- 文件桥

class Api(object):
    def pin(self, on):
        WIN_STATE["top"] = bool(on)
        save_state()
        return apply_top()

    def backup(self, text):
        try:
            import webview
            import time
            default = "牛马计算器备份-%s.json" % time.strftime("%Y%m%d")
            path = MAIN_WINDOW.create_file_dialog(
                ftype("SAVE"), save_filename=default,
                file_types=("JSON 文件 (*.json)", "所有文件 (*.*)"),
            )
            if not path:
                return ""
            if isinstance(path, (list, tuple)):
                path = path[0]
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(text)
            return path
        except Exception:
            return ""

    def import_backup(self):
        try:
            import webview
            path = MAIN_WINDOW.create_file_dialog(
                ftype("OPEN"), allow_multiple=False,
                file_types=("JSON 文件 (*.json)", "所有文件 (*.*)"),
            )
            if not path:
                return ""
            if isinstance(path, (list, tuple)):
                path = path[0]
            with open(path, "r", encoding="utf-8-sig") as fh:
                return fh.read()
        except Exception:
            return ""

    def saveCsv(self, text, name):
        try:
            import webview
            path = MAIN_WINDOW.create_file_dialog(
                ftype("SAVE"), save_filename=name or "牛马计算器.csv",
                file_types=("CSV 文件 (*.csv)", "所有文件 (*.*)"),
            )
            if not path:
                return ""
            if isinstance(path, (list, tuple)):
                path = path[0]
            with open(path, "w", encoding="utf-8-sig", newline="") as fh:
                fh.write(text)
            return path
        except Exception:
            return ""

    def openFolder(self):
        try:
            path = os.path.join(data_dir(), "webview")
            if not os.path.isdir(path):
                path = data_dir()
            os.startfile(path)
            return path
        except Exception:
            return ""

    def show(self):
        try:
            MAIN_WINDOW.show()
            MAIN_WINDOW.restore()
            return True
        except Exception:
            return False


# ---------------------------------------------------------------- 托盘

def build_tray():
    try:
        import pystray
        from PIL import Image
    except Exception:
        return None

    img = None
    ip = icon_path()
    if ip:
        try:
            img = Image.open(ip)
            img = img.convert("RGBA")
            img = img.resize((64, 64), Image.LANCZOS)
        except Exception:
            img = None
    if img is None:
        img = Image.new("RGBA", (64, 64), (15, 20, 23, 255))

    def on_show(icon, item):
        try:
            if MAIN_WINDOW:
                MAIN_WINDOW.show()
                MAIN_WINDOW.restore()
                apply_top()
        except Exception:
            pass

    def on_top(icon, item):
        WIN_STATE["top"] = not WIN_STATE["top"]
        save_state()
        apply_top()

    def on_quit(icon, item):
        TRAY["quitting"] = True
        try:
            icon.stop()
        except Exception:
            pass
        try:
            if MAIN_WINDOW:
                MAIN_WINDOW.destroy()
        except Exception:
            os._exit(0)

    menu = pystray.Menu(
        pystray.MenuItem("打开牛马计算器", on_show, default=True),
        pystray.MenuItem("窗口置顶", on_top, checked=lambda item: WIN_STATE["top"]),
        pystray.MenuItem("退出", on_quit),
    )
    icon = pystray.Icon("NiumaCalc", img, APP_NAME, menu)
    TRAY["icon"] = icon
    TRAY["ready"] = True
    return icon


def start_tray():
    icon = build_tray()
    if icon is None:
        return

    def run():
        try:
            icon.run()
        except Exception:
            TRAY["ready"] = False

    threading.Thread(target=run, daemon=True).start()


# ---------------------------------------------------------------- 服务

class Handler(http.server.BaseHTTPRequestHandler):
    body = b""

    def do_GET(self):
        try:
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(self.body)))
            self.send_header("Cache-Control", "no-store, max-age=0")
            self.end_headers()
            self.wfile.write(self.body)
        except Exception:
            pass

    def do_HEAD(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(self.body)))
        self.end_headers()

    def log_message(self, *args):
        pass


def start_server(body):
    for port in PORTS:
        try:
            srv = http.server.ThreadingHTTPServer(("127.0.0.1", port), Handler)
        except OSError:
            continue
        Handler.body = body
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        return port
    raise RuntimeError("本地端口都被占用了")


def focus_existing():
    try:
        import ctypes
        user32 = ctypes.windll.user32
        hwnd = user32.FindWindowW(None, APP_NAME)
        if hwnd:
            user32.ShowWindow(hwnd, 9)
            user32.SetForegroundWindow(hwnd)
    except Exception:
        pass


def take_instance_lock():
    """返回 False 表示已经有一个实例在跑。"""
    try:
        import ctypes
        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        handle = k32.CreateMutexW(None, True, MUTEX_NAME)
        _hold.append(handle)
        return ctypes.get_last_error() != 183  # ERROR_ALREADY_EXISTS
    except Exception:
        return True


def fail(msg):
    try:
        with open(os.path.join(data_dir(), "error.log"), "a", encoding="utf-8") as fh:
            fh.write(msg + "\n")
    except Exception:
        pass
    try:
        import ctypes
        ctypes.windll.user32.MessageBoxW(0, msg, APP_NAME, 0x10)
    except Exception:
        pass


def main():
    global MAIN_WINDOW

    try:
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass

    if not take_instance_lock():
        focus_existing()
        return

    import webview

    body = read_ui()
    port = start_server(body)
    url = "http://127.0.0.1:%d/%s" % (port, os.environ.get("NIUMA_HASH", ""))

    storage = os.path.join(data_dir(), "webview")
    try:
        os.makedirs(storage, exist_ok=True)
    except Exception:
        storage = None

    load_state()
    pos = clamp_state()
    api = Api()

    window = webview.create_window(
        APP_NAME,
        url,
        width=WIN_STATE["w"],
        height=WIN_STATE["h"],
        x=pos[0] if pos else None,
        y=pos[1] if pos else None,
        min_size=(380, 560),
        background_color="#0F1417",
        text_select=True,
        on_top=WIN_STATE["top"],
        js_api=api,
    )
    MAIN_WINDOW = window

    def remember():
        try:
            WIN_STATE["w"] = int(window.width)
            WIN_STATE["h"] = int(window.height)
            WIN_STATE["x"] = int(window.x)
            WIN_STATE["y"] = int(window.y)
            save_state()
        except Exception:
            pass

    def on_closing():
        remember()
        if TRAY["ready"] and not TRAY["quitting"]:
            try:
                window.hide()
                return False  # 不退出，缩到托盘
            except Exception:
                return True
        return True

    def on_loaded():
        apply_top()

    try:
        window.events.moved += lambda: remember()
        window.events.resized += lambda: remember()
        window.events.closing += on_closing
        window.events.loaded += on_loaded
    except Exception:
        pass

    start_tray()

    webview.start(private_mode=False, storage_path=storage, icon=icon_path())
    TRAY["quitting"] = True
    try:
        if TRAY["icon"]:
            TRAY["icon"].stop()
    except Exception:
        pass
    remember()


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception:
        fail("牛马计算器启动失败：\n\n" + traceback.format_exc())
        sys.exit(1)
