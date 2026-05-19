"""
Solution view — displays AI analysis results and debug interface.

Shows problem statement, AI-generated solution with syntax
highlighting, complexity info, and debug controls.
Maps to Solutions.tsx + Debug.tsx.
"""

import logging

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QTextEdit, QScrollArea, QFrame,
    QSizePolicy,
)
from PyQt6.QtGui import QFont, QColor, QTextCharFormat, QSyntaxHighlighter

from ui.styles import COLORS
from ui.toast_notification import ToastNotification

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Syntax Highlighter (Python-aware)
# ---------------------------------------------------------------------------

class PythonHighlighter(QSyntaxHighlighter):
    """Basic Python syntax highlighter for the code block."""

    KEYWORDS = [
        "def", "class", "return", "if", "elif", "else", "for", "while",
        "import", "from", "as", "try", "except", "finally", "with",
        "lambda", "yield", "pass", "break", "continue", "raise", "not",
        "and", "or", "in", "is", "None", "True", "False", "self",
    ]

    def __init__(self, parent):
        super().__init__(parent)
        import re
        self._rules: list[tuple] = []

        def fmt(color, bold=False, italic=False):
            f = QTextCharFormat()
            f.setForeground(QColor(color))
            if bold:
                f.setFontWeight(700)
            if italic:
                f.setFontItalic(True)
            return f

        # Keywords
        kw_fmt = fmt("#c792ea", bold=True)
        for kw in self.KEYWORDS:
            self._rules.append((re.compile(rf"\b{kw}\b"), kw_fmt))

        # Strings
        self._rules.append((re.compile(r'"[^"\\]*(?:\\.[^"\\]*)*"'), fmt("#c3e88d")))
        self._rules.append((re.compile(r"'[^'\\]*(?:\\.[^'\\]*)*'"), fmt("#c3e88d")))

        # Numbers
        self._rules.append((re.compile(r"\b\d+\.?\d*\b"), fmt("#f78c6c")))

        # Comments
        self._rules.append((re.compile(r"#[^\n]*"), fmt("#546e7a", italic=True)))

        # Function/class names
        self._rules.append((re.compile(r"\bdef\s+(\w+)"), fmt("#82aaff", bold=True)))
        self._rules.append((re.compile(r"\bclass\s+(\w+)"), fmt("#ffcb6b", bold=True)))

        # Built-ins
        for builtin in ["print", "len", "range", "int", "str", "list", "dict", "set"]:
            self._rules.append((re.compile(rf"\b{builtin}\b"), fmt("#80cbc4")))

    def highlightBlock(self, text: str) -> None:
        for pattern, fmt in self._rules:
            for match in pattern.finditer(text):
                start, end = match.span()
                # If the match has a group, highlight only the group
                if match.lastindex:
                    start, end = match.span(1)
                self.setFormat(start, end - start, fmt)


# ---------------------------------------------------------------------------
# Code Block Widget
# ---------------------------------------------------------------------------

class CodeBlock(QWidget):
    """Scrollable code block with syntax highlighting and copy button."""

    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)

        # Header with label and copy button
        header = QHBoxLayout()
        lang_label = QLabel("python")
        lang_label.setStyleSheet(
            f"color: {COLORS['text_muted']}; font-size: 10px;"
            f" background: transparent;"
        )

        copy_btn = QPushButton("⎘ Copy")
        copy_btn.setFixedHeight(22)
        copy_btn.setStyleSheet(
            f"QPushButton {{ background: {COLORS['bg_card']};"
            f" color: {COLORS['text_secondary']};"
            f" border: 1px solid {COLORS['border']};"
            f" border-radius: 5px; padding: 2px 8px; font-size: 10px; }}"
            f"QPushButton:hover {{ color: {COLORS['text_primary']}; }}"
        )
        copy_btn.clicked.connect(self._copy)

        header.addWidget(lang_label)
        header.addStretch()
        header.addWidget(copy_btn)

        # Code editor (read-only)
        self._editor = QTextEdit()
        self._editor.setObjectName("code_block")
        self._editor.setReadOnly(True)
        self._editor.setFont(QFont("Cascadia Code", 11))
        self._editor.setStyleSheet(
            "QTextEdit {"
            f" background: rgba(10,10,20,0.96);"
            f" color: #e2e8f0;"
            f" border: 1px solid {COLORS['border']};"
            f" border-radius: 8px;"
            f" padding: 10px;"
            f" font-family: 'Cascadia Code','Fira Code','Consolas',monospace;"
            f" font-size: 12px; line-height: 1.6; }}"
        )
        self._editor.setMinimumHeight(80)
        self._editor.setMaximumHeight(350)

        self._highlighter = PythonHighlighter(self._editor.document())

        layout.addLayout(header)
        layout.addWidget(self._editor)

    def set_code(self, code: str) -> None:
        self._editor.setPlainText(code or "")

    def _copy(self) -> None:
        from PyQt6.QtWidgets import QApplication
        QApplication.clipboard().setText(self._editor.toPlainText())


