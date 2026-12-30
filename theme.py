"""Token desain dan gaya ttk untuk antarmuka desktop ATM ROOT IDN."""

import tkinter as tk
from tkinter import ttk

# Palet: kertas hangat, hijau pinus, aksen amber.
INK = "#12211D"
PINE = "#0D4A3F"
PINE_DEEP = "#0A3A31"
PINE_HOVER = "#176354"
PINE_SOFT = "#14584B"
MINT = "#D9EDE3"
MINT_SOFT = "#EDF6F1"
PAPER = "#F4F1EA"
CARD = "#FFFFFF"
LINE = "#E5E0D4"
LINE_STRONG = "#CFC7B8"
MUTED = "#5D6A64"
ON_DARK = "#F8F5ED"
ON_DARK_MUTED = "#C4D8CF"
AMBER = "#C98A2E"
AMBER_INK = "#8A5A00"
AMBER_SOFT = "#F6E7CC"
SUCCESS = "#176B4A"
SUCCESS_BG = "#E3F3EA"
DANGER = "#A63A31"
DANGER_BG = "#F8E5E2"

FAMILY = "Segoe UI"
MONO = "Consolas"

TINY = 8
SMALL = 9
BODY = 11
H3 = 13
H2 = 16
H1 = 22
DISPLAY = 30

RADIUS_CARD = 18
RADIUS_INNER = 14
RADIUS_BUTTON = 12
RADIUS_CHIP = 17

GAP = 20
PAD = 22


def font(size=BODY, weight="normal"):
    return (FAMILY, size, weight)


def mono(size=9, weight="normal"):
    return (MONO, size, weight)


def _channel(value):
    value = value / 255
    return value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4


def luminance(hex_color):
    hex_color = hex_color.lstrip("#")
    red, green, blue = (int(hex_color[index:index + 2], 16) for index in (0, 2, 4))
    return 0.2126 * _channel(red) + 0.7152 * _channel(green) + 0.0722 * _channel(blue)


def contrast(first, second):
    high, low = sorted((luminance(first), luminance(second)), reverse=True)
    return (high + 0.05) / (low + 0.05)


def mix(first, second, ratio):
    """Campur dua warna hex. ratio 0 = first, 1 = second."""
    ratio = max(0.0, min(1.0, ratio))
    first = first.lstrip("#")
    second = second.lstrip("#")
    channels = []
    for index in (0, 2, 4):
        start = int(first[index:index + 2], 16)
        end = int(second[index:index + 2], 16)
        channels.append(round(start + (end - start) * ratio))
    return "#" + "".join(f"{value:02X}" for value in channels)


def apply_ttk(root):
    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except tk.TclError:
        pass
    style.configure(
        "Slim.Vertical.TScrollbar",
        background=LINE_STRONG,
        troughcolor=PAPER,
        bordercolor=PAPER,
        arrowcolor=MUTED,
        arrowsize=0,
        width=9,
    )
    style.map(
        "Slim.Vertical.TScrollbar",
        background=[("active", MUTED), ("pressed", PINE)],
    )
    style.configure(
        "Card.Vertical.TScrollbar",
        background=LINE_STRONG,
        troughcolor=CARD,
        bordercolor=CARD,
        arrowcolor=MUTED,
        arrowsize=0,
        width=9,
    )
    style.map(
        "Card.Vertical.TScrollbar",
        background=[("active", MUTED), ("pressed", PINE)],
    )
    return style
