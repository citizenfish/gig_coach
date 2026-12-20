import config
from ui.components import draw_scaled_text


class WorkoutScreen:
    def __init__(self, display):
        self.display = display

    def render(self, count):
        # 1. Clear the screen
        self.display.fb.fill(config.BLACK)

        # 2. Draw the Header (Scale 2x)
        draw_scaled_text(self.display.fb, "STROKE COUNT", 24, 40, config.CYAN, 2)
        self.display.fb.hline(24, 60, 192, config.WHITE)

        # 3. Draw the Big Number (Scale 6x)
        # Center roughly based on digits
        x_offset = 120 - (len(str(count)) * 24)
        draw_scaled_text(self.display.fb, str(count), x_offset, 120, config.WHITE, 6)

        # 4. Push to display
        self.display.update()
