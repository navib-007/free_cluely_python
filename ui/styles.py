"""
QSS Stylesheets and color constants for the Free Cluely overlay UI.

Glassmorphism dark theme — semi-transparent panels with blur effect,
mimicking the original React/Tailwind design.
"""

# ------------------------------------------------------------------
# Color Palette
# ------------------------------------------------------------------
COLORS = {
    "bg_primary": "rgba(15, 15, 25, 0.88)",
    "bg_panel": "rgba(25, 25, 40, 0.82)",
    "bg_card": "rgba(35, 35, 55, 0.75)",
    "bg_input": "rgba(45, 45, 65, 0.80)",
    "bg_button": "rgba(80, 90, 200, 0.85)",
    "bg_button_hover": "rgba(100, 110, 220, 0.95)",
    "bg_button_danger": "rgba(180, 50, 50, 0.80)",
    "bg_user_msg": "rgba(60, 65, 90, 0.90)",
    "bg_ai_msg": "rgba(240, 240, 255, 0.88)",
    "border": "rgba(255, 255, 255, 0.12)",
    "border_bright": "rgba(255, 255, 255, 0.22)",
    "text_primary": "#F0F0FF",
    "text_secondary": "#A0A0C0",
    "text_muted": "#707090",
    "text_dark": "#1a1a2e",
    "accent": "#6478FF",
    "accent_glow": "rgba(100, 120, 255, 0.35)",
    "success": "#4ECDC4",
    "error": "#FF6B6B",
    "warning": "#FFD93D",
    "separator": "rgba(255, 255, 255, 0.08)",
}

# ------------------------------------------------------------------
# Main Application Stylesheet
# ------------------------------------------------------------------
MAIN_STYLE = f"""
/* ─── Base ─────────────────────────────────────────────────────── */
QWidget {{
    font-family: 'Segoe UI', 'SF Pro Display', 'Inter', Arial, sans-serif;
    font-size: 12px;
    color: {COLORS['text_primary']};
    background: transparent;
}}

/* ─── Main overlay panel ────────────────────────────────────────── */
#overlay_panel {{
    background: {COLORS['bg_primary']};
    border: 1px solid {COLORS['border_bright']};
    border-radius: 14px;
}}

/* ─── Section / Card ────────────────────────────────────────────── */
#card {{
    background: {COLORS['bg_card']};
    border: 1px solid {COLORS['border']};
    border-radius: 10px;
    padding: 8px;
}}

/* ─── Labels ────────────────────────────────────────────────────── */
QLabel#section_title {{
    font-size: 11px;
    font-weight: 600;
    color: {COLORS['text_secondary']};
    letter-spacing: 0.8px;
    text-transform: uppercase;
}}

QLabel#content_label {{
    color: {COLORS['text_primary']};
    font-size: 12px;
    line-height: 1.5;
}}

/* ─── Buttons ────────────────────────────────────────────────────── */
QPushButton {{
    background: {COLORS['bg_card']};
    color: {COLORS['text_primary']};
    border: 1px solid {COLORS['border']};
    border-radius: 7px;
    padding: 5px 10px;
    font-size: 11px;
    font-weight: 500;
}}

QPushButton:hover {{
    background: {COLORS['bg_button_hover']};
    border-color: {COLORS['border_bright']};
}}

QPushButton:pressed {{
    background: {COLORS['accent']};
}}

QPushButton:disabled {{
    opacity: 0.4;
}}

QPushButton#primary_btn {{
    background: {COLORS['bg_button']};
    color: white;
    border: none;
    font-weight: 600;
}}

QPushButton#primary_btn:hover {{
    background: {COLORS['bg_button_hover']};
}}

QPushButton#danger_btn {{
    background: {COLORS['bg_button_danger']};
    color: white;
    border: none;
}}

QPushButton#icon_btn {{
    background: transparent;
    border: none;
    padding: 4px;
    border-radius: 6px;
    color: {COLORS['text_secondary']};
    font-size: 14px;
}}

QPushButton#icon_btn:hover {{
    background: {COLORS['bg_card']};
    color: {COLORS['text_primary']};
}}

/* ─── Text Input ─────────────────────────────────────────────────── */
QLineEdit {{
    background: {COLORS['bg_input']};
    color: {COLORS['text_primary']};
    border: 1px solid {COLORS['border']};
    border-radius: 8px;
    padding: 6px 10px;
    font-size: 12px;
    selection-background-color: {COLORS['accent']};
}}

QLineEdit:focus {{
    border-color: {COLORS['accent']};
    outline: none;
}}

QLineEdit::placeholder {{
    color: {COLORS['text_muted']};
}}

/* ─── TextEdit ───────────────────────────────────────────────────── */
QTextEdit {{
    background: {COLORS['bg_panel']};
    color: {COLORS['text_primary']};
    border: 1px solid {COLORS['border']};
    border-radius: 8px;
    padding: 6px;
    font-size: 12px;
    font-family: 'Cascadia Code', 'Fira Code', 'Consolas', monospace;
    selection-background-color: {COLORS['accent']};
}}

/* ─── ScrollBar ──────────────────────────────────────────────────── */
QScrollBar:vertical {{
    background: transparent;
    width: 5px;
    margin: 0;
}}

QScrollBar::handle:vertical {{
    background: {COLORS['border_bright']};
    border-radius: 2px;
    min-height: 20px;
}}

QScrollBar::handle:vertical:hover {{
    background: {COLORS['accent']};
}}

QScrollBar::add-line:vertical,
QScrollBar::sub-line:vertical {{
    height: 0;
}}

QScrollBar:horizontal {{
    background: transparent;
    height: 5px;
}}

QScrollBar::handle:horizontal {{
    background: {COLORS['border_bright']};
    border-radius: 2px;
}}

/* ─── ComboBox ───────────────────────────────────────────────────── */
QComboBox {{
    background: {COLORS['bg_input']};
    color: {COLORS['text_primary']};
    border: 1px solid {COLORS['border']};
    border-radius: 7px;
    padding: 4px 8px;
    font-size: 11px;
}}

QComboBox:hover {{
    border-color: {COLORS['accent']};
}}

QComboBox QAbstractItemView {{
    background: {COLORS['bg_panel']};
    color: {COLORS['text_primary']};
    border: 1px solid {COLORS['border_bright']};
    border-radius: 7px;
    selection-background-color: {COLORS['accent']};
}}

/* ─── Separator ──────────────────────────────────────────────────── */
QFrame[frameShape="4"],
QFrame[frameShape="5"] {{
    color: {COLORS['separator']};
}}

/* ─── Tooltip ────────────────────────────────────────────────────── */
QToolTip {{
    background: {COLORS['bg_panel']};
    color: {COLORS['text_primary']};
    border: 1px solid {COLORS['border_bright']};
    border-radius: 6px;
    padding: 4px 8px;
    font-size: 11px;
}}
"""

