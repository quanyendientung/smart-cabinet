"""
Main Window

Main application window for the Smart Cabinet UI.
"""

import logging
from typing import Optional, List

from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QStatusBar, QMenuBar, QMenu,
    QStackedWidget, QMessageBox
)
from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QAction


logger = logging.getLogger(__name__)


class MainWindow(QMainWindow):
    """
    Main window for Smart Cabinet application.
    
    Provides the primary UI for authentication and cabinet control.
    """
    
    # Signals
    screen_changed = Signal(str)
    user_logged_in = Signal(dict)
    user_logged_out = Signal()
    
    def __init__(self, app_controller=None):
        """
        Initialize main window.
        
        Args:
            app_controller: Application controller instance
        """
        super().__init__()
        
        self._controller = app_controller
        self._logged_in_user = None
        self._current_screen = "login"
        
        self._setup_ui()
        self._setup_menu()
        self._setup_status_bar()
        self._connect_signals()
        
        # Show login screen
        self.show_login_screen()
    
    def _setup_ui(self) -> None:
        """Set up the main UI layout."""
        self.setWindowTitle("Smart Cabinet - Edge Controller")
        self.setMinimumSize(1024, 768)
        
        # Central widget with stacked layout
        central = QWidget()
        self.setCentralWidget(central)
        
        layout = QVBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # Stacked widget for screens
        self._stacked_widget = QStackedWidget()
        layout.addWidget(self._stacked_widget)
        
        # Create screens
        self._login_screen = self._create_login_screen()
        self._dashboard_screen = self._create_dashboard_screen()
        
        self._stacked_widget.addWidget(self._login_screen)
        self._stacked_widget.addWidget(self._dashboard_screen)
    
    def _create_login_screen(self) -> QWidget:
        """Create login screen widget."""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setAlignment(Qt.AlignCenter)
        
        # Title
        title = QLabel("Smart Cabinet")
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet("font-size: 32px; font-weight: bold; color: #1976d2;")
        layout.addWidget(title)
        
        subtitle = QLabel("Intelligent Automated Medication Dispensing")
        subtitle.setAlignment(Qt.AlignCenter)
        subtitle.setStyleSheet("font-size: 16px; color: #666;")
        layout.addWidget(subtitle)
        
        layout.addSpacing(50)
        
        # Login options
        options_frame = QWidget()
        options_frame.setObjectName("loginOptions")
        options_frame.setStyleSheet("""
            QWidget#loginOptions {
                background-color: #f5f5f5;
                border-radius: 10px;
                padding: 30px;
                min-width: 400px;
            }
        """)
        options_layout = QVBoxLayout(options_frame)
        
        prompt = QLabel("Authenticate to Continue")
        prompt.setAlignment(Qt.AlignCenter)
        prompt.setStyleSheet("font-size: 18px; font-weight: bold;")
        options_layout.addWidget(prompt)
        
        options_layout.addSpacing(20)
        
        # RFID Login
        rfid_btn = QPushButton("🔐 Login with RFID Card")
        rfid_btn.setObjectName("primaryButton")
        rfid_btn.setMinimumHeight(50)
        rfid_btn.clicked.connect(self._on_rfid_login)
        options_layout.addWidget(rfid_btn)
        
        # Face Login
        face_btn = QPushButton("👤 Login with Face Recognition")
        face_btn.setMinimumHeight(50)
        face_btn.clicked.connect(self._on_face_login)
        options_layout.addWidget(face_btn)
        
        # Demo Login
        demo_btn = QPushButton("🔓 Demo Login (No Hardware)")
        demo_btn.setMinimumHeight(40)
        demo_btn.clicked.connect(self._on_demo_login)
        options_layout.addWidget(demo_btn)
        
        layout.addWidget(options_frame)
        
        # Version info
        version = QLabel("Version 1.0.0")
        version.setAlignment(Qt.AlignCenter)
        version.setStyleSheet("color: #999; margin-top: 50px;")
        layout.addWidget(version)
        
        return widget
    
    def _create_dashboard_screen(self) -> QWidget:
        """Create dashboard screen widget."""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # Header
        header = self._create_header()
        layout.addWidget(header)
        
        # Dashboard content
        content = QWidget()
        content_layout = QVBoxLayout(content)
        
        # Welcome message
        self._welcome_label = QLabel("Welcome")
        self._welcome_label.setStyleSheet("font-size: 24px; font-weight: bold; color: #333;")
        content_layout.addWidget(self._welcome_label)
        
        self._user_info_label = QLabel()
        self._user_info_label.setStyleSheet("font-size: 14px; color: #666;")
        content_layout.addWidget(self._user_info_label)
        
        content_layout.addSpacing(30)
        
        # Quick actions grid
        actions_label = QLabel("Quick Actions")
        actions_label.setStyleSheet("font-size: 18px; font-weight: bold;")
        content_layout.addWidget(actions_label)
        
        self._actions_widget = QWidget()
        self._actions_layout = QHBoxLayout(self._actions_widget)
        self._actions_layout.setSpacing(20)
        content_layout.addWidget(self._actions_widget)
        
        # Stats section
        content_layout.addSpacing(30)
        stats_label = QLabel("System Status")
        stats_label.setStyleSheet("font-size: 18px; font-weight: bold;")
        content_layout.addWidget(stats_label)
        
        self._stats_widget = QWidget()
        self._stats_layout = QHBoxLayout(self._stats_widget)
        content_layout.addWidget(self._stats_widget)
        
        content_layout.addStretch()
        
        layout.addWidget(content)
        
        return widget
    
    def _create_header(self) -> QWidget:
        """Create dashboard header."""
        header = QWidget()
        header.setObjectName("dashboardHeader")
        header.setStyleSheet("""
            QWidget#dashboardHeader {
                background-color: #1976d2;
                padding: 15px;
            }
        """)
        layout = QHBoxLayout(header)
        
        # Title
        title = QLabel("Smart Cabinet")
        title.setStyleSheet("font-size: 20px; font-weight: bold; color: white;")
        layout.addWidget(title)
        
        layout.addStretch()
        
        # Status
        self._connection_status = QLabel("● Connected")
        self._connection_status.setStyleSheet("color: #81c784; font-weight: bold;")
        layout.addWidget(self._connection_status)
        
        # User menu
        self._user_menu_btn = QPushButton("👤 User")
        self._user_menu_btn.setStyleSheet("""
            QPushButton {
                background-color: rgba(255,255,255,0.2);
                color: white;
                border: none;
                padding: 8px 16px;
                border-radius: 5px;
            }
            QPushButton:hover {
                background-color: rgba(255,255,255,0.3);
            }
        """)
        self._user_menu_btn.clicked.connect(self._show_user_menu)
        layout.addWidget(self._user_menu_btn)
        
        # Logout button
        logout_btn = QPushButton("Logout")
        logout_btn.setStyleSheet("""
            QPushButton {
                background-color: #d32f2f;
                color: white;
                border: none;
                padding: 8px 16px;
                border-radius: 5px;
            }
            QPushButton:hover {
                background-color: #c62828;
            }
        """)
        logout_btn.clicked.connect(self._on_logout)
        layout.addWidget(logout_btn)
        
        return header
    
    def _setup_menu(self) -> None:
        """Set up menu bar."""
        menubar = self.menuBar()
        
        # File menu
        file_menu = menubar.addMenu("&File")
        
        exit_action = QAction("E&xit", self)
        exit_action.setShortcut("Ctrl+Q")
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)
        
        # Admin menu
        admin_menu = menubar.addMenu("&Admin")
        
        users_action = QAction("&User Management", self)
        users_action.triggered.connect(self._on_user_management)
        admin_menu.addAction(users_action)
        
        logs_action = QAction("&Audit Logs", self)
        logs_action.triggered.connect(self._on_audit_logs)
        admin_menu.addAction(logs_action)
        
        # Help menu
        help_menu = menubar.addMenu("&Help")
        
        about_action = QAction("&About", self)
        about_action.triggered.connect(self._on_about)
        help_menu.addAction(about_action)
    
    def _setup_status_bar(self) -> None:
        """Set up status bar."""
        self._statusbar = QStatusBar()
        self.setStatusBar(self._statusbar)
        
        # Time display
        self._time_label = QLabel()
        self._statusbar.addPermanentWidget(self._time_label)
        
        # Update time
        self._timer = QTimer()
        self._timer.timeout.connect(self._update_time)
        self._timer.start(1000)
        self._update_time()
    
    def _update_time(self) -> None:
        """Update time display."""
        from datetime import datetime
        self._time_label.setText(datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    
    def _connect_signals(self) -> None:
        """Connect internal signals."""
        pass  # Placeholder for signal connections
    
    def show_login_screen(self) -> None:
        """Show the login screen."""
        self._current_screen = "login"
        self._stacked_widget.setCurrentIndex(0)
        self.screen_changed.emit("login")
    
    def show_dashboard(self, user) -> None:
        """Show main dashboard."""
        self._logged_in_user = user
        self._current_screen = "dashboard"
        
        # Update user info
        self._welcome_label.setText(f"Welcome, {user.full_name}")
        self._user_info_label.setText(f"Role: {user.role.name if hasattr(user.role, 'name') else user.role} | Department: {getattr(user, 'department', 'N/A')}")
        self._user_menu_btn.setText(f"👤 {user.full_name}")
        
        # Update quick actions based on role
        self._update_quick_actions(user)
        
        # Update stats
        self._update_dashboard_stats()
        
        # Switch to dashboard
        self._stacked_widget.setCurrentIndex(1)
        self.screen_changed.emit("dashboard")
        self.user_logged_in.emit({"user_id": user.user_id, "role": str(user.role)})
    
    def _update_quick_actions(self, user) -> None:
        """Update quick action buttons based on user role."""
        # Clear existing buttons
        while self._actions_layout.count():
            item = self._actions_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        
        # Define action buttons
        actions = [
            ("Dispense", "💊", self._on_dispense),
            ("Inventory", "📦", self._on_inventory),
            ("Audit Logs", "📋", self._on_audit_logs),
        ]
        
        # Add role-specific actions
        if hasattr(user.role, 'can_restock') and user.role.can_restock():
            actions.insert(2, ("Restock", "📥", self._on_restock))
        
        if hasattr(user.role, 'can_authorize_controlled') and user.role.can_authorize_controlled():
            actions.insert(3, ("Enroll User", "👤", self._on_enroll_user))
        
        # Create action buttons
        for text, icon, handler in actions:
            btn = self._create_action_button(text, icon, handler)
            self._actions_layout.addWidget(btn)
    
    def _create_action_button(self, text: str, icon: str, handler) -> QPushButton:
        """Create an action button."""
        btn = QPushButton(f"{icon}\n{text}")
        btn.setObjectName("actionButton")
        btn.setMinimumHeight(100)
        btn.setMinimumWidth(120)
        btn.clicked.connect(handler)
        btn.setStyleSheet("""
            QPushButton#actionButton {
                background-color: #e3f2fd;
                border: 2px solid #1976d2;
                border-radius: 10px;
                padding: 10px;
                font-size: 14px;
            }
            QPushButton#actionButton:hover {
                background-color: #bbdefb;
            }
        """)
        return btn
    
    def _update_dashboard_stats(self) -> None:
        """Update dashboard statistics."""
        # Clear existing stats
        while self._stats_layout.count():
            item = self._stats_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        
        # Add stat widgets
        stats = [
            ("Orders Today", "12", "#4caf50"),
            ("Dispensed", "45", "#2196f3"),
            ("Low Stock", "3", "#ff9800"),
            ("Alerts", "0", "#f44336"),
        ]
        
        for label, value, color in stats:
            stat = self._create_stat_widget(label, value, color)
            self._stats_layout.addWidget(stat)
    
    def _create_stat_widget(self, label: str, value: str, color: str) -> QWidget:
        """Create a statistics widget."""
        widget = QWidget()
        widget.setObjectName("statWidget")
        widget.setStyleSheet("""
            QWidget#statWidget {
                background-color: white;
                border-radius: 8px;
                padding: 15px;
                min-width: 150px;
            }
        """)
        layout = QVBoxLayout(widget)
        
        val = QLabel(value)
        val.setStyleSheet(f"font-size: 28px; font-weight: bold; color: {color};")
        val.setAlignment(Qt.AlignCenter)
        layout.addWidget(val)
        
        lbl = QLabel(label)
        lbl.setStyleSheet("color: #666; font-size: 12px;")
        lbl.setAlignment(Qt.AlignCenter)
        layout.addWidget(lbl)
        
        return widget
    
    def show_message(self, message: str, message_type: str = "info") -> None:
        """Show a message to the user."""
        color_map = {
            "info": ("#2196f3", "Information"),
            "success": ("#4caf50", "Success"),
            "warning": ("#ff9800", "Warning"),
            "error": ("#f44336", "Error"),
        }
        color, title = color_map.get(message_type, ("#666", ""))
        
        self._statusbar.showMessage(message)
        
        msg = QMessageBox(self)
        msg.setWindowTitle(title)
        msg.setText(message)
        msg.setIcon({
            "info": QMessageBox.Information,
            "success": QMessageBox.Information,
            "warning": QMessageBox.Warning,
            "error": QMessageBox.Critical,
        }.get(message_type, QMessageBox.NoIcon))
        msg.exec()
    
    # Event handlers
    
    def _on_demo_login(self) -> None:
        """Handle demo login button."""
        from domain.enums.user_role import UserRole
        from domain.entities.user import User
        from domain.enums.entity_status import EntityStatus
        
        demo_user = User(
            user_id="demo-001",
            employee_code="DEMO001",
            full_name="Demo User",
            role=UserRole.NURSE,
            status=EntityStatus.ACTIVE,
            can_authorize_controlled=False,
            department="ICU"
        )
        self.show_dashboard(demo_user)
    
    def _on_rfid_login(self) -> None:
        """Handle RFID login."""
        self.show_message("Please scan RFID card on the reader", "info")
        # In real implementation, this would trigger RFID scan
    
    def _on_face_login(self) -> None:
        """Handle face recognition login."""
        self.show_message("Position face in front of camera", "info")
        # In real implementation, this would trigger face recognition
    
    def _on_logout(self) -> None:
        """Handle logout."""
        reply = QMessageBox.question(
            self, "Logout",
            "Are you sure you want to logout?",
            QMessageBox.Yes | QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            self._logged_in_user = None
            self.user_logged_out.emit()
            self.show_login_screen()
    
    def _on_dispense(self) -> None:
        """Handle dispense action."""
        self.show_message("Opening Dispense screen...", "info")
    
    def _on_inventory(self) -> None:
        """Handle inventory action."""
        self.show_message("Opening Inventory screen...", "info")
    
    def _on_restock(self) -> None:
        """Handle restock action."""
        self.show_message("Opening Restock screen...", "info")
    
    def _on_enroll_user(self) -> None:
        """Handle enroll user action."""
        self.show_message("Opening Enrollment screen...", "info")
    
    def _on_user_management(self) -> None:
        """Handle user management."""
        self.show_message("User Management - Admin access required", "info")
    
    def _on_audit_logs(self) -> None:
        """Handle audit logs."""
        self.show_message("Opening Audit Logs...", "info")
    
    def _show_user_menu(self) -> None:
        """Show user menu."""
        if self._logged_in_user:
            menu = QMenu(self)
            menu.addAction(f"User: {self._logged_in_user.full_name}")
            menu.addAction(f"Role: {self._logged_in_user.role.name if hasattr(self._logged_in_user.role, 'name') else self._logged_in_user.role}")
            menu.addSeparator()
            menu.addAction("Profile Settings", self._on_profile_settings)
            menu.addAction("Logout", self._on_logout)
            menu.exec()
    
    def _on_profile_settings(self) -> None:
        """Handle profile settings."""
        self.show_message("Profile settings - coming soon", "info")
    
    def _on_about(self) -> None:
        """Handle about."""
        QMessageBox.about(
            self,
            "About Smart Cabinet",
            "Smart Cabinet Edge Controller\n\n"
            "Version 1.0.0\n\n"
            "Intelligent Automated Medication Dispensing Cabinet\n\n"
            "© 2026 Smart Cabinet Team"
        )
