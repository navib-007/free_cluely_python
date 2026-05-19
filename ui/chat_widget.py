"""
Chat widget — real-time AI conversation interface.

Provides a chat panel with message bubbles, input field, send button,
and a loading indicator. Runs AI calls on a background thread.
"""

import logging

from PyQt6.QtCore import Qt, pyqtSignal, QThread, QObject
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QScrollArea,
    QLabel, QLineEdit, QPushButton, QSizePolicy, QFrame,
)
from PyQt6.QtGui import QFont, QKeyEvent

from ui.styles import COLORS, USER_MSG_STYLE, AI_MSG_STYLE

logger = logging.getLogger(__name__)


class ChatWorker(QObject):
    """Background worker for AI chat calls."""
    finished = pyqtSignal(str)
    error = pyqtSignal(str)

    def __init__(self, chat_fn, message: str):
        super().__init__()
        self._chat_fn = chat_fn
        self._message = message

    def run(self):
        try:
            response = self._chat_fn(self._message)
            self.finished.emit(response)
        except Exception as e:
            self.error.emit(str(e))


class MessageBubble(QLabel):
    """A single chat message bubble."""

    def __init__(self, text: str, is_user: bool, parent=None):
        super().__init__(parent)
        self.setText(text)
        self.setWordWrap(True)
        self.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse
        )
        self.setFont(QFont("Segoe UI", 11))
        self.setSizePolicy(
            QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Minimum
        )
        self.setStyleSheet(USER_MSG_STYLE if is_user else AI_MSG_STYLE)
        self.setMaximumWidth(340)


class LoadingDots(QLabel):
    """Animated '...' loading indicator."""

    def __init__(self, parent=None):
        super().__init__("● ● ●", parent)
        self.setStyleSheet(
            f"color: {COLORS['text_muted']}; font-size: 10px; padding: 6px 10px;"
        )
        self._step = 0
        from PyQt6.QtCore import QTimer
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._animate)
        self._timer.start(400)

    def _animate(self):
        dots = ["● ○ ○", "○ ● ○", "○ ○ ●"]
        self._step = (self._step + 1) % 3
        self.setText(dots[self._step])

    def stop(self):
        self._timer.stop()


