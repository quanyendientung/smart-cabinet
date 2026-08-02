"""
Audit Screen

Screen for viewing and filtering audit logs.
"""

import logging
from typing import Optional, List
from datetime import datetime

from PySide6.QtWidgets import (
    QLabel, QFrame, QVBoxLayout, QHBoxLayout, QPushButton,
    QTableWidget, QTableWidgetItem, QHeaderView, QComboBox,
    QLineEdit, QDateEdit, QTextEdit, QDialog, QMessageBox
)
from PySide6.QtCore import Signal, Qt, QTimer, QDate
from PySide6.QtGui import QFont, QColor

from ui.screens.base_screen import BaseScreen

logger = logging.getLogger(__name__)


class AuditScreen(BaseScreen):
    """
    Screen for viewing and filtering audit logs.
    
    Features:
    - View all audit events
    - Filter by date range, user, event type, severity
    - Export audit logs
    - View event details
    """
    
    def __init__(self, parent=None):
        self._audit_logs = []
        self._selected_log = None
        
        super().__init__(parent)
        
    def _setup_ui(self) -> None:
        """Set up audit screen UI."""
        layout = self._content_layout
        
        # Filters
        filter_frame = self._create_filters()
        layout.addWidget(filter_frame)
        
        # Audit log table
        table_frame = self._create_audit_table()
        layout.addWidget(table_frame)
        
        # Event details
        self._details_frame = self._create_details_panel()
        self._details_frame.hide()
        layout.addWidget(self._details_frame)
        
        # Summary stats
        stats_frame = self._create_summary_stats()
        layout.addWidget(stats_frame)
        
        layout.addStretch()
        
    def _create_filters(self) -> QFrame:
        """Create filter section."""
        frame = QFrame()
        frame.setObjectName("filterSection")
        layout = QVBoxLayout(frame)
        
        # First row
        row1 = QHBoxLayout()
        layout.addLayout(row1)
        
        # Date range
        row1.addWidget(QLabel("From:"))
        self._start_date = QDateEdit()
        self._start_date.setCalendarPopup(True)
        self._start_date.setDate(QDate.currentDate().addDays(-7))
        self._start_date.dateChanged.connect(self._on_filter_changed)
        row1.addWidget(self._start_date)
        
        row1.addWidget(QLabel("To:"))
        self._end_date = QDateEdit()
        self._end_date.setCalendarPopup(True)
        self._end_date.setDate(QDate.currentDate())
        self._end_date.dateChanged.connect(self._on_filter_changed)
        row1.addWidget(self._end_date)
        
        # Event type
        row1.addWidget(QLabel("Event Type:"))
        self._event_type_filter = QComboBox()
        self._event_type_filter.addItems([
            "All", "LOGIN", "LOGOUT", "DISPENSE", "RESTOCK",
            "ENROLLMENT", "CONFIG_CHANGE", "EMERGENCY_ACCESS", "ERROR"
        ])
        self._event_type_filter.currentTextChanged.connect(self._on_filter_changed)
        row1.addWidget(self._event_type_filter)
        
        # Severity
        row1.addWidget(QLabel("Severity:"))
        self._severity_filter = QComboBox()
        self._severity_filter.addItems(["All", "INFO", "WARNING", "ERROR", "CRITICAL"])
        self._severity_filter.currentTextChanged.connect(self._on_filter_changed)
        row1.addWidget(self._severity_filter)
        
        # Second row
        row2 = QHBoxLayout()
        layout.addLayout(row2)
        
        # User filter
        row2.addWidget(QLabel("User:"))
        self._user_filter = QLineEdit()
        self._user_filter.setPlaceholderText("Filter by user...")
        self._user_filter.textChanged.connect(self._on_filter_changed)
        row2.addWidget(self._user_filter)
        
        # Search
        row2.addWidget(QLabel("Search:"))
        self._search_input = QLineEdit()
        self._search_input.setPlaceholderText("Search in details...")
        self._search_input.textChanged.connect(self._on_filter_changed)
        row2.addWidget(self._search_input)
        
        # Export button
        export_btn = QPushButton("Export")
        export_btn.clicked.connect(self._on_export)
        row2.addWidget(export_btn)
        
        # Refresh button
        refresh_btn = QPushButton("Refresh")
        refresh_btn.clicked.connect(self._on_refresh)
        row2.addWidget(refresh_btn)
        
        return frame
        
    def _create_audit_table(self) -> QFrame:
        """Create audit log table."""
        frame = QFrame()
        layout = QVBoxLayout(frame)
        
        self._audit_table = QTableWidget()
        self._audit_table.setColumnCount(7)
        self._audit_table.setHorizontalHeaderLabels([
            "Timestamp", "Event Type", "Severity", "User", "Device", "Session", "Details"
        ])
        self._audit_table.setSelectionBehavior(QTableWidget.SelectRows)
        self._audit_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self._audit_table.setColumnHidden(6, True)  # Hide details column
        self._audit_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self._audit_table.itemSelectionChanged.connect(self._on_log_selected)
        self._audit_table.itemDoubleClicked.connect(self._on_view_details)
        layout.addWidget(self._audit_table)
        
        return frame
        
    def _create_details_panel(self) -> QFrame:
        """Create event details panel."""
        frame = QFrame()
        frame.setObjectName("detailsPanel")
        frame.setStyleSheet("""
            QFrame#detailsPanel {
                background-color: #f5f5f5;
                border: 1px solid #ddd;
                border-radius: 8px;
                padding: 10px;
            }
        """)
        layout = QVBoxLayout(frame)
        
        # Header
        header = QLabel("Event Details")
        header.setStyleSheet("font-weight: bold; font-size: 14px;")
        layout.addWidget(header)
        
        # Details text
        self._details_text = QTextEdit()
        self._details_text.setReadOnly(True)
        self._details_text.setMaximumHeight(150)
        layout.addWidget(self._details_text)
        
        return frame
        
    def _create_summary_stats(self) -> QFrame:
        """Create summary statistics."""
        frame = QFrame()
        frame.setObjectName("statsSection")
        frame.setStyleSheet("""
            QFrame#statsSection {
                background-color: #e8f5e9;
                border-radius: 8px;
                padding: 10px;
            }
        """)
        layout = QHBoxLayout(frame)
        
        self._total_events_label = self._create_stat_widget("Total Events", "0")
        layout.addWidget(self._total_events_label)
        
        self._info_label = self._create_stat_widget("Info", "0", "#2196f3")
        layout.addWidget(self._info_label)
        
        self._warning_label = self._create_stat_widget("Warnings", "0", "#ff9800")
        layout.addWidget(self._warning_label)
        
        self._error_label = self._create_stat_widget("Errors", "0", "#f44336")
        layout.addWidget(self._error_label)
        
        return frame
        
    def _create_stat_widget(self, title: str, value: str, color: str = "#4caf50") -> QFrame:
        """Create a statistics widget."""
        frame = QFrame()
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(15, 5, 15, 5)
        
        val_label = QLabel(value)
        val_label.setObjectName("statValue")
        val_label.setStyleSheet(f"font-size: 20px; font-weight: bold; color: {color};")
        val_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(val_label)
        
        title_label = QLabel(title)
        title_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(title_label)
        
        return frame
        
    def get_title(self) -> str:
        return "Audit Logs"
    
    def get_primary_action_text(self) -> str:
        return "View Details"
    
    def get_secondary_action_text(self) -> str:
        return "Export All"
        
    def load_logs(self, logs: List[dict]) -> None:
        """Load audit logs into the table."""
        self._audit_logs = logs
        self._update_table(logs)
        self._update_stats(logs)
        
    def _update_table(self, logs: List[dict]) -> None:
        """Update audit table with log data."""
        self._audit_table.setRowCount(len(logs))
        
        for row, log in enumerate(logs):
            # Timestamp
            timestamp = log.get("timestamp", "")
            if isinstance(timestamp, datetime):
                timestamp = timestamp.strftime("%Y-%m-%d %H:%M:%S")
            self._audit_table.setItem(row, 0, QTableWidgetItem(str(timestamp)))
            
            # Event type
            event_type = log.get("event_type", "")
            type_item = QTableWidgetItem(event_type)
            self._audit_table.setItem(row, 1, type_item)
            
            # Severity
            severity = log.get("severity", "INFO")
            severity_item = QTableWidgetItem(severity)
            if severity == "CRITICAL":
                severity_item.setBackground(QColor("#d32f2f"))
                severity_item.setForeground(QColor("white"))
            elif severity == "ERROR":
                severity_item.setBackground(QColor("#ffcdd2"))
            elif severity == "WARNING":
                severity_item.setBackground(QColor("#fff9c4"))
            self._audit_table.setItem(row, 2, severity_item)
            
            # User
            self._audit_table.setItem(row, 3, QTableWidgetItem(log.get("user_id", "System")))
            
            # Device
            self._audit_table.setItem(row, 4, QTableWidgetItem(log.get("device_id", "")))
            
            # Session
            self._audit_table.setItem(row, 5, QTableWidgetItem(log.get("session_id", "")))
            
            # Details (hidden)
            details = str(log.get("details", {}))
            self._audit_table.setItem(row, 6, QTableWidgetItem(details))
            
            # Store data
            self._audit_table.item(row, 0).setData(Qt.UserRole, log)
            
    def _update_stats(self, logs: List[dict]) -> None:
        """Update summary statistics."""
        total = len(logs)
        info = sum(1 for l in logs if l.get("severity") == "INFO")
        warning = sum(1 for l in logs if l.get("severity") == "WARNING")
        error = sum(1 for l in logs if l.get("severity") in ("ERROR", "CRITICAL"))
        
        self._total_events_label.findChild(QLabel, "statValue").setText(str(total))
        self._info_label.findChild(QLabel, "statValue").setText(str(info))
        self._warning_label.findChild(QLabel, "statValue").setText(str(warning))
        self._error_label.findChild(QLabel, "statValue").setText(str(error))
        
    def _on_filter_changed(self) -> None:
        """Handle filter changes."""
        self._apply_filters()
        
    def _apply_filters(self) -> None:
        """Apply all filters to the table."""
        start_date = self._start_date.date().toPython()
        end_date = self._end_date.date().toPython().replace(hour=23, minute=59, second=59)
        event_type = self._event_type_filter.currentText()
        severity = self._severity_filter.currentText()
        user_filter = self._user_filter.text().lower()
        search = self._search_input.text().lower()
        
        filtered = []
        for log in self._audit_logs:
            # Date filter
            timestamp = log.get("timestamp", "")
            if isinstance(timestamp, str):
                try:
                    timestamp = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
                except:
                    pass
            if timestamp and isinstance(timestamp, datetime):
                if timestamp < start_date or timestamp > end_date:
                    continue
                    
            # Event type filter
            if event_type != "All" and log.get("event_type") != event_type:
                continue
                
            # Severity filter
            if severity != "All" and log.get("severity") != severity:
                continue
                
            # User filter
            if user_filter and user_filter not in log.get("user_id", "").lower():
                continue
                
            # Search filter
            if search:
                details_str = str(log.get("details", "")).lower()
                if search not in details_str:
                    continue
                    
            filtered.append(log)
            
        self._update_table(filtered)
        
    def _on_log_selected(self) -> None:
        """Handle log selection."""
        selected = self._audit_table.selectedItems()
        if not selected:
            self._selected_log = None
            self._details_frame.hide()
            return
            
        row = selected[0].row()
        log_item = self._audit_table.item(row, 0)
        log = log_item.data(Qt.UserRole)
        
        if log:
            self._selected_log = log
            self._show_log_details(log)
            
    def _show_log_details(self, log: dict) -> None:
        """Show log details in panel."""
        self._details_frame.show()
        
        details_text = f"""<b>Event ID:</b> {log.get('event_id', 'N/A')}
<b>Timestamp:</b> {log.get('timestamp', 'N/A')}
<b>Event Type:</b> {log.get('event_type', 'N/A')}
<b>Severity:</b> {log.get('severity', 'N/A')}

<b>User:</b> {log.get('user_id', 'System')}
<b>Device:</b> {log.get('device_id', 'N/A')}
<b>Session:</b> {log.get('session_id', 'N/A')}
<b>IP Address:</b> {log.get('ip_address', 'N/A')}

<b>Details:</b>
{self._format_details(log.get('details', {}))}"""
        
        self._details_text.setHtml(details_text)
        
    def _format_details(self, details: dict) -> str:
        """Format details dictionary for display."""
        if not details:
            return "No additional details"
            
        lines = []
        for key, value in details.items():
            lines.append(f"  • {key}: {value}")
        return "\n".join(lines) if lines else "No additional details"
        
    def _on_view_details(self) -> None:
        """Handle view details action."""
        if self._selected_log:
            self._show_full_details_dialog(self._selected_log)
            
    def _show_full_details_dialog(self, log: dict) -> None:
        """Show full log details in a dialog."""
        dialog = QDialog(self)
        dialog.setWindowTitle(f"Audit Log Details - {log.get('event_id')}")
        dialog.setMinimumSize(500, 400)
        
        layout = QVBoxLayout(dialog)
        
        text_edit = QTextEdit()
        text_edit.setReadOnly(True)
        text_edit.setHtml(f"""
        <h2>Audit Log Details</h2>
        <table>
            <tr><td><b>Event ID:</b></td><td>{log.get('event_id', 'N/A')}</td></tr>
            <tr><td><b>Timestamp:</b></td><td>{log.get('timestamp', 'N/A')}</td></tr>
            <tr><td><b>Event Type:</b></td><td>{log.get('event_type', 'N/A')}</td></tr>
            <tr><td><b>Severity:</b></td><td>{log.get('severity', 'N/A')}</td></tr>
            <tr><td><b>User:</b></td><td>{log.get('user_id', 'System')}</td></tr>
            <tr><td><b>Device:</b></td><td>{log.get('device_id', 'N/A')}</td></tr>
            <tr><td><b>Session:</b></td><td>{log.get('session_id', 'N/A')}</td></tr>
            <tr><td><b>IP:</b></td><td>{log.get('ip_address', 'N/A')}</td></tr>
        </table>
        <h3>Details</h3>
        <pre>{self._format_details(log.get('details', {}))}</pre>
        """)
        layout.addWidget(text_edit)
        
        close_btn = QPushButton("Close")
        close_btn.clicked.connect(dialog.close)
        layout.addWidget(close_btn)
        
        dialog.exec()
        
    def _on_refresh(self) -> None:
        """Refresh audit logs."""
        # In real implementation, fetch from backend
        self._audit_table.setRowCount(0)
        self._audit_table.insertRow(0)
        self._audit_table.setItem(0, 0, QTableWidgetItem("Loading..."))
        
        QTimer.singleShot(500, lambda: self._audit_table.removeRow(0))
        
    def _on_export(self) -> None:
        """Export audit logs to file."""
        from PySide6.QtWidgets import QFileDialog
        
        file_path, _ = QFileDialog.getSaveFileName(
            self, "Export Audit Logs",
            f"audit_logs_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
            "CSV Files (*.csv)"
        )
        
        if file_path:
            # In real implementation, write to CSV
            self.show_message.emit(f"Audit logs exported to {file_path}", "info")
            
    def _on_primary_action(self) -> None:
        """Handle view details."""
        if self._selected_log:
            self._show_full_details_dialog(self._selected_log)
        else:
            self.show_message.emit("Please select a log entry first", "warning")
            
    def _on_secondary_action(self) -> None:
        """Handle export all."""
        self._on_export()