# Code block style (for displaying solution code)
CODE_STYLE = f"""
QTextEdit#code_block {{
    background: rgba(10, 10, 20, 0.95);
    color: #e2e8f0;
    border: 1px solid {COLORS['border']};
    border-radius: 8px;
    padding: 12px;
    font-family: 'Cascadia Code', 'Fira Code', 'JetBrains Mono', 'Consolas', monospace;
    font-size: 12px;
    line-height: 1.6;
}}
"""

# Toast notification styles
TOAST_STYLES = {
    "error": f"""
        background: rgba(200, 50, 50, 0.92);
        border: 1px solid rgba(255, 100, 100, 0.4);
        border-radius: 10px;
        color: white;
        padding: 10px 14px;
    """,
    "success": f"""
        background: rgba(30, 160, 140, 0.92);
        border: 1px solid rgba(80, 220, 200, 0.4);
        border-radius: 10px;
        color: white;
        padding: 10px 14px;
    """,
    "neutral": f"""
        background: rgba(50, 55, 80, 0.95);
        border: 1px solid {COLORS['border_bright']};
        border-radius: 10px;
        color: {COLORS['text_primary']};
        padding: 10px 14px;
    """,
}

# User message bubble
USER_MSG_STYLE = f"""
    background: {COLORS['bg_user_msg']};
    color: {COLORS['text_primary']};
    border: 1px solid rgba(255,255,255,0.08);
    border-radius: 12px 12px 2px 12px;
    padding: 6px 10px;
    font-size: 12px;
"""

# AI message bubble
AI_MSG_STYLE = f"""
    background: {COLORS['bg_ai_msg']};
    color: {COLORS['text_dark']};
    border: 1px solid rgba(0,0,0,0.08);
    border-radius: 12px 12px 12px 2px;
    padding: 6px 10px;
    font-size: 12px;
"""
