from collections import Counter
import api
from comtypes import COMError


VPN_SERVER_PATH = "/Advanced_VPNServer_Content.asp"
VPN_SWITCH_CLASS = "svr_item_switch_container"
WIDTH = 64
HEIGHT = 32


def classify_switch(colors):
    counts = Counter(colors)
    # ASUSWRT default and TUF use a solid track. ROG uses a colored outline and thumb.
    on = (
        counts[0x248DFF] >= 80
        or counts[0xFFAA00] >= 80
        or (counts[0xFF3535] >= 24 and counts[0x000000] >= 55)
    )
    off = counts[0x7F8FA4] >= 80 or (counts[0x666666] >= 24 and counts[0x0B0B0B] >= 55)
    return on if on != off else None


def bitmap_colors(image):
    # ScreenBitmap returns the Windows 32-bit BGRX pixel buffer.
    pixels = bytes(image)
    if len(pixels) != WIDTH * HEIGHT * 4:
        return ()
    return ((red << 16) | (green << 8) | blue
            for blue, green, red in zip(pixels[0::4], pixels[1::4], pixels[2::4]))


def hits_switch(desktop, target, x, y):
    current = desktop.objectFromPoint(x, y)
    for _ in range(8):
        if current is None:
            return False
        if current == target:
            return True
        current = current.parent
    return False


def visible_switch_state(buffer, target):
    if target is None or api.getFocusObject().treeInterceptor is not buffer:
        return None
    import screenBitmap

    try:
        desktop = api.getDesktopObject()
        bounds = target.location
        if not bounds or not (18 <= bounds.width <= 260 and 12 <= bounds.height <= 260):
            return None
        y = bounds.top + bounds.height // 2
        # Sample only the switch column under the current browser document.
        edges = (bounds.left + bounds.width // 4, bounds.left + bounds.width * 3 // 4)
        if not all(hits_switch(desktop, target, x, y) for x in edges):
            return None
        top = bounds.top + bounds.height // 5
        height = bounds.height - 2 * (bounds.height // 5)
        image = screenBitmap.ScreenBitmap(WIDTH, HEIGHT).captureImage(bounds.left, top, bounds.width, height)
        if api.getFocusObject().treeInterceptor is not buffer or not hits_switch(desktop, target, bounds.left + bounds.width // 2, y):
            return None
        return classify_switch(bitmap_colors(image))
    except (AttributeError, COMError, OSError, RuntimeError, TypeError):
        return None
