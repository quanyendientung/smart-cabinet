"""
Base Screen

Base class for all UI screens with common functionality.
"""

import logging
from abc import ABC, abstractmethod

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QFrame, QSizePolicy
)
from PySide6.QtCore import Signal, Qt, QSize
from PySide6.QtGui import QFont, QIcon, QPalette, QColor


logger = logging.getLogger(__name__)


class BaseScreen(QWidget, ABC):
    """
    Abstract base class for all screens.
    
    Provides common functionality like navigation, styling, and signals.
    """
    
    # Signals
    navigate_back = Signal()
    navigate_to = Signal(str)  # screen_name
    show_message = Signal(str, str)  # message, message_type
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup_base_ui()
        self._setup_ui()
        
    def _setup_base_ui(self) -> None:
        """Set up base UI components."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(15)
        
        # Header
        self._header = self._create_header()
        layout.addWidget(self._header)
        
        # Content
        self._content = QWidget()
        self._content_layout = QVBoxLayout(self._content)
        self._content_layout.setSpacing(10)
        layout.addWidget(self._content)
        
        # Footer with navigation
        self._footer = self._create_footer()
        layout.addWidget(self._footer)
        
    @abstractmethod
    def _setup_ui(self) -> None:
        """Set up screen-specific UI. Implement in subclasses."""
        pass
        
    def _create_header(self) -> QFrame:
        """Create screen header with title and actions."""
        frame = QFrame()
        frame.setObjectName("header")
        layout = QHBoxLayout(frame)
        
        # Back button
        self._back_btn = QPushButton("← Back")
        self._back_btn.setObjectName("backButton")
        self._back_btn.clicked.connect(self._on_back)
        layout.addWidget(self._back_btn)
        
        # Title
        self._title_label = QLabel(self.get_title())
        self._title_label.setObjectName("screenTitle")
        font = QFont()
        font.setPointSize(18)
        font.setBold(True)
        self._title_label.setFont(font)
        layout.addWidget(self._title_label)
        
        layout.addStretch()
        
        # Help/info button
        self._info_btn = QPushButton("ℹ")
        self._info_btn.setObjectName("infoButton")
        self._info_btn.setFixedSize(40, 40)
        self._info_btn.clicked.connect(self._on_info)
        layout.addWidget(self._info_btn)
        
        return frame
        
    def _create_footer(self) -> QFrame:
        """Create footer with navigation buttons."""
        frame = QFrame()
        frame.setObjectName("footer")
        layout = QHBoxLayout(frame)
        
        layout.addStretch()
        
        # Primary action button
        self._primary_btn = QPushButton(self.get_primary_action_text())
        self._primary_btn.setObjectName("primaryButton")
        self._primary_btn.clicked.connect(self._on_primary_action)
        layout.addWidget(self._primary_btn)
        
        # Secondary action button
        secondary_text = self.get_secondary_action_text()
        if secondary_text:
            self._secondary_btn = QPushButton(secondary_text)
            self._secondary_btn.setObjectName("secondaryButton")
            self._secondary_btn.clicked.connect(self._on_secondary_action)
            layout.addWidget(self._secondary_btn)
        else:
            self._secondary_btn = None
        
        return frame
        
    def get_title(self) -> str:
        """Get screen title. Override in subclasses."""
        return "Screen"
    
    def get_primary_action_text(self) -> str:
        """Get primary action button text."""
        return "Continue"
    
    def get_secondary_action_text(self) -> str:
        """Get secondary action button text. Return empty string to hide."""
        return ""
    
    def set_title(self, title: str) -> None:
        """Set screen title."""
        self._title_label.setText(title)
        
    def update_content(self) -> None:
        """Refresh screen content. Override in subclasses."""
        pass
    
    # Signal handlers
    def _on_back(self) -> None:
        """Handle back button click."""
        self.navigate_back.emit()
        
    def _on_primary_action(self) -> None:
        """Handle primary action. Override in subclasses."""
        pass
        
    def _on_secondary_action(self) -> None:
        """Handle secondary action. Override in subclasses."""
        pass
        
    def _on_info(self) -> None:
        """Handle info button click. Show help."""
        pass


class ConfirmationDialog(QWidget):
    """Reusable confirmation dialog."""
    
    confirmed = Signal()
    cancelled = Signal()
    
    def __init__(self, title: str, message: str, confirm_text: str = "Confirm", parent=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setMinimumWidth(400)
        
        layout = QVBoxLayout(self)
        
        # Message
        msg_label = QLabel(message)
        msg_label.setWordWrap(True)
        msg_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(msg_label)
        
        # Buttons
        btn_layout = QHBoxLayout()
        layout.addLayout(btn_layout)
        
        cancel_btn = QPushButton("Cancel")
        cancel_btn.clicked.connect(self._on_cancel)
        btn_layout.addWidget(cancel_btn)
        
        confirm_btn = QPushButton(confirm_text)
        confirm_btn.setObjectName("primaryButton")
        confirm_btn.clicked.connect(self._on_confirm)
        btn_layout.addWidget(confirm_btn)
        
    def _on_confirm(self) -> None:
        self.confirmed.emit()
        self.close()
        
    def _on_cancel(self) -> None:
        self.cancelled.emit()
        self.close()
