"""Pin assignments and shared constants for the Waveshare ESP32-S3-Touch-LCD-2.8.

GPIO 33-37 belong to the octal PSRAM and must never be assigned.
"""

# --- Display (ST7789, SPI) ---
PIN_TFT_MOSI = 45
PIN_TFT_SCLK = 40
PIN_TFT_CS = 42
PIN_TFT_DC = 41
PIN_TFT_RST = 39
PIN_TFT_BL = 5
SCREEN_W = 240
SCREEN_H = 320

# --- Power ---
PIN_PWR_KEY = 6  # low while pressed
PIN_PWR_LATCH = 7  # hold high to stay on under battery power
PIN_BAT_ADC = 8  # battery voltage through a 200K/100K divider

# --- SD card (SDMMC, one data line) ---
PIN_SD_CLK = 14
PIN_SD_CMD = 17
PIN_SD_D0 = 16
PIN_SD_D3 = 21  # held high

# --- Buttons (both low while pressed) ---
PIN_BTN_START = PIN_PWR_KEY  # short press: start/stop. Hold: power off
PIN_BTN_NEXT = 0  # the board's BOOT button: choose session

# --- Sessions ---
COUNTDOWN_S = 10
SPLIT_M = 500  # beep every this many metres

# --- Speed and stroke rate ---
SIMULATE = False  # True: invent speed and rate, for trying sessions indoors
GPS_STALE_MS = 3000  # no valid speed for this long: no GPS
GPS_MIN_SPEED = 0.3  # m/s; below this a GPS reports jitter, not movement
PACE_STROKES = 3  # pace is averaged over this many strokes
PACE_WINDOW_MS = 3000  # ...or over this long when the stroke rate is unknown
STROKE_MIN_G = 0.03  # surges smaller than this are not strokes
STROKE_MAX_SPM = 60

SPLASH_MS = 2500  # how long the start-up picture stays up

# --- Phone review over Wi-Fi ---
WIFI_NAME = "GigCoach"
WIFI_PASSWORD = "pilotgig"  # at least 8 characters, or "" for an open network

# --- Logging ---
LOG_ROOT = "/sd/gig"
IMU_READ_MS = 200  # how often the accelerometer buffer is emptied
LOG_FLUSH_MS = 2000  # at most this much data is lost if power is cut

# --- Audio (PCM5101, I2S) ---
PIN_I2S_BCK = 48
PIN_I2S_LRCK = 38
PIN_I2S_DIN = 47

# --- GPS (UART) ---
PIN_GPS_RX = 18
PIN_GPS_TX = 15

# --- IMU (QMI8658, I2C) ---
PIN_I2C_SDA = 11
PIN_I2C_SCL = 10

# --- Main screen colour thresholds ---
# Pace in seconds per 500 m: green when faster than PACE_AMBER_S, amber when
# slower than PACE_AMBER_S, red when slower than PACE_RED_S.
PACE_AMBER_S = 180  # 3:00
PACE_RED_S = 240  # 4:00
# Stroke rate against a session target: within this many strokes per minute
# of the target counts as on target (green); below is red, above is amber.
RATE_TARGET_TOLERANCE = 1


def rgb(r, g, b):
    """RGB888 to the byte-swapped RGB565 the framebuffer needs.

    framebuf stores RGB565 little-endian but the panel reads the high byte
    first, so colours are swapped here once rather than on every update.
    """
    c = ((r & 0xF8) << 8) | ((g & 0xFC) << 3) | (b >> 3)
    return ((c & 0xFF) << 8) | (c >> 8)


BLACK = rgb(0, 0, 0)
WHITE = rgb(255, 255, 255)
GREY = rgb(140, 140, 140)
RED = rgb(255, 40, 40)
GREEN = rgb(0, 230, 0)
YELLOW = rgb(255, 230, 0)
AMBER = rgb(255, 140, 0)
CYAN = rgb(0, 220, 255)
