import framebuf


def draw_scaled_text(fb, text, x, y, color, scale):
    """Draws text scaled up by a multiplier."""
    w = len(text) * 8
    h = 8
    # Create a tiny 1-bit framebuffer just for the text
    tiny_buf = bytearray(w * h // 8)
    tiny_fb = framebuf.FrameBuffer(tiny_buf, w, h, framebuf.MONO_VLSB)
    tiny_fb.text(text, 0, 0, 1)

    # Read the tiny pixels and draw scaled rectangles on the main framebuffer
    for iy in range(h):
        for ix in range(w):
            if tiny_fb.pixel(ix, iy):
                fb.fill_rect(x + ix * scale, y + iy * scale, scale, scale, color)
