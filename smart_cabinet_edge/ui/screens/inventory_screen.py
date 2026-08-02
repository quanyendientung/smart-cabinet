"""
Inventory Screen

Screen for managing medication inventory and stock levels.
"""

import logging
from typing import Optional, List

from PySide6.QtWidgets import (
    QLabel, QFrame, QVBoxLayout, QHBoxLayout, QPushButton,
    QTableWidget, QTableWidgetItem, QHeaderView, QComboBox,
    QLineEdit, QSpinBox, QProgressBar, QDialog, QDialogButtonBox,
    QFormLayout, QMessageBox
)
from PySide6.QtCore import Signal, Qt, QTimer
from PySide6.QtGui import QFont, QColor

from ui.screens.base_screen import BaseScreen

logger = logging.getLogger(__name__)


class InventoryScreen(BaseScreen):
    """
    Screen for managing medication inventory.
    
    Features:
    - View all bins and stock levels
    - Restock medications
    - Low stock alerts
    - Bin management
    """
    
    restock_complete = Signal(dict)  # restock_data
    bin_opened = Signal(str)  # bin_id
    
    def __init__(self, parent=None):
        self._bins = []
        self._selected_bin = None
        self._low_stock_threshold = 20
        
        super().__init__(parent)
        
    def _setup_ui(self) -> None:
        """Set up inventory screen UI."""
        layout = self._content_layout
        
        # Search and filter
        filter_frame = self._create_filter_section()
        layout.addWidget(filter_frame)
        
        # Inventory table
        table_frame = self._create_inventory_table()
        layout.addWidget(table_frame)
        
        # Summary stats
        stats_frame = self._create_summary_stats()
        layout.addWidget(stats_frame)
        
        # Instructions
        self._instructions = QLabel("View and manage medication inventory")
        self._instructions.setObjectName("instructions")
        self._instructions.setAlignment(Qt.AlignCenter)
        layout.addWidget(self._instructions)
        
        layout.addStretch()
        
    def _create_filter_section(self) -> QFrame:
        """Create search and filter section."""
        frame = QFrame()
        frame.setObjectName("filterSection")
        layout = QHBoxLayout(frame)
        
        # Search
        layout.addWidget(QLabel("Search:"))
        self._search_input = QLineEdit()
        self._search_input.setPlaceholderText("Search medication name or code...")
        self._search_input.textChanged.connect(self._on_search_changed)
        layout.addWidget(self._search_input)
        
        # Department filter
        layout.addWidget(QLabel("Department:"))
        self._dept_filter = QComboBox()
        self._dept_filter.addItems(["All", "ICU", "Emergency", "Pharmacy", "General"])
        self._dept_filter.currentTextChanged.connect(self._on_filter_changed)
        layout.addWidget(self._dept_filter)
        
        # Stock status filter
        layout.addWidget(QLabel("Stock:"))
        self._stock_filter = QComboBox()
        self._stock_filter.addItems(["All", "In Stock", "Low Stock", "Out of Stock"])
        self._stock_filter.currentTextChanged.connect(self._on_filter_changed)
        layout.addWidget(self._stock_filter)
        
        # Refresh button
        refresh_btn = QPushButton("Refresh")
        refresh_btn.clicked.connect(self._on_refresh)
        layout.addWidget(refresh_btn)
        
        return frame
        
    def _create_inventory_table(self) -> QFrame:
        """Create inventory table."""
        frame = QFrame()
        layout = QVBoxLayout(frame)
        
        self._inventory_table = QTableWidget()
        self._inventory_table.setColumnCount(8)
        self._inventory_table.setHorizontalHeaderLabels([
            "Bin ID", "Medication", "Code", "Current", "Min", "Max", "Status", "Actions"
        ])
        self._inventory_table.setSelectionBehavior(QTableWidget.SelectRows)
        self._inventory_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self._inventory_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self._inventory_table.itemSelectionChanged.connect(self._on_bin_selected)
        layout.addWidget(self._inventory_table)
        
        return frame
        
    def _create_summary_stats(self) -> QFrame:
        """Create summary statistics section."""
        frame = QFrame()
        frame.setObjectName("statsSection")
        frame.setStyleSheet("""
            QFrame#statsSection {
                background-color: #e3f2fd;
                border-radius: 8px;
                padding: 10px;
            }
        """)
        layout = QHBoxLayout(frame)
        
        # Total bins
        self._total_bins_label = self._create_stat_widget("Total Bins", "0")
        layout.addWidget(self._total_bins_label)
        
        # In stock
        self._in_stock_label = self._create_stat_widget("In Stock", "0", "#4caf50")
        layout.addWidget(self._in_stock_label)
        
        # Low stock
        self._low_stock_label = self._create_stat_widget("Low Stock", "0", "#ff9800")
        layout.addWidget(self._low_stock_label)
        
        # Out of stock
        self._out_of_stock_label = self._create_stat_widget("Out of Stock", "0", "#f44336")
        layout.addWidget(self._out_of_stock_label)
        
        return frame
        
    def _create_stat_widget(self, title: str, value: str, color: str = "#1976d2") -> QFrame:
        """Create a statistics widget."""
        frame = QFrame()
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(10, 5, 10, 5)
        
        val_label = QLabel(value)
        val_label.setStyleSheet(f"font-size: 24px; font-weight: bold; color: {color};")
        val_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(val_label)
        
        title_label = QLabel(title)
        title_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(title_label)
        
        return frame
        
    def get_title(self) -> str:
        return "Inventory Management"
    
    def get_primary_action_text(self) -> str:
        return "Restock Selected"
    
    def get_secondary_action_text(self) -> str:
        return "Open Bin"
        
    def load_bins(self, bins: List[dict]) -> None:
        """Load bins into the table."""
        self._bins = bins
        self._update_table(bins)
        self._update_stats(bins)
        
    def _update_table(self, bins: List[dict]) -> None:
        """Update inventory table with bin data."""
        self._inventory_table.setRowCount(len(bins))
        
        for row, bin_data in enumerate(bins):
            # Bin ID
            bin_id = bin_data.get("bin_id", "")
            self._inventory_table.setItem(row, 0, QTableWidgetItem(bin_id))
            
            # Medication name
            self._inventory_table.setItem(row, 1, QTableWidgetItem(bin_data.get("drug_name", "")))
            
            # Drug code
            self._inventory_table.setItem(row, 2, QTableWidgetItem(bin_data.get("drug_code", "")))
            
            # Current quantity
            current = bin_data.get("quantity", 0)
            current_item = QTableWidgetItem(str(current))
            self._inventory_table.setItem(row, 3, current_item)
            
            # Min quantity
            self._inventory_table.setItem(row, 4, QTableWidgetItem(str(bin_data.get("min_quantity", 0))))
            
            # Max quantity
            self._inventory_table.setItem(row, 5, QTableWidgetItem(str(bin_data.get("max_quantity", 0))))
            
            # Status with color
            status = self._get_stock_status(bin_data)
            status_item = QTableWidgetItem(status)
            if status == "In Stock":
                status_item.setBackground(QColor("#c8e6c9"))
            elif status == "Low Stock":
                status_item.setBackground(QColor("#fff9c4"))
            else:
                status_item.setBackground(QColor("#ffcdd2"))
            self._inventory_table.setItem(row, 6, status_item)
            
            # Actions
            actions = QPushButton("Actions")
            actions.clicked.connect(lambda checked, b=bin_data: self._show_bin_actions(b))
            self._inventory_table.setCellWidget(row, 7, actions)
            
            # Store data
            self._inventory_table.item(row, 0).setData(Qt.UserRole, bin_data)
            
    def _update_stats(self, bins: List[dict]) -> None:
        """Update summary statistics."""
        total = len(bins)
        in_stock = sum(1 for b in bins if self._get_stock_status(b) == "In Stock")
        low_stock = sum(1 for b in bins if self._get_stock_status(b) == "Low Stock")
        out_of_stock = sum(1 for b in bins if self._get_stock_status(b) == "Out of Stock")
        
        self._total_bins_label.findChild(QLabel, "", Qt.FindChildrenRecursively).setText(str(total))
        self._in_stock_label.findChild(QLabel, "", Qt.FindChildrenRecursively).setText(str(in_stock))
        self._low_stock_label.findChild(QLabel, "", Qt.FindChildrenRecursively).setText(str(low_stock))
        self._out_of_stock_label.findChild(QLabel, "", Qt.FindChildrenRecursively).setText(str(out_of_stock))
        
    def _get_stock_status(self, bin_data: dict) -> str:
        """Get stock status for a bin."""
        current = bin_data.get("quantity", 0)
        min_qty = bin_data.get("min_quantity", 0)
        
        if current <= 0:
            return "Out of Stock"
        elif current <= min_qty:
            return "Low Stock"
        else:
            return "In Stock"
            
    def _on_search_changed(self, text: str) -> None:
        """Handle search text change."""
        self._apply_filters()
        
    def _on_filter_changed(self) -> None:
        """Handle filter change."""
        self._apply_filters()
        
    def _apply_filters(self) -> None:
        """Apply all filters to the table."""
        search = self._search_input.text().lower()
        dept = self._dept_filter.currentText()
        stock_status = self._stock_filter.currentText()
        
        filtered = []
        for bin_data in self._bins:
            # Search filter
            if search:
                if search not in bin_data.get("drug_name", "").lower() and \
                   search not in bin_data.get("drug_code", "").lower():
                    continue
                    
            # Stock filter
            if stock_status != "All":
                status = self._get_stock_status(bin_data)
                if stock_status == "Low Stock" and status != "Low Stock":
                    continue
                if stock_status == "Out of Stock" and status != "Out of Stock":
                    continue
                if stock_status == "In Stock" and status != "In Stock":
                    continue
                    
            filtered.append(bin_data)
            
        self._update_table(filtered)
        
    def _on_bin_selected(self) -> None:
        """Handle bin selection."""
        selected = self._inventory_table.selectedItems()
        if not selected:
            self._selected_bin = None
            return
            
        row = selected[0].row()
        bin_item = self._inventory_table.item(row, 0)
        self._selected_bin = bin_item.data(Qt.UserRole)
        
        if self._selected_bin:
            self._instructions.setText(f"Selected: {self._selected_bin.get('drug_name')} in {self._selected_bin.get('bin_id')}")
            
    def _show_bin_actions(self, bin_data: dict) -> None:
        """Show actions menu for a bin."""
        menu = QDialog(self)
        menu.setWindowTitle(f"Actions for {bin_data.get('bin_id')}")
        layout = QVBoxLayout(menu)
        
        info = QLabel(f"<b>{bin_data.get('drug_name')}</b><br>"
                      f"Code: {bin_data.get('drug_code')}<br>"
                      f"Current: {bin_data.get('quantity')} | Min: {bin_data.get('min_quantity')} | Max: {bin_data.get('max_quantity')}")
        layout.addWidget(info)
        
        buttons = QDialogButtonBox()
        restock_btn = buttons.addButton("Restock", QDialogButtonBox.AcceptRole)
        open_btn = buttons.addButton("Open Bin", QDialogButtonBox.ActionRole)
        cancel_btn = buttons.addButton("Cancel", QDialogButtonBox.RejectRole)
        
        restock_btn.clicked.connect(lambda: self._show_restock_dialog(bin_data))
        open_btn.clicked.connect(lambda: self._on_open_bin(bin_data))
        
        layout.addWidget(buttons)
        menu.exec()
        
    def _show_restock_dialog(self, bin_data: dict) -> None:
        """Show restock dialog."""
        dialog = QDialog(self)
        dialog.setWindowTitle(f"Restock {bin_data.get('drug_name')}")
        layout = QFormLayout(dialog)
        
        current_label = QLabel(str(bin_data.get("quantity", 0)))
        layout.addRow("Current Quantity:", current_label)
        
        max_label = QLabel(str(bin_data.get("max_quantity", 100)))
        layout.addRow("Max Quantity:", max_label)
        
        add_spin = QSpinBox()
        add_spin.setMinimum(1)
        add_spin.setMaximum(bin_data.get("max_quantity", 100) - bin_data.get("quantity", 0))
        add_spin.setValue(add_spin.maximum() if add_spin.maximum() > 0 else 1)
        layout.addRow("Add Quantity:", add_spin)
        
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addRow(buttons)
        
        if dialog.exec() == QDialog.Accepted:
            restock_data = {
                "bin_id": bin_data.get("bin_id"),
                "drug_code": bin_data.get("drug_code"),
                "added_quantity": add_spin.value(),
                "new_total": bin_data.get("quantity", 0) + add_spin.value(),
            }
            self.restock_complete.emit(restock_data)
            self.show_message.emit("Restock completed", "info")
            
    def _on_open_bin(self, bin_data: dict) -> None:
        """Handle open bin action."""
        self.bin_opened.emit(bin_data.get("bin_id"))
        
    def _on_refresh(self) -> None:
        """Refresh inventory data."""
        self._instructions.setText("Refreshing inventory...")
        # In real implementation, fetch from backend
        QTimer.singleShot(500, lambda: self._instructions.setText("Inventory refreshed"))
        
    def _on_primary_action(self) -> None:
        """Handle restock selected."""
        if not self._selected_bin:
            self.show_message.emit("Please select a bin first", "warning")
            return
        self._show_restock_dialog(self._selected_bin)
        
    def _on_secondary_action(self) -> None:
        """Handle open bin."""
        if not self._selected_bin:
            self.show_message.emit("Please select a bin first", "warning")
            return
        self._on_open_bin(self._selected_bin)
