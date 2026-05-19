"""
Model selector widget.

Allows the user to switch between Gemini and Ollama at runtime,
test the connection, and see the current active model.
"""

import logging

from PyQt6.QtCore import Qt, pyqtSignal, QThread, QObject
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QComboBox, QFrame,
)
from PyQt6.QtGui import QFont

from ui.styles import COLORS

logger = logging.getLogger(__name__)


class ConnectionTestWorker(QObject):
    finished = pyqtSignal(bool, str)

    def __init__(self, test_fn):
        super().__init__()
        self._test_fn = test_fn

    def run(self):
        try:
            success, error = self._test_fn()
            self.finished.emit(success, error or "")
        except Exception as e:
            self.finished.emit(False, str(e))


class ModelSelector(QWidget):
    """
    AI provider / model selector panel.

    Signals
    -------
    provider_changed(str, str) : (provider_name, model_name) when user switches
    """

    provider_changed = pyqtSignal(str, str)

    def __init__(self, llm_router=None, parent=None) -> None:
        super().__init__(parent)
        self._llm_router = llm_router
        self._test_thread: QThread | None = None
        self._setup_ui()
        self._load_current_config()

    def set_llm_router(self, router) -> None:
        """Set the LLM router after construction."""
        self._llm_router = router
        self._load_current_config()

    def _setup_ui(self) -> None:
        self.setStyleSheet(
            f"QWidget {{ background: {COLORS['bg_card']};"
            f" border-radius: 10px; }}"
        )

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(8)

        # ── Title ──
        title = QLabel("⚙ AI Model Settings")
        title.setStyleSheet(
            f"font-size: 12px; font-weight: 700;"
            f" color: {COLORS['text_primary']}; background: transparent;"
        )
        layout.addWidget(title)

        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        sep.setStyleSheet(f"color: {COLORS['separator']};")
        layout.addWidget(sep)

        # ── Provider picker ──
        provider_row = QHBoxLayout()
        provider_label = QLabel("Provider:")
        provider_label.setStyleSheet(
            f"color: {COLORS['text_secondary']}; background: transparent;"
            f" font-size: 11px; min-width: 60px;"
        )

        self._provider_combo = QComboBox()
        self._provider_combo.addItems(["☁  Gemini (Cloud)", "🏠  Ollama (Local)"])
        self._provider_combo.setStyleSheet(
            f"QComboBox {{ background: {COLORS['bg_input']};"
            f" color: {COLORS['text_primary']};"
            f" border: 1px solid {COLORS['border']};"
            f" border-radius: 7px; padding: 4px 8px; font-size: 11px; }}"
            f"QComboBox::drop-down {{ border: none; }}"
            f"QComboBox QAbstractItemView {{"
            f" background: {COLORS['bg_panel']};"
            f" color: {COLORS['text_primary']};"
            f" selection-background-color: {COLORS['accent']}; }}"
        )
        self._provider_combo.currentIndexChanged.connect(self._on_provider_changed)

        provider_row.addWidget(provider_label)
        provider_row.addWidget(self._provider_combo, stretch=1)
        layout.addLayout(provider_row)

        # ── Model name / picker (shown only for Ollama) ──
        self._model_row = QHBoxLayout()
        model_label = QLabel("Model:")
        model_label.setStyleSheet(
            f"color: {COLORS['text_secondary']}; background: transparent;"
            f" font-size: 11px; min-width: 60px;"
        )

        self._model_combo = QComboBox()
        self._model_combo.setStyleSheet(
            f"QComboBox {{ background: {COLORS['bg_input']};"
            f" color: {COLORS['text_primary']};"
            f" border: 1px solid {COLORS['border']};"
            f" border-radius: 7px; padding: 4px 8px; font-size: 11px; }}"
            f"QComboBox::drop-down {{ border: none; }}"
            f"QComboBox QAbstractItemView {{"
            f" background: {COLORS['bg_panel']};"
            f" color: {COLORS['text_primary']};"
            f" selection-background-color: {COLORS['accent']}; }}"
        )

        self._model_row.addWidget(model_label)
        self._model_row.addWidget(self._model_combo, stretch=1)
        layout.addLayout(self._model_row)

        self._model_row_widget = QWidget()
        self._model_row_widget.setLayout(self._model_row)
        self._model_row_widget.hide()  # Hidden by default (Gemini)

        layout.addWidget(self._model_row_widget)

        # ── Status / test connection ──
        status_row = QHBoxLayout()

        self._status_label = QLabel("●  Not tested")
        self._status_label.setStyleSheet(
            f"color: {COLORS['text_muted']}; font-size: 10px; background: transparent;"
        )

        self._test_btn = QPushButton("Test Connection")
        self._test_btn.setFixedHeight(26)
        self._test_btn.setStyleSheet(
            f"QPushButton {{ background: {COLORS['bg_card']};"
            f" color: {COLORS['text_secondary']};"
            f" border: 1px solid {COLORS['border']};"
            f" border-radius: 6px; padding: 3px 8px; font-size: 10px; }}"
            f"QPushButton:hover {{ color: {COLORS['text_primary']};"
            f" border-color: {COLORS['accent']}; }}"
        )
        self._test_btn.clicked.connect(self._test_connection)

        self._apply_btn = QPushButton("Apply")
        self._apply_btn.setFixedHeight(26)
        self._apply_btn.setStyleSheet(
            f"QPushButton {{ background: {COLORS['accent']};"
            f" color: white; border: none;"
            f" border-radius: 6px; padding: 3px 10px; font-size: 10px;"
            f" font-weight: 600; }}"
            f"QPushButton:hover {{ background: {COLORS['bg_button_hover']}; }}"
        )
        self._apply_btn.clicked.connect(self._apply_settings)

        status_row.addWidget(self._status_label, stretch=1)
        status_row.addWidget(self._test_btn)
        status_row.addWidget(self._apply_btn)
        layout.addLayout(status_row)

    def _load_current_config(self) -> None:
        """Populate UI with current provider config."""
        if not self._llm_router:
            return
        try:
            config = self._llm_router.get_current_config()
            if config["is_ollama"]:
                self._provider_combo.setCurrentIndex(1)
                self._load_ollama_models()
            else:
                self._provider_combo.setCurrentIndex(0)
        except Exception as e:
            logger.error(f"Error loading model config: {e}")

    def _on_provider_changed(self, index: int) -> None:
        """Show/hide model picker based on provider."""
        is_ollama = index == 1
        self._model_row_widget.setVisible(is_ollama)
        if is_ollama:
            self._load_ollama_models()

    def _load_ollama_models(self) -> None:
        """Populate model list from Ollama."""
        if not self._llm_router:
            return
        try:
            models = self._llm_router.get_ollama_models()
            self._model_combo.clear()
            if models:
                self._model_combo.addItems(models)
            else:
                self._model_combo.addItem("(no models found — run: ollama pull llama3.2)")
        except Exception as e:
            self._model_combo.addItem("(error fetching models)")
            logger.error(f"Error fetching Ollama models: {e}")

    def _test_connection(self) -> None:
        """Test the current connection in background."""
        if not self._llm_router:
            return
        self._test_btn.setEnabled(False)
        self._status_label.setText("○  Testing…")
        self._status_label.setStyleSheet(
            f"color: {COLORS['warning']}; font-size: 10px; background: transparent;"
        )

        self._test_thread = QThread()
        self._test_worker = ConnectionTestWorker(self._llm_router.test_connection)
        self._test_worker.moveToThread(self._test_thread)
        self._test_thread.started.connect(self._test_worker.run)
        self._test_worker.finished.connect(self._on_test_result)
        self._test_worker.finished.connect(self._test_thread.quit)
        self._test_thread.start()

    def _on_test_result(self, success: bool, error: str) -> None:
        self._test_btn.setEnabled(True)
        if success:
            self._status_label.setText("●  Connected")
            self._status_label.setStyleSheet(
                f"color: {COLORS['success']}; font-size: 10px; background: transparent;"
            )
        else:
            self._status_label.setText(f"✕  {error or 'Connection failed'}")
            self._status_label.setStyleSheet(
                f"color: {COLORS['error']}; font-size: 10px; background: transparent;"
            )

    def _apply_settings(self) -> None:
        """Apply the selected provider/model."""
        if not self._llm_router:
            return
        try:
            is_ollama = self._provider_combo.currentIndex() == 1
            if is_ollama:
                model = self._model_combo.currentText()
                if "(no models" in model or "(error" in model:
                    model = "llama3.2"
                self._llm_router.switch_to_ollama(model=model)
                self.provider_changed.emit("ollama", model)
            else:
                self._llm_router.switch_to_gemini()
                config = self._llm_router.get_current_config()
                self.provider_changed.emit("gemini", config["model"])

            self._status_label.setText("●  Settings applied")
            self._status_label.setStyleSheet(
                f"color: {COLORS['success']}; font-size: 10px; background: transparent;"
            )
        except Exception as e:
            self._status_label.setText(f"✕  {e}")
            self._status_label.setStyleSheet(
                f"color: {COLORS['error']}; font-size: 10px; background: transparent;"
            )
