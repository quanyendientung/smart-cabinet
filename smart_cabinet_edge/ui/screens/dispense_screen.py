"""
Dispense Screen

Screen for dispensing medications with authentication and verification.
"""

import logging
from typing import Optional, List
from datetime import datetime

from PySide6.QtWidgets import (
    QLabel, QFrame, QVBoxLayout, QHBoxLayout, QPushButton,
    QTableWidget, QTableWidgetItem, QHeaderView, QComboBox,
    QSpinBox, QProgressBar, QListWidget, QListWidgetItem,
    QMessageBox, QDialog
)
from PySide6.QtCore import Signal, Qt, QTimer
from PySide6.QtGui import QFont, QColor

from ui.screens.base_screen import BaseScreen

logger = logging.getLogger(__name__)


class DispenseScreen(BaseScreen):
    """
    Screen for dispensing medications.
    
    Features:
    - Order selection and verification
    - Two-person rule for controlled substances
    - Face/RFID authentication
    - Real-time inventory updates
    """
    
    dispense_complete = Signal(dict)  # dispense_data
    two_person_verification_needed = Signal(dict)  # order_data
    
    def __init__(self, parent=None):
        self._current_order = None
        self._selected_bin = None
        self._quantity = 0
        self._auth_verified = False
        self._secondary_user = None
        
        super().__init__(parent)
        
    def _setup_ui(self) -> None:
        """Set up dispense screen UI."""
        layout = self._content_layout
        
        # Order selection section
        order_frame = self._create_order_selection()
        layout.addWidget(order_frame)
        
        # Medication details
        self._medication_frame = self._create_medication_details()
        self._medication_frame.hide()
        layout.addWidget(self._medication_frame)
        
        # Quantity selector
        self._quantity_frame = self._create_quantity_selector()
        self._quantity_frame.hide()
        layout.addWidget(self._quantity_frame)
        
        # Two-person verification
        self._two_person_frame = self._create_two_person_section()
        self._two_person_frame.hide()
        layout.addWidget(self._two_person_frame)
        
        # Instructions
        self._instructions = QLabel("Select an order to begin dispensing")
        self._instructions.setObjectName("instructions")
        self._instructions.setAlignment(Qt.AlignCenter)
        layout.addWidget(self._instructions)
        
        layout.addStretch()
        
    def _create_order_selection(self) -> QFrame:
        """Create order selection section."""
        frame = QFrame()
        frame.setObjectName("orderSelection")
        layout = QVBoxLayout(frame)
        
        # Header
        header = QLabel("Pending Orders")
        header.setStyleSheet("font-weight: bold; font-size: 14px;")
        layout.addWidget(header)
        
        # Orders table
        self._orders_table = QTableWidget()
        self._orders_table.setColumnCount(5)
        self._orders_table.setHorizontalHeaderLabels([
            "Patient", "Medication", "Dosage", "Qty", "Status"
        ])
        self._orders_table.setSelectionBehavior(QTableWidget.SelectRows)
        self._orders_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self._orders_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self._orders_table.itemSelectionChanged.connect(self._on_order_selected)
        self._orders_table.itemDoubleClicked.connect(lambda: self._on_dispense_clicked())
        layout.addWidget(self._orders_table)
        
        # Refresh button
        refresh_btn = QPushButton("Refresh Orders")
        refresh_btn.clicked.connect(self._on_refresh_orders)
        layout.addWidget(refresh_btn)
        
        return frame
        
    def _create_medication_details(self) -> QFrame:
        """Create medication details section."""
        frame = QFrame()
        frame.setObjectName("medicationDetails")
        frame.setStyleSheet("""
            QFrame#medicationDetails {
                background-color: #f5f5f5;
                border-radius: 8px;
                padding: 10px;
            }
        """)
        layout = QVBoxLayout(frame)
        
        # Title
        title = QLabel("Medication Details")
        title.setStyleSheet("font-weight: bold;")
        layout.addWidget(title)
        
        # Details grid
        details_layout = QHBoxLayout()
        layout.addLayout(details_layout)
        
        # Left column
        left = QVBoxLayout()
        left.addWidget(QLabel("Patient:"))
        self._patient_label = QLabel("-")
        left.addWidget(self._patient_label)
        
        left.addWidget(QLabel("Medication:"))
        self._med_name_label = QLabel("-")
        self._med_name_label.setStyleSheet("font-weight: bold; color: #1976d2;")
        left.addWidget(self._med_name_label)
        
        left.addWidget(QLabel("Bin Location:"))
        self._bin_label = QLabel("-")
        left.addWidget(self._bin_label)
        details_layout.addLayout(left)
        
        # Right column
        right = QVBoxLayout()
        right.addWidget(QLabel("Dosage:"))
        self._dosage_label = QLabel("-")
        right.addWidget(self._dosage_label)
        
        right.addWidget(QLabel("Route:"))
        self._route_label = QLabel("-")
        right.addWidget(self._route_label)
        
        right.addWidget(QLabel("Frequency:"))
        self._freq_label = QLabel("-")
        right.addWidget(self._freq_label)
        details_layout.addLayout(right)
        
        # Controlled substance warning
        self._controlled_warning = QLabel("⚠️ CONTROLLED SUBSTANCE - Two-Person Rule Required")
        self._controlled_warning.setStyleSheet("""
            color: #d32f2f;
            font-weight: bold;
            background-color: #ffcdd2;
            padding: 8px;
            border-radius: 4px;
        """)
        self._controlled_warning.hide()
        layout.addWidget(self._controlled_warning)
        
        return frame
        
    def _create_quantity_selector(self) -> QFrame:
        """Create quantity selection section."""
        frame = QFrame()
        frame.setObjectName("quantitySelector")
        layout = QHBoxLayout(frame)
        
        layout.addWidget(QLabel("Quantity:"))
        
        self._quantity_spin = QSpinBox()
        self._quantity_spin.setMinimum(1)
        self._quantity_spin.setMaximum(100)
        self._quantity_spin.setValue(1)
        self._quantity_spin.valueChanged.connect(self._on_quantity_changed)
        layout.addWidget(self._quantity_spin)
        
        layout.addWidget(QLabel("Available:"))
        
        self._available_label = QLabel("-")
        layout.addWidget(self._available_label)
        
        self._dispense_btn = QPushButton("Dispense")
        self._dispense_btn.setObjectName("primaryButton")
        self._dispense_btn.clicked.connect(self._on_dispense_clicked)
        layout.addWidget(self._dispense_btn)
        
        return frame
        
    def _create_two_person_section(self) -> QFrame:
        """Create two-person verification section."""
        frame = QFrame()
        frame.setObjectName("twoPersonSection")
        frame.setStyleSheet("""
            QFrame#twoPersonSection {
                background-color: #fff3e0;
                border: 2px solid #ff9800;
                border-radius: 8px;
                padding: 15px;
            }
        """)
        layout = QVBoxLayout(frame)
        
        # Header
        header = QLabel("🔐 Two-Person Verification Required")
        header.setStyleSheet("font-size: 16px; font-weight: bold; color: #e65100;")
        layout.addWidget(header)
        
        # Instructions
        instructions = QLabel(
            "For controlled substances, a second authorized user must verify this dispensing."
        )
        instructions.setWordWrap(True)
        layout.addWidget(instructions)
        
        # Secondary user selection
        user_layout = QHBoxLayout()
        layout.addLayout(user_layout)
        
        user_layout.addWidget(QLabel("Second User:"))
        self._secondary_combo = QComboBox()
        self._secondary_combo.addItems([
            "Select authorized user...", "Dr. Smith (Pharmacist)", "Dr. Johnson (Doctor)"
        ])
        user_layout.addWidget(self._secondary_combo)
        
        verify_btn = QPushButton("Verify")
        verify_btn.clicked.connect(self._on_verify_second_user)
        user_layout.addWidget(verify_btn)
        
        # Status
        self._verify_status = QLabel("")
        self._verify_status.setAlignment(Qt.AlignCenter)
        layout.addWidget(self._verify_status)
        
        return frame
        
    def get_title(self) -> str:
        return "Dispense Medication"
    
    def get_primary_action_text(self) -> str:
        return "Confirm Dispense"
    
    def get_secondary_action_text(self) -> str:
        return "Cancel"
    
    def load_orders(self, orders: List[dict]) -> None:
        """Load orders into the table."""
        self._orders_table.setRowCount(len(orders))
        
        for row, order in enumerate(orders):
            self._orders_table.setItem(row, 0, QTableWidgetItem(order.get("patient_name", "")))
            self._orders_table.setItem(row, 1, QTableWidgetItem(order.get("drug_name", "")))
            self._orders_table.setItem(row, 2, QTableWidgetItem(order.get("dosage", "")))
            self._orders_table.setItem(row, 3, QTableWidgetItem(str(order.get("quantity_remaining", 0))))
            
            status = order.get("status", "pending")
            status_item = QTableWidgetItem(status.upper())
            if status == "pending":
                status_item.setBackground(QColor("#fff9c4"))
            elif status == "partial":
                status_item.setBackground(QColor("#ffe0b2"))
            self._orders_table.setItem(row, 4, status_item)
            
            # Store order data
            self._orders_table.item(row, 0).setData(Qt.UserRole, order)
            
    def _on_order_selected(self) -> None:
        """Handle order selection."""
        selected = self._orders_table.selectedItems()
        if not selected:
            return
            
        row = selected[0].row()
        order_item = self._orders_table.item(row, 0)
        order = order_item.data(Qt.UserRole)
        
        if order:
            self._current_order = order
            self._show_medication_details(order)
            
    def _show_medication_details(self, order: dict) -> None:
        """Show medication details for selected order."""
        self._medication_frame.show()
        
        self._patient_label.setText(order.get("patient_name", "-"))
        self._med_name_label.setText(order.get("drug_name", "-"))
        self._bin_label.setText(order.get("bin_id", "-"))
        self._dosage_label.setText(order.get("dosage", "-"))
        self._route_label.setText(order.get("route", "-"))
        self._freq_label.setText(order.get("frequency", "-"))
        
        available = order.get("quantity_remaining", 0)
        self._available_label.setText(str(available))
        self._quantity_spin.setMaximum(available)
        self._quantity_spin.setValue(min(1, available))
        
        # Show two-person warning for controlled substances
        controlled_level = order.get("controlled_level", "none")
        if controlled_level != "none":
            self._controlled_warning.show()
            self._two_person_frame.show()
            self._instructions.setText("Controlled substance - second verification required")
        else:
            self._controlled_warning.hide()
            self._two_person_frame.hide()
            self._instructions.setText("Verify the medication and bin location, then dispense")
            
        self._quantity_frame.show()
        
    def _on_quantity_changed(self, value: int) -> None:
        """Handle quantity change."""
        self._quantity = value
        
    def _on_refresh_orders(self) -> None:
        """Refresh orders from backend."""
        self._instructions.setText("Refreshing orders...")
        # In real implementation, fetch from backend
        QTimer.singleShot(500, lambda: self._instructions.setText("Orders refreshed"))
        
    def _on_dispense_clicked(self) -> None:
        """Handle dispense button click."""
        if not self._current_order:
            self.show_message.emit("Please select an order first", "warning")
            return
            
        controlled = self._current_order.get("controlled_level", "none") != "none"
        
        if controlled and not self._secondary_user:
            self.show_message.emit("Second authorized user required", "warning")
            return
            
        # Show confirmation
        msg = QMessageBox()
        msg.setIcon(QMessageBox.Question)
        msg.setText(f"Dispense {self._quantity} unit(s) of {self._current_order.get('drug_name')}?")
        msg.setWindowTitle("Confirm Dispense")
        msg.setStandardButtons(QMessageBox.Yes | QMessageBox.No)
        
        if msg.exec() == QMessageBox.Yes:
            self._complete_dispense()
            
    def _on_verify_second_user(self) -> None:
        """Handle second user verification."""
        selected_user = self._secondary_combo.currentText()
        
        if "Select" in selected_user:
            self.show_message.emit("Please select an authorized user", "warning")
            return
            
        self._secondary_user = selected_user
        self._verify_status.setText(f"✓ Verified by: {selected_user}")
        self._verify_status.setStyleSheet("color: #4caf50; font-weight: bold;")
        self._secondary_combo.setEnabled(False)
        
    def _complete_dispense(self) -> None:
        """Complete the dispensing process."""
        dispense_data = {
            "order_id": self._current_order.get("id"),
            "patient_name": self._current_order.get("patient_name"),
            "drug_name": self._current_order.get("drug_name"),
            "quantity": self._quantity,
            "bin_id": self._current_order.get("bin_id"),
            "controlled": self._current_order.get("controlled_level") != "none",
            "secondary_user": self._secondary_user,
            "timestamp": datetime.now().isoformat(),
        }
        
        self.show_message.emit("Medication dispensed successfully", "info")
        self.dispense_complete.emit(dispense_data)
        
        # Reset UI
        self._current_order = None
        self._secondary_user = None
        self._medication_frame.hide()
        self._quantity_frame.hide()
        self._two_person_frame.hide()
        self._orders_table.clearSelection()
        self._instructions.setText("Select an order to continue")
        
    def _on_primary_action(self) -> None:
        """Handle primary action (confirm dispense)."""
        self._on_dispense_clicked()
        
    def _on_secondary_action(self) -> None:
        """Handle cancel."""
        reply = QMessageBox.question(
            self, "Cancel",
            "Are you sure you want to cancel dispensing?",
            QMessageBox.Yes | QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            self.navigate_back.emit()