class ChatWidget(QWidget):
    """
    Full chat interface: message history + input + send button.

    Signals
    -------
    message_sent(str) : emitted when user sends a message (before response)
    response_received(str) : emitted when AI responds
    """

    message_sent = pyqtSignal(str)
    response_received = pyqtSignal(str)

    def __init__(self, chat_fn=None, parent=None) -> None:
        super().__init__(parent)
        self._chat_fn = chat_fn      # Callable(message: str) -> str
        self._thread: QThread | None = None
        self._loading_widget: LoadingDots | None = None
        self._setup_ui()

    def set_chat_fn(self, fn) -> None:
        """Set or update the chat callable."""
        self._chat_fn = fn

    # ------------------------------------------------------------------
    # UI Setup
    # ------------------------------------------------------------------

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(6)

        # ── Message history scroll area ──
        self._scroll = QScrollArea()
        self._scroll.setWidgetResizable(True)
        self._scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )
        self._scroll.setStyleSheet(
            f"QScrollArea {{ border: 1px solid {COLORS['border']};"
            f" border-radius: 8px;"
            f" background: rgba(15,15,30,0.6); }}"
        )
        self._scroll.setMinimumHeight(120)
        self._scroll.setMaximumHeight(260)

        # Container for messages
        self._msg_container = QWidget()
        self._msg_container.setStyleSheet("background: transparent;")
        self._msg_layout = QVBoxLayout(self._msg_container)
        self._msg_layout.setContentsMargins(8, 8, 8, 8)
        self._msg_layout.setSpacing(6)
        self._msg_layout.addStretch()  # Push messages to bottom

        self._scroll.setWidget(self._msg_container)

        # ── Empty state label ──
        self._empty_label = QLabel(
            "💬 Ask anything — or take a screenshot (Ctrl+H)\n"
            "for automatic AI analysis"
        )
        self._empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._empty_label.setStyleSheet(
            f"color: {COLORS['text_muted']}; font-size: 11px;"
        )
        self._empty_label.setWordWrap(True)
        self._msg_layout.insertWidget(0, self._empty_label)

        # ── Input row ──
        input_row = QHBoxLayout()
        input_row.setSpacing(6)

        self._input = QLineEdit()
        self._input.setPlaceholderText("Type your message…")
        self._input.setStyleSheet(
            f"QLineEdit {{ background: {COLORS['bg_input']};"
            f" color: {COLORS['text_primary']};"
            f" border: 1px solid {COLORS['border']};"
            f" border-radius: 8px; padding: 6px 10px;"
            f" font-size: 12px; }}"
            f"QLineEdit:focus {{ border-color: {COLORS['accent']}; }}"
        )
        self._input.returnPressed.connect(self._send)

        self._send_btn = QPushButton("➤")
        self._send_btn.setFixedSize(32, 32)
        self._send_btn.setObjectName("primary_btn")
        self._send_btn.setToolTip("Send message (Enter)")
        self._send_btn.clicked.connect(self._send)
        self._send_btn.setStyleSheet(
            f"QPushButton {{ background: {COLORS['accent']};"
            f" color: white; border: none; border-radius: 8px;"
            f" font-size: 14px; }}"
            f"QPushButton:hover {{ background: {COLORS['bg_button_hover']}; }}"
            f"QPushButton:disabled {{ opacity: 0.4; }}"
        )

        input_row.addWidget(self._input)
        input_row.addWidget(self._send_btn)

        layout.addWidget(self._scroll)
        layout.addLayout(input_row)

    # ------------------------------------------------------------------
    # Public Methods
    # ------------------------------------------------------------------

    def add_message(self, text: str, is_user: bool) -> None:
        """Add a message bubble to the chat."""
        # Hide empty state
        self._empty_label.hide()

        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)

        bubble = MessageBubble(text, is_user)

        if is_user:
            row.addStretch()
            row.addWidget(bubble)
        else:
            row.addWidget(bubble)
            row.addStretch()

        # Insert before the final stretch
        count = self._msg_layout.count()
        self._msg_layout.insertLayout(count - 1, row)

        # Scroll to bottom
        from PyQt6.QtCore import QTimer
        QTimer.singleShot(50, lambda: self._scroll.verticalScrollBar().setValue(
            self._scroll.verticalScrollBar().maximum()
        ))

    def add_ai_message(self, text: str) -> None:
        """Convenience: add an AI response bubble."""
        self.add_message(text, is_user=False)

    def add_user_message(self, text: str) -> None:
        """Convenience: add a user message bubble."""
        self.add_message(text, is_user=True)

    def clear(self) -> None:
        """Remove all message bubbles."""
        while self._msg_layout.count() > 2:  # keep stretch + empty label
            item = self._msg_layout.takeAt(1)
            if item.widget():
                item.widget().deleteLater()
            elif item.layout():
                self._clear_layout(item.layout())
        self._empty_label.show()

    def set_loading(self, loading: bool) -> None:
        """Show/hide the typing indicator."""
        self._input.setEnabled(not loading)
        self._send_btn.setEnabled(not loading)

        if loading and self._loading_widget is None:
            self._loading_widget = LoadingDots()
            row = QHBoxLayout()
            row.addWidget(self._loading_widget)
            row.addStretch()
            count = self._msg_layout.count()
            self._msg_layout.insertLayout(count - 1, row)
        elif not loading and self._loading_widget is not None:
            self._loading_widget.stop()
            # Remove loading dots from layout
            for i in range(self._msg_layout.count()):
                item = self._msg_layout.itemAt(i)
                if item and item.layout():
                    for j in range(item.layout().count()):
                        w = item.layout().itemAt(j)
                        if w and w.widget() is self._loading_widget:
                            self._msg_layout.removeItem(item)
                            self._loading_widget.deleteLater()
                            self._loading_widget = None
                            return

    # ------------------------------------------------------------------
    # Internal: Send Logic
    # ------------------------------------------------------------------

    def _send(self) -> None:
        text = self._input.text().strip()
        if not text or not self._chat_fn:
            return

        self._input.clear()
        self.add_user_message(text)
        self.message_sent.emit(text)
        self.set_loading(True)

        # Run AI call on background thread
        self._thread = QThread()
        self._worker = ChatWorker(self._chat_fn, text)
        self._worker.moveToThread(self._thread)
        self._thread.started.connect(self._worker.run)
        self._worker.finished.connect(self._on_response)
        self._worker.error.connect(self._on_error)
        self._worker.finished.connect(self._thread.quit)
        self._worker.error.connect(self._thread.quit)
        self._thread.start()

    def _on_response(self, text: str) -> None:
        self.set_loading(False)
        self.add_ai_message(text)
        self.response_received.emit(text)
        self._input.setFocus()

    def _on_error(self, error: str) -> None:
        self.set_loading(False)
        self.add_ai_message(f"⚠ Error: {error}")

    @staticmethod
    def _clear_layout(layout) -> None:
        while layout.count():
            item = layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
