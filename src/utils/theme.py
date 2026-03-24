"""
Dark trading platform color theme and style configuration.
"""

import sys
import platform

def _system_fonts():
    """Return the best available UI and mono fonts for this OS."""
    if sys.platform == "darwin":  # macOS
        return "Helvetica Neue", "Menlo"
    elif sys.platform == "win32":
        return "Segoe UI", "Consolas"
    else:  # Linux
        return "DejaVu Sans", "DejaVu Sans Mono"

_FONT_FAMILY, _FONT_MONO = _system_fonts()

DARK = {
    # Backgrounds
    "bg_primary": "#0D0F14",
    "bg_secondary": "#13161E",
    "bg_card": "#1A1D27",
    "bg_hover": "#21253A",
    "bg_selected": "#1E3A5F",
    "bg_input": "#0F1219",

    # Sidebar
    "sidebar_bg": "#0B0D12",
    "sidebar_hover": "#1A1D27",
    "sidebar_active": "#1E3A5F",

    # Borders
    "border": "#2A2D3E",
    "border_light": "#3A3D50",

    # Text
    "text_primary": "#E8EAF0",
    "text_secondary": "#8B8FA8",
    "text_muted": "#555870",
    "text_accent": "#4E9AF1",

    # Accent colors
    "accent_blue": "#4E9AF1",
    "accent_blue_dark": "#2979D9",
    "accent_purple": "#8B5CF6",

    # Financial colors
    "bull": "#00C896",
    "bull_dark": "#009970",
    "bear": "#FF4D6A",
    "bear_dark": "#CC2D4A",
    "neutral": "#8B8FA8",

    # Chart
    "chart_bg": "#0D0F14",
    "chart_grid": "#1A1D27",
    "chart_volume_bull": "#00C89640",
    "chart_volume_bear": "#FF4D6A40",

    # Status bar
    "status_bg": "#0B0D12",
    "status_border": "#1A1D27",

    # Buttons
    "btn_primary": "#4E9AF1",
    "btn_primary_hover": "#5AAEFF",
    "btn_buy": "#00C896",
    "btn_buy_hover": "#00DDA8",
    "btn_sell": "#FF4D6A",
    "btn_sell_hover": "#FF6B84",
    "btn_neutral": "#2A2D3E",
    "btn_neutral_hover": "#3A3D50",

    # Table
    "table_header": "#13161E",
    "table_row_odd": "#0D0F14",
    "table_row_even": "#111318",
    "table_select": "#1E3A5F",

    # Fonts (platform-aware)
    "font_family": _FONT_FAMILY,
    "font_mono": _FONT_MONO,
}

LIGHT = {
    **DARK,
    "bg_primary": "#F0F2F5",
    "bg_secondary": "#FFFFFF",
    "bg_card": "#FFFFFF",
    "bg_hover": "#E8EBF0",
    "bg_selected": "#D0E4FF",
    "bg_input": "#F5F7FA",
    "sidebar_bg": "#1A1D27",
    "sidebar_hover": "#2A2D3E",
    "sidebar_active": "#3A3D50",
    "border": "#D0D3DE",
    "border_light": "#E0E3EE",
    "text_primary": "#0D0F14",
    "text_secondary": "#555870",
    "text_muted": "#8B8FA8",
    "chart_bg": "#F8F9FC",
    "chart_grid": "#E8EBF0",
    "table_header": "#F0F2F5",
    "table_row_odd": "#FFFFFF",
    "table_row_even": "#F8F9FC",
    "table_select": "#D0E4FF",
    "status_bg": "#FFFFFF",
    "status_border": "#D0D3DE",
}


class Theme:
    _instance = None
    _mode = "dark"
    _colors = DARK

    @classmethod
    def instance(cls):
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    @classmethod
    def set_mode(cls, mode: str):
        cls._mode = mode
        cls._colors = DARK if mode == "dark" else LIGHT

    @classmethod
    def get(cls, key: str, fallback: str = "#FFFFFF") -> str:
        return cls._colors.get(key, fallback)

    @classmethod
    def mode(cls) -> str:
        return cls._mode

    @classmethod
    def colors(cls) -> dict:
        return cls._colors


# Shortcut
C = Theme


def get_color(key: str, fallback: str = "#FFFFFF") -> str:
    return Theme.get(key, fallback)
