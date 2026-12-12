"""启动打点与高分屏 DPI 感知。

用法：在 cmd 里 `set EPICBOOT_TS=1` 后启动程序，查看 %TEMP%\\epicboot.txt。
"""

from __future__ import annotations

import os
import time


def boot_mark(tag: str) -> None:
    if not os.environ.get("EPICBOOT_TS"):
        return
    try:
        path = os.path.join(os.environ.get("TEMP", "."), "epicboot.txt")
        with open(path, "a", encoding="utf-8") as f:
            f.write(f"{time.perf_counter():.3f} {tag}\n")
    except OSError:
        pass


def enable_dpi_awareness() -> float:
    """声明 DPI 感知，返回系统缩放比例（1.0 = 100%）。

    必须在创建任何 Tk 窗口之前调用，避免高分屏下字体发虚。
    """
    if os.name != "nt":
        return 1.0
    try:
        import ctypes

        try:
            # Per-Monitor V2 (Win10 1703+)
            ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
        except Exception:
            try:
                # Per-Monitor (Win8.1+)
                ctypes.windll.shcore.SetProcessDpiAwareness(2)
            except Exception:
                try:
                    # System DPI Aware (Win7/8)
                    ctypes.windll.user32.SetProcessDPIAware()
                except Exception:
                    pass

        hdc = ctypes.windll.user32.GetDC(0)
        try:
            dpi = ctypes.windll.gdi32.GetDeviceCaps(hdc, 88)  # LOGPIXELSX
        finally:
            ctypes.windll.user32.ReleaseDC(0, hdc)
        return max(1.0, dpi / 96.0) if dpi else 1.0
    except Exception:
        return 1.0