# ---------------------------------------------------------------------------
# Solution View
# ---------------------------------------------------------------------------

class SolutionView(QWidget):
    """
    Solution display — shows problem statement and AI-generated answer.

    Signals
    -------
    back_to_queue : user clicked back/reset
    debug_requested : user wants to add more screenshots for debugging
    """

    back_to_queue = pyqtSignal()
    debug_requested = pyqtSignal()

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._problem_info: dict | None = None
        self._setup_ui()

    def _setup_ui(self) -> None:
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        # ── Toast ──
        self._toast = ToastNotification(self)

        # ── Scrollable content ──
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setStyleSheet("QScrollArea { border: none; background: transparent; }")

        content = QWidget()
        content.setStyleSheet("background: transparent;")
        layout = QVBoxLayout(content)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(10)

        # ── Top bar ──
        top_bar = QHBoxLayout()

        back_btn = QPushButton("← Reset")
        back_btn.setToolTip("Reset and go back (Ctrl+R)")
        back_btn.setFixedHeight(28)
        back_btn.setStyleSheet(
            f"QPushButton {{ background: {COLORS['bg_card']};"
            f" color: {COLORS['text_secondary']};"
            f" border: 1px solid {COLORS['border']};"
            f" border-radius: 7px; padding: 3px 10px; font-size: 11px; }}"
            f"QPushButton:hover {{ color: {COLORS['text_primary']};"
            f" border-color: {COLORS['accent']}; }}"
        )
        back_btn.clicked.connect(self.back_to_queue)

        self._status_label = QLabel("Analyzing…")
        self._status_label.setStyleSheet(
            f"color: {COLORS['accent']}; font-size: 11px;"
            f" font-weight: 600; background: transparent;"
        )

        debug_btn = QPushButton("🐛 Debug")
        debug_btn.setToolTip("Add more screenshots for debugging")
        debug_btn.setFixedHeight(28)
        debug_btn.setStyleSheet(
            f"QPushButton {{ background: {COLORS['bg_card']};"
            f" color: {COLORS['text_secondary']};"
            f" border: 1px solid {COLORS['border']};"
            f" border-radius: 7px; padding: 3px 10px; font-size: 11px; }}"
            f"QPushButton:hover {{ color: {COLORS['text_primary']}; }}"
        )
        debug_btn.clicked.connect(self.debug_requested)

        top_bar.addWidget(back_btn)
        top_bar.addStretch()
        top_bar.addWidget(self._status_label)
        top_bar.addStretch()
        top_bar.addWidget(debug_btn)

        layout.addLayout(top_bar)

        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        sep.setStyleSheet(f"color: {COLORS['separator']};")
        layout.addWidget(sep)

        # ── Problem statement ──
        self._problem_title = QLabel("ANALYSIS")
        self._problem_title.setStyleSheet(
            f"color: {COLORS['text_muted']}; font-size: 10px;"
            f" font-weight: 600; letter-spacing: 1px; background: transparent;"
        )

        self._problem_label = QLabel("Waiting for screenshot…")
        self._problem_label.setWordWrap(True)
        self._problem_label.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse
        )
        self._problem_label.setStyleSheet(
            f"color: {COLORS['text_primary']}; font-size: 12px;"
            f" line-height: 1.5; background: transparent; padding: 4px 0;"
        )
        self._problem_label.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum
        )

        layout.addWidget(self._problem_title)
        layout.addWidget(self._problem_label)

        # ── Suggested responses ──
        self._suggestions_title = QLabel("SUGGESTED RESPONSES")
        self._suggestions_title.setStyleSheet(
            f"color: {COLORS['text_muted']}; font-size: 10px;"
            f" font-weight: 600; letter-spacing: 1px; background: transparent;"
        )
        self._suggestions_title.hide()

        self._suggestions_label = QLabel()
        self._suggestions_label.setWordWrap(True)
        self._suggestions_label.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse
        )
        self._suggestions_label.setStyleSheet(
            f"color: {COLORS['text_secondary']}; font-size: 12px;"
            f" background: transparent; padding: 4px 0;"
        )
        self._suggestions_label.hide()

        layout.addWidget(self._suggestions_title)
        layout.addWidget(self._suggestions_label)

        # ── Code / solution block ──
        self._code_title = QLabel("SOLUTION")
        self._code_title.setStyleSheet(
            f"color: {COLORS['text_muted']}; font-size: 10px;"
            f" font-weight: 600; letter-spacing: 1px; background: transparent;"
        )
        self._code_title.hide()

        self._code_block = CodeBlock()
        self._code_block.hide()

        layout.addWidget(self._code_title)
        layout.addWidget(self._code_block)

        # ── Loading pulse ──
        self._loading_label = QLabel("● Analyzing screenshot with AI…")
        self._loading_label.setStyleSheet(
            f"color: {COLORS['accent']}; font-size: 11px;"
            f" background: transparent;"
        )
        self._loading_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self._loading_label)

        layout.addStretch()

        scroll.setWidget(content)
        outer.addWidget(scroll)

        # Animate loading dots
        from PyQt6.QtCore import QTimer
        self._anim_step = 0
        self._anim_timer = QTimer(self)
        self._anim_timer.timeout.connect(self._animate_loading)
        self._anim_timer.start(500)

    def _animate_loading(self) -> None:
        if not self._loading_label.isVisible():
            return
        dots = ["● Analyzing…", "●● Analyzing…", "●●● Analyzing…"]
        self._anim_step = (self._anim_step + 1) % 3
        self._loading_label.setText(dots[self._anim_step])

    # ------------------------------------------------------------------
    # Public update methods
    # ------------------------------------------------------------------

    def show_loading(self) -> None:
        """Show loading state — called when processing starts."""
        self._loading_label.show()
        self._problem_label.setText("Analyzing screenshot…")
        self._code_block.hide()
        self._code_title.hide()
        self._suggestions_label.hide()
        self._suggestions_title.hide()
        self._status_label.setText("Analyzing…")
        self._status_label.setStyleSheet(
            f"color: {COLORS['accent']}; font-size: 11px;"
            f" font-weight: 600; background: transparent;"
        )

    def show_problem(self, problem_info: dict) -> None:
        """Display extracted problem info."""
        self._problem_info = problem_info
        self._loading_label.hide()

        statement = problem_info.get("problem_statement", "No content extracted")
        self._problem_label.setText(statement)

        suggested = problem_info.get("suggested_responses", [])
        if suggested and isinstance(suggested, list):
            bullets = "\n".join(f"  • {r}" for r in suggested[:4])
            self._suggestions_label.setText(bullets)
            self._suggestions_title.show()
            self._suggestions_label.show()

        reasoning = problem_info.get("reasoning", "")
        if reasoning:
            self._status_label.setText("✓ Analysis complete")
            self._status_label.setStyleSheet(
                f"color: {COLORS['success']}; font-size: 11px;"
                f" font-weight: 600; background: transparent;"
            )

    def show_solution(self, solution_data: dict) -> None:
        """Display a generated code solution."""
        self._loading_label.hide()
        sol = solution_data.get("solution", solution_data)
        code = sol.get("code", "")

        if code:
            self._code_block.set_code(code)
            self._code_title.show()
            self._code_block.show()

        self._status_label.setText("✓ Solution ready")
        self._status_label.setStyleSheet(
            f"color: {COLORS['success']}; font-size: 11px;"
            f" font-weight: 600; background: transparent;"
        )

    def show_error(self, message: str) -> None:
        """Display an error state."""
        self._loading_label.hide()
        self._problem_label.setText(f"⚠ Error: {message}")
        self._problem_label.setStyleSheet(
            f"color: {COLORS['error']}; font-size: 12px; background: transparent;"
        )
        self._status_label.setText("✕ Failed")
        self._status_label.setStyleSheet(
            f"color: {COLORS['error']}; font-size: 11px;"
            f" font-weight: 600; background: transparent;"
        )
        self._toast.show_message("Processing Failed", message, "error")

    def show_toast(self, title: str, desc: str, variant: str = "neutral") -> None:
        self._toast.show_message(title, desc, variant)
        self._toast.move(8, 8)

    def reset(self) -> None:
        """Reset back to initial state."""
        self._anim_timer.stop()
        self._problem_label.setText("Waiting for screenshot…")
        self._problem_label.setStyleSheet(
            f"color: {COLORS['text_primary']}; font-size: 12px; background: transparent;"
        )
        self._loading_label.hide()
        self._code_block.hide()
        self._code_title.hide()
        self._suggestions_label.hide()
        self._suggestions_title.hide()
        self._status_label.setText("")
