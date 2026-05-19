"""
Toast notification widget.

Displays a brief, auto-dismissing notification that slides in
from the top of the overlay window.
"""

import logging
from PyQt6.QtCore import Qt, QTimer, QPropertyAnimation, QEasingCurve, pyqtProperty
from PyQt6.QtWidgets import QLabel, QHBoxLayout, QWidget
from PyQt6.QtGui import QFont

from ui.styles import TOAST_STYLES, COLORS

logger = logging.getLogger(__name__)

ICONS = {
    "error": "✕",
    "success": "✓",
    "neutral": "ℹ",
}


class ToastNotification(QWidget):
    """
    Animated toast notification widget.

    Shows a short message that auto-dismisses after ``duration`` ms.

    Parameters
    ----------
    parent : QWidget
        Parent widget (the overlay window).
    """

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("toast")
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Tool)

        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self.hide)

        self._setup_ui()
        self.hide()

    def _setup_ui(self) -> None:
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)

        self._icon_label = QLabel()
        self._icon_label.setFixedWidth(18)
        self._icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        font = QFont()
        font.setPointSize(11)
        font.setBold(True)
        self._icon_label.setFont(font)

        self._text_label = QLabel()
        self._text_label.setWordWrap(True)
        self._text_label.setFont(QFont("Segoe UI", 11))

        layout.addWidget(self._icon_label)
        layout.addWidget(self._text_label, stretch=1)

    def show_message(
        self,
        title: str,
        description: str,
        variant: str = "neutral",
        duration: int = 3000,
    ) -> None:
        """
        Display a toast notification.

        Parameters
        ----------
        title : str
            Bold title text.
        description : str
            Description text (shown below title).
        variant : str
            One of ``"error"``, ``"success"``, ``"neutral"``.
        duration : int
            Auto-dismiss delay in milliseconds.
        """
        icon = ICONS.get(variant, "ℹ")
        self._icon_label.setText(icon)

        if description:
            self._text_label.setText(f"<b>{title}</b><br><small>{description}</small>")
        else:
            self._text_label.setText(f"<b>{title}</b>")

        style = TOAST_STYLES.get(variant, TOAST_STYLES["neutral"])
        self.setStyleSheet(f"QWidget {{ {style} }}")

        self.adjustSize()
        self.show()
        self.raise_()

        # Restart auto-dismiss timer
        self._timer.stop()
        self._timer.start(duration)

        logger.debug(f"Toast: [{variant}] {title} — {description}")
