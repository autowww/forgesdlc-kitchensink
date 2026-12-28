"""Theme tokens for PPTX wireframes — dark enterprise vs Forge Market light studio."""
from __future__ import annotations

from dataclasses import dataclass

from pptx.dml.color import RGBColor


@dataclass(frozen=True)
class PptxTheme:
    name: str
    bg: RGBColor
    topbar: RGBColor
    panel: RGBColor
    panel2: RGBColor
    panel3: RGBColor
    border: RGBColor
    border2: RGBColor
    text: RGBColor
    text2: RGBColor
    muted: RGBColor
    muted2: RGBColor
    accent: RGBColor
    accent_dark: RGBColor
    cyan: RGBColor
    green: RGBColor
    green_soft: RGBColor
    red: RGBColor
    red_soft: RGBColor
    nav_active_bg: RGBColor
    on_accent: RGBColor


DARK = PptxTheme(
    name="dark",
    bg=RGBColor(0x0A, 0x0E, 0x17),
    topbar=RGBColor(0x0E, 0x14, 0x20),
    panel=RGBColor(0x11, 0x17, 0x25),
    panel2=RGBColor(0x15, 0x1D, 0x2D),
    panel3=RGBColor(0x0D, 0x13, 0x20),
    border=RGBColor(0x28, 0x33, 0x47),
    border2=RGBColor(0x39, 0x47, 0x61),
    text=RGBColor(0xF4, 0xF7, 0xFB),
    text2=RGBColor(0xCA, 0xD3, 0xE0),
    muted=RGBColor(0x93, 0xA0, 0xB4),
    muted2=RGBColor(0x64, 0x70, 0x84),
    accent=RGBColor(0xF5, 0x9E, 0x0B),
    accent_dark=RGBColor(0x70, 0x4F, 0x08),
    cyan=RGBColor(0x06, 0xB6, 0xD4),
    green=RGBColor(0x22, 0xC5, 0x5E),
    green_soft=RGBColor(0x12, 0x35, 0x1F),
    red=RGBColor(0xEF, 0x44, 0x44),
    red_soft=RGBColor(0x4A, 0x17, 0x1B),
    nav_active_bg=RGBColor(0xE8, 0xEE, 0xF5),
    on_accent=RGBColor(0x0A, 0x0E, 0x17),
)

LIGHT = PptxTheme(
    name="light",
    bg=RGBColor(0xF8, 0xFA, 0xFC),
    topbar=RGBColor(0xFF, 0xFF, 0xFF),
    panel=RGBColor(0xFF, 0xFF, 0xFF),
    panel2=RGBColor(0xF1, 0xF5, 0xF9),
    panel3=RGBColor(0xE8, 0xEE, 0xF5),
    border=RGBColor(0xE2, 0xE8, 0xF0),
    border2=RGBColor(0xCB, 0xD5, 0xE1),
    text=RGBColor(0x0F, 0x17, 0x2A),
    text2=RGBColor(0x33, 0x41, 0x55),
    muted=RGBColor(0x64, 0x74, 0x8B),
    muted2=RGBColor(0x94, 0xA3, 0xB8),
    accent=RGBColor(0xF5, 0x9E, 0x0B),
    accent_dark=RGBColor(0xB4, 0x53, 0x09),
    cyan=RGBColor(0x08, 0x91, 0xB2),
    green=RGBColor(0x16, 0xA3, 0x4A),
    green_soft=RGBColor(0xDC, 0xFC, 0xE7),
    red=RGBColor(0xDC, 0x26, 0x26),
    red_soft=RGBColor(0xFE, 0xE2, 0xE2),
    nav_active_bg=RGBColor(0xE8, 0xEE, 0xF5),
    on_accent=RGBColor(0xFF, 0xFF, 0xFF),
)

_ACTIVE = DARK


def active_theme() -> PptxTheme:
    return _ACTIVE


def use_theme(name: str) -> PptxTheme:
    global _ACTIVE
    _ACTIVE = LIGHT if name in ("light", "forge-market-studio", "enterprise-light") else DARK
    return _ACTIVE


def theme_for_deck(deck: dict) -> PptxTheme:
    pack = deck.get("visualPack") or deck.get("themePack") or ""
    deck_id = deck.get("id") or ""
    if pack in ("forge-market-studio", "enterprise-light") or deck_id == "forge-market-studio":
        return use_theme("light")
    if pack in ("enterprise", "enterprise-san"):
        return use_theme("light")
    return use_theme("dark")
