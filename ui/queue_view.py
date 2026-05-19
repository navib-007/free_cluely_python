"""
Queue view — the initial screen shown before AI processing.

Displays screenshot thumbnails, chat panel, command buttons,
and model selector. Maps to Queue.tsx + QueueCommands.tsx.
"""

import logging

from PyQt6.QtCore import Qt, pyqtSignal, QThread, QObject
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QScrollArea, QFrame, QSizePolicy,
)
from PyQt6.QtGui import QPixmap, QImage, QFont

from ui.styles import COLORS
from ui.chat_widget import ChatWidget
from ui.model_selector import ModelSelector
from ui.toast_notification import ToastNotification

logger = logging.getLogger(__name__)


class ScreenshotThumbnail(QWidget):
    """Small thumbnail card for a single screenshot."""

    delete_requested = pyqtSignal(int)  # index

    def __init__(self, index: int, preview_b64: str, parent=None):
        super().__init__(parent)
        self._index = index
        self.setFixedSize(72, 54)
        self.setStyleSheet(
            f"background: {COLORS['bg_card']};"
            f" border: 1px solid {COLORS['border']};"
            f" border-radius: 6px;"
        )

        layout = QVBoxLayout(self)
        layout.setContentsMargins(2, 2, 2, 2)
        layout.setSpacing(0)

        # Image label
        self._img_label = QLabel()
        self._img_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._img_label.setScaledContents(True)
        self._img_label.setFixedSize(68, 42)

        # Load from base64
        if preview_b64 and "base64," in preview_b64:
            b64 = preview_b64.split("base64,")[1]
            import base64
            img_bytes = base64.b64decode(b64)
            qimg = QImage.fromData(img_bytes)
            pix = QPixmap.fromImage(qimg).scaled(
                68, 42,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation
            )
            self._img_label.setPixmap(pix)
        else:
            self._img_label.setText(f"#{index + 1}")
            self._img_label.setStyleSheet(f"color: {COLORS['text_muted']}; font-size: 10px;")

        # Delete button row
        del_btn = QPushButton("✕")
        del_btn.setFixedHeight(10)
        del_btn.setStyleSheet(
            f"QPushButton {{ background: transparent; color: {COLORS['error']};"
            f" border: none; font-size: 9px; padding: 0; }}"
            f"QPushButton:hover {{ color: white; }}"
        )
        del_btn.clicked.connect(lambda: self.delete_requested.emit(self._index))

        layout.addWidget(self._img_label)
        layout.addWidget(del_btn, alignment=Qt.AlignmentFlag.AlignRight)


class ScreenshotStrip(QWidget):
    """Horizontal scrollable strip of screenshot thumbnails."""

    delete_requested = pyqtSignal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        outer = QHBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        self._scroll = QScrollArea()
        self._scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self._scroll.setWidgetResizable(True)
        self._scroll.setFixedHeight(62)
        self._scroll.setStyleSheet(
            "QScrollArea { border: none; background: transparent; }"
        )

        self._container = QWidget()
        self._container.setStyleSheet("background: transparent;")
        self._row = QHBoxLayout(self._container)
        self._row.setContentsMargins(0, 0, 0, 0)
        self._row.setSpacing(6)
        self._row.addStretch()

        self._scroll.setWidget(self._container)
        outer.addWidget(self._scroll)

    def update_screenshots(self, screenshots: list[dict]) -> None:
        """Refresh the thumbnail strip with new screenshot list."""
        # Clear existing thumbnails (keep the stretch)
        while self._row.count() > 1:
            item = self._row.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        for i, s in enumerate(screenshots):
            thumb = ScreenshotThumbnail(i, s.get("preview", ""))
            thumb.delete_requested.connect(self.delete_requested.emit)
            self._row.insertWidget(i, thumb)


class CommandBar(QWidget):
    """Top command bar with action buttons and screenshot count."""

    screenshot_requested = pyqtSignal()
    process_requested = pyqtSignal()
    chat_toggled = pyqtSignal()
    settings_toggled = pyqtSignal()
    reset_requested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(6)

        btn_style = (
            f"QPushButton {{ background: {COLORS['bg_card']};"
            f" color: {COLORS['text_primary']};"
            f" border: 1px solid {COLORS['border']};"
            f" border-radius: 7px; padding: 5px 10px;"
            f" font-size: 11px; font-weight: 500; }}"
            f"QPushButton:hover {{ background: {COLORS['bg_button_hover']};"
            f" border-color: {COLORS['border_bright']}; }}"
        )

        self._count_label = QLabel("0 screenshots")
        self._count_label.setStyleSheet(
            f"color: {COLORS['text_muted']}; font-size: 10px;"
        )

        shot_btn = QPushButton("📷 Capture")
        shot_btn.setToolTip("Take screenshot (Ctrl+H)")
        shot_btn.setStyleSheet(btn_style)
        shot_btn.clicked.connect(self.screenshot_requested)

        process_btn = QPushButton("✨ Analyze")
        process_btn.setToolTip("Send to AI (Ctrl+Enter)")
        process_btn.setStyleSheet(
            f"QPushButton {{ background: {COLORS['accent']};"
            f" color: white; border: none;"
            f" border-radius: 7px; padding: 5px 10px;"
            f" font-size: 11px; font-weight: 600; }}"
            f"QPushButton:hover {{ background: {COLORS['bg_button_hover']}; }}"
        )
        process_btn.clicked.connect(self.process_requested)

        chat_btn = QPushButton("💬")
        chat_btn.setToolTip("Toggle chat")
        chat_btn.setFixedSize(30, 30)
        chat_btn.setStyleSheet(btn_style)
        chat_btn.clicked.connect(self.chat_toggled)

        settings_btn = QPushButton("⚙")
        settings_btn.setToolTip("AI model settings")
        settings_btn.setFixedSize(30, 30)
        settings_btn.setStyleSheet(btn_style)
        settings_btn.clicked.connect(self.settings_toggled)

        reset_btn = QPushButton("↺")
        reset_btn.setToolTip("Reset queues (Ctrl+R)")
        reset_btn.setFixedSize(30, 30)
        reset_btn.setStyleSheet(btn_style)
        reset_btn.clicked.connect(self.reset_requested)

        layout.addWidget(self._count_label)
        layout.addStretch()
        layout.addWidget(shot_btn)
        layout.addWidget(process_btn)
        layout.addWidget(chat_btn)
        layout.addWidget(settings_btn)
        layout.addWidget(reset_btn)

    def update_count(self, count: int) -> None:
        self._count_label.setText(
            f"{count} screenshot{'s' if count != 1 else ''}"
        )


