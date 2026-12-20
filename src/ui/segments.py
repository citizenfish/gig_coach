"""Large seven-segment digits and small text labels, drawn with rectangles.

Segment digits stay bold and legible at any size, unlike the scaled 8x8 font.
"""
import framebuf

# Segment bits: a=top, b=top right, c=bottom right, d=bottom,
# e=bottom left, f=top left, g=middle.
_A, _B, _C, _D, _E, _F, _G = 1, 2, 4, 8, 16, 32, 64
_SEGMENTS = {
    "0": _A | _B | _C | _D | _E | _F,
    "1": _B | _C,
    "2": _A | _B | _G | _E | _D,
    "3": _A | _B | _G | _C | _D,
    "4": _F | _G | _B | _C,
    "5": _A | _F | _G | _C | _D,
    "6": _A | _F | _G | _E | _C | _D,
    "7": _A | _B | _C,
    "8": _A | _B | _C | _D | _E | _F | _G,
    "9": _A | _B | _C | _D | _F | _G,
    "-": _G,
    " ": 0,
}


def draw_digit(fb, ch, x, y, w, h, t, color):
    bits = _SEGMENTS.get(ch, 0)
    mid = (h - t) // 2  # top of the middle segment
    if bits & _A:
        fb.fill_rect(x, y, w, t, color)
    if bits & _G:
        fb.fill_rect(x, y + mid, w, t, color)
    if bits & _D:
        fb.fill_rect(x, y + h - t, w, t, color)
    if bits & _F:
        fb.fill_rect(x, y, t, mid + t, color)
    if bits & _B:
        fb.fill_rect(x + w - t, y, t, mid + t, color)
    if bits & _E:
        fb.fill_rect(x, y + mid, t, h - mid, color)
    if bits & _C:
        fb.fill_rect(x + w - t, y + mid, t, h - mid, color)


def number_width(s, w, t, gap):
    """Pixel width of s drawn by draw_number. A colon is one stroke wide."""
    total = 0
    for ch in s:
        total += (t if ch == ":" else w) + gap
    return total - gap


def draw_number(fb, s, x, y, w, h, t, gap, color):
    """Draw digits, '-', ' ' and ':' left to right from x."""
    for ch in s:
        if ch == ":":
            fb.fill_rect(x, y + h // 3 - t // 2, t, t, color)
            fb.fill_rect(x, y + 2 * h // 3 - t // 2, t, t, color)
            x += t + gap
        else:
            draw_digit(fb, ch, x, y, w, h, t, color)
            x += w + gap


def draw_number_right(fb, s, right, y, w, h, t, gap, color):
    draw_number(fb, s, right - number_width(s, w, t, gap), y, w, h, t, gap, color)


def draw_text(fb, s, x, y, color, scale=2):
    """Built-in 8x8 font scaled up. For short labels only."""
    w = len(s) * 8
    tiny = framebuf.FrameBuffer(bytearray(w), w, 8, framebuf.MONO_VLSB)
    tiny.text(s, 0, 0, 1)
    for iy in range(8):
        for ix in range(w):
            if tiny.pixel(ix, iy):
                fb.fill_rect(x + ix * scale, y + iy * scale, scale, scale, color)


def text_width(s, scale=2):
    return len(s) * 8 * scale
