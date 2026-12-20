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


def classify_rog_sprite(colors):
    left = Counter()
    right = Counter()
    for index, color in enumerate(colors):
        y, x = divmod(index, WIDTH)
        if 7 <= y < 25:
            if 8 <= x < 26:
                left[color] += 1
            elif 43 <= x < 58:
                right[color] += 1
    # The ROG sprite shifts 37 pixels left. Its dark red center moves into
    # the left sample, and the exposed right sample becomes darker still.
    on = left[0xD00A2D] >= 100 and right[0x82001C] >= 100
    off = left[0x82001C] >= 100 and right[0x3F0411] >= 50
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


def visible_switch_state(buffer, target, *, classify=classify_switch, graphic=None):
    if target is None or api.getFocusObject().treeInterceptor is not buffer:
        return None
    import screenBitmap

    try:
        desktop = api.getDesktopObject()
        bounds = (graphic if graphic is not None else target).location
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
        return classify(bitmap_colors(image))
    except (AttributeError, COMError, OSError, RuntimeError, TypeError):
        return None


def find_switch_sprite(target):
    try:
        child = target.firstChild
        for _ in range(3):
            if child is None:
                break
            attributes = child.IA2Attributes
            if attributes.get("id") == "iphone_switch" and "iphone_switch" in attributes.get("class", "").split():
                return child
            child = child.firstChild
    except (AttributeError, COMError):
        pass
    return None


def classify_rog_device_checkbox(pixels, width, height):
    # This ROG control puts a square at the right edge of a wider click target.
    # The empty square has a gray left edge, while the checked one has a red tick.
    if not 12 <= height <= 30 or not 2.2 * height <= width <= 2.8 * height or len(pixels) != width * height:
        return None
    left = width - height
    square = [pixels[y * width + x] for y in range(height) for x in range(left, width)]
    if sum(color & 0xE0E0E0 == 0 for color in square) < len(square) * 0.6:
        return None

    def tick_color(color):
        blue, green, red = color & 0xFF, (color >> 8) & 0xFF, color >> 16
        return red >= 232 and 32 <= blue <= 88 and abs(green - blue) <= 3

    red = [(x, y) for y in range(height) for x in range(height)
           if tick_color(square[y * height + x])]
    radius = max(1, round(height / 10))
    on = (max(3, height * height // 50) <= len(red) <= height * height // 5
          and all(any(abs(x - tx * height / 16) <= radius and abs(y - ty * height / 16) <= radius
                      for x, y in red) for tx, ty in ((3, 8), (6, 11), (12, 5))))

    def gray(color):
        blue, green, red = color & 0xFF, (color >> 8) & 0xFF, color >> 16
        return 132 <= blue <= 172 and max(blue, green, red) - min(blue, green, red) <= 3

    empty_center = not any(square[y * height + x] & 0xE0E0E0 for y in range(2, height - 2)
                           for x in range(2, height - 2))
    off = empty_center and any(
        sum(gray(pixels[y * width + x]) for y in range(1, height - 1)) >= (height - 2) * 0.75
        for x in range(left - radius, left + radius + 1)
    )
    return on if on != off else None


def visible_vpn_device_state(buffer, target):
    if target is None or api.getFocusObject().treeInterceptor is not buffer:
        return None
    import screenBitmap

    try:
        child = target.firstChild
        styles = set(getattr(child, "IA2Attributes", {}).get("class", "").split())
        if "checkbox" in styles and len(styles.intersection({"on", "off"})) == 1:
            return "on" in styles
        bounds = target.location
        if not bounds or not (12 <= bounds.height <= 30 and 2.2 * bounds.height <= bounds.width <= 2.8 * bounds.height):
            return None
        desktop = api.getDesktopObject()
        y = bounds.top + bounds.height // 2
        left = bounds.left + bounds.height
        center = bounds.left + bounds.width - bounds.height // 2
        if not all(hits_switch(desktop, target, x, y) for x in (left, center)):
            return None
        pixels = bytes(screenBitmap.ScreenBitmap(bounds.width, bounds.height).captureImage(*tuple(bounds)))
        if api.getFocusObject().treeInterceptor is not buffer or not hits_switch(desktop, target, center, y):
            return None
        colors = [(r << 16) | (g << 8) | b for b, g, r in zip(pixels[0::4], pixels[1::4], pixels[2::4])]
        return classify_rog_device_checkbox(colors, bounds.width, bounds.height)
    except (AttributeError, COMError, OSError, RuntimeError, TypeError):
        return None
