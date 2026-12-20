import network

import config


def start():
    """Switch on the unit's own Wi-Fi network. Returns its address."""
    ap = network.WLAN(network.AP_IF)
    ap.active(True)
    if config.WIFI_PASSWORD:
        ap.config(essid=config.WIFI_NAME, password=config.WIFI_PASSWORD, authmode=network.AUTH_WPA2_PSK)
    else:
        ap.config(essid=config.WIFI_NAME, authmode=network.AUTH_OPEN)
    return ap.ifconfig()[0]


def stop():
    network.WLAN(network.AP_IF).active(False)