class QueueView(QWidget):
    """
    The initial 'queue' screen — shown before AI processing.

    Signals
    -------
    screenshot_requested : user clicked Capture or pressed Ctrl+H
    process_requested    : user clicked Analyze or pressed Ctrl+Enter
    delete_screenshot(int) : user clicked ✕ on a thumbnail
    reset_requested      : user clicked reset button
    """

    screenshot_requested = pyqtSignal()
    process_requested = pyqtSignal()
    delete_screenshot = pyqtSignal(int)
    reset_requested = pyqtSignal()

    def __init__(self, solution_processor=None, parent=None) -> None:
        super().__init__(parent)
        self._processor = solution_processor
        self._chat_open = False
        self._settings_open = False
        self._setup_ui()

    def set_processor(self, processor) -> None:
        self._processor = processor
        if self._chat_widget and processor:
            self._chat_widget.set_chat_fn(processor.chat)
        if self._model_selector and processor:
            self._model_selector.set_llm_router(processor.llm_router)

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(6)

        # ── Toast ──
        self._toast = ToastNotification(self)

        # ── Command bar ──
        self._cmd_bar = CommandBar()
        self._cmd_bar.screenshot_requested.connect(self.screenshot_requested)
        self._cmd_bar.process_requested.connect(self.process_requested)
        self._cmd_bar.chat_toggled.connect(self._toggle_chat)
        self._cmd_bar.settings_toggled.connect(self._toggle_settings)
        self._cmd_bar.reset_requested.connect(self.reset_requested)
        layout.addWidget(self._cmd_bar)

        # ── Screenshot strip ──
        self._strip = ScreenshotStrip()
        self._strip.delete_requested.connect(self.delete_screenshot)
        layout.addWidget(self._strip)

        # ── Hotkey hint ──
        hint = QLabel("Ctrl+H capture  •  Ctrl+Enter analyze  •  Ctrl+B hide")
        hint.setStyleSheet(
            f"color: {COLORS['text_muted']}; font-size: 9px; padding: 0 4px;"
        )
        hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(hint)

        # ── Model selector (hidden by default) ──
        self._model_selector = ModelSelector()
        self._model_selector.hide()
        self._model_selector.provider_changed.connect(self._on_provider_changed)
        layout.addWidget(self._model_selector)

        # ── Chat panel (hidden by default) ──
        self._chat_widget = ChatWidget()
        self._chat_widget.hide()
        layout.addWidget(self._chat_widget)

    # ------------------------------------------------------------------
    # Public interface
    # ------------------------------------------------------------------

    def update_screenshots(self, screenshots: list[dict]) -> None:
        self._strip.update_screenshots(screenshots)
        self._cmd_bar.update_count(len(screenshots))

    def show_toast(self, title: str, desc: str, variant: str = "neutral") -> None:
        self._toast.show_message(title, desc, variant)
        # Position at top of this widget
        self._toast.move(8, 8)

    def add_ai_message(self, text: str) -> None:
        """Add an AI message to the chat (e.g. after screenshot analysis)."""
        if not self._chat_open:
            self._toggle_chat()
        self._chat_widget.add_ai_message(text)

    # ------------------------------------------------------------------
    # Private slots
    # ------------------------------------------------------------------

    def _toggle_chat(self) -> None:
        self._chat_open = not self._chat_open
        self._chat_widget.setVisible(self._chat_open)

    def _toggle_settings(self) -> None:
        self._settings_open = not self._settings_open
        self._model_selector.setVisible(self._settings_open)

    def _on_provider_changed(self, provider: str, model: str) -> None:
        self.show_toast(
            "Model switched",
            f"Now using {'☁ Gemini' if provider == 'gemini' else '🏠 ' + model}",
            "success",
        )
        self._chat_widget.add_ai_message(
            f"🔄 Switched to {'Gemini' if provider == 'gemini' else model}. Ready!"
        )
