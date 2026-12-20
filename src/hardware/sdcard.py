import os

import machine
from machine import Pin

import config

MOUNT_POINT = "/sd"
_card = None


def mount():
    """Mount the card at /sd. Returns True on success, False if there is no
    usable card."""
    global _card
    if _card is not None:
        return True
    Pin(config.PIN_SD_D3, Pin.OUT, value=1)
    card = None
    try:
        card = machine.SDCard(
            slot=1, width=1, sck=config.PIN_SD_CLK, cmd=config.PIN_SD_CMD, data=(config.PIN_SD_D0,), freq=20_000_000
        )
        os.mount(card, MOUNT_POINT)
    except OSError:
        if card is not None:
            card.deinit()
        return False
    _card = card
    return True


def unmount():
    global _card
    if _card is None:
        return
    try:
        os.umount(MOUNT_POINT)
    except OSError:
        pass
    _card.deinit()
    _card = None


def free_mb():
    s = os.statvfs(MOUNT_POINT)
    return s[0] * s[3] // (1024 * 1024)
