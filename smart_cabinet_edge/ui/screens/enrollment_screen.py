"""
Enrollment Screen

Screen for enrolling new users with face recognition and RFID.
"""

import logging
from typing import Optional

from PySide6.QtWidgets import (
    QLabel, QFrame, QVBoxLayout, QHBoxLayout, QPushButton,
    QLineEdit, QComboBox, QProgressBar, QTableWidget,
    QTableWidgetItem, QHeaderView, QMessageBox
)
from PySide6.QtCore import Signal, Qt, QTimer
from PySide6.QtGui import QFont, QColor

from ui.screens.base_screen import BaseScreen

logger = logging.getLogger(__name__)


class EnrollmentScreen(BaseScreen):
    """
    Screen for enrolling new users into the system.
    
    Features:
    - Face capture and enrollment
    - RFID card assignment
    - User details entry
    - Role assignment
    """
    
    enrollment_complete = Signal(dict)  # user_data
    
    def __init__(self, parent=None):
        self._enrollment_state = "idle"  # idle, capturing, verifying, complete
        self._captured_face = None
        self._current_employee_id = ""
        self._rfid_uid = ""
        
        super().__init__(parent)
        
    def _setup_ui(self) -> None:
        """Set up enrollment screen UI."""
        layout = self._content_layout
        
        # Enrollment mode selector
        mode_frame = self._create_mode_selector()
        layout.addWidget(mode_frame)
        
        # Camera preview area
        self._camera_frame = self._create_camera_preview()
        layout.addWidget(self._camera_frame)
        
        # User details form
        details_frame = self._create_details_form()
        layout.addWidget(details_frame)
        
        # Progress indicator
        self._progress = QProgressBar()
        self._progress.setRange(0, 100)
        self._progress.setValue(0)
        self._progress.hide()
        layout.addWidget(self._progress)
        
        # Instructions
        self._instructions = QLabel("Select enrollment mode to begin")
        self._instructions.setObjectName("instructions")
        self._instructions.setAlignment(Qt.AlignCenter)
        layout.addWidget(self._instructions)
        
        layout.addStretch()
        
    def _create_mode_selector(self) -> QFrame:
        """Create enrollment mode selector."""
        frame = QFrame()
        frame.setObjectName("modeSelector")
        layout = QHBoxLayout(frame)
        
        self._mode_buttons = {}
        modes = [
            ("face", "Face Only", "Register using face recognition"),
            ("rfid", "RFID Only", "Register using RFID card"),
            ("both", "Face + RFID", "Register using both methods"),
        ]
        
        for mode_id, label, tooltip in modes:
            btn = QPushButton(label)
            btn.setCheckable(True)
            btn.setObjectName(f"mode_{mode_id}")
            btn.setToolTip(tooltip)
            btn.clicked.connect(lambda checked, m=mode_id: self._on_mode_selected(m))
            self._mode_buttons[mode_id] = btn
            layout.addWidget(btn)
            
        return frame
        
    def _create_camera_preview(self) -> QFrame:
        """Create camera preview area."""
        frame = QFrame()
        frame.setObjectName("cameraPreview")
        frame.setMinimumHeight(300)
        frame.setStyleSheet("""
            QFrame#cameraPreview {
                background-color: #1a1a2e;
                border: 2px solid #16213e;
                border-radius: 10px;
            }
        """)
        layout = QVBoxLayout(frame)
        
        # Preview placeholder
        self._preview_label = QLabel("Camera Preview\n\nClick 'Start Capture' to begin")
        self._preview_label.setAlignment(Qt.AlignCenter)
        self._preview_label.setStyleSheet("color: #666; font-size: 14px;")
        self._preview_label.setMinimumHeight(250)
        layout.addWidget(self._preview_label)
        
        # Camera controls
        controls = QHBoxLayout()
        layout.addLayout(controls)
        
        self._capture_btn = QPushButton("Start Capture")
        self._capture_btn.clicked.connect(self._on_capture_clicked)
        controls.addWidget(self._capture_btn)
        
        self._retake_btn = QPushButton("Retake")
        self._retake_btn.setEnabled(False)
        self._retake_btn.clicked.connect(self._on_retake)
        controls.addWidget(self._retake_btn)
        
        return frame
        
    def _create_details_form(self) -> QFrame:
        """Create user details input form."""
        frame = QFrame()
        frame.setObjectName("detailsForm")
        layout = QVBoxLayout(frame)
        
        # Employee ID
        emp_layout = QHBoxLayout()
        layout.addLayout(emp_layout)
        
        emp_layout.addWidget(QLabel("Employee ID:"))
        self._emp_id_input = QLineEdit()
        self._emp_id_input.setPlaceholderText("Enter employee ID")
        self._emp_id_input.textChanged.connect(self._on_emp_id_changed)
        emp_layout.addWidget(self._emp_id_input)
        
        # Full Name
        name_layout = QHBoxLayout()
        layout.addLayout(name_layout)
        
        name_layout.addWidget(QLabel("Full Name:"))
        self._name_input = QLineEdit()
        self._name_input.setPlaceholderText("Enter full name")
        name_layout.addWidget(self._name_input)
        
        # Department
        dept_layout = QHBoxLayout()
        layout.addLayout(dept_layout)
        
        dept_layout.addWidget(QLabel("Department:"))
        self._dept_input = QComboBox()
        self._dept_input.addItems([
            "ICU", "Emergency", "Surgery", "Pharmacy",
            "Pediatrics", "Oncology", "General Ward"
        ])
        dept_layout.addWidget(self._dept_input)
        
        # Role
        role_layout = QHBoxLayout()
        layout.addLayout(role_layout)
        
        role_layout.addWidget(QLabel("Role:"))
        self._role_input = QComboBox()
        self._role_input.addItems([
            "Nurse", "Doctor", "Pharmacist", "Technician"
        ])
        role_layout.addWidget(self._role_input)
        
        # RFID UID (auto-detected or manual)
        rfid_layout = QHBoxLayout()
        layout.addLayout(rfid_layout)
        
        rfid_layout.addWidget(QLabel("RFID UID:"))
        self._rfid_input = QLineEdit()
        self._rfid_input.setPlaceholderText("Scan or enter RFID")
        rfid_layout.addWidget(self._rfid_input)
        
        scan_rfid_btn = QPushButton("Scan RFID")
        scan_rfid_btn.clicked.connect(self._on_scan_rfid)
        rfid_layout.addWidget(scan_rfid_btn)
        
        return frame
        
    def get_title(self) -> str:
        return "User Enrollment"
    
    def get_primary_action_text(self) -> str:
        return "Complete Enrollment"
    
    def get_secondary_action_text(self) -> str:
        return "Cancel"
        
    def _on_mode_selected(self, mode: str) -> None:
        """Handle enrollment mode selection."""
        # Update button states
        for mode_id, btn in self._mode_buttons.items():
            btn.setChecked(mode_id == mode)
            
        self._enrollment_mode = mode
        self._instructions.setText(f"Enrollment mode: {mode.upper()}")
        
        if mode == "rfid":
            self._preview_label.setText("RFID Mode\n\nPlease scan RFID card")
        elif mode == "face":
            self._preview_label.setText("Face Mode\n\nPosition face in camera")
        else:
            self._preview_label.setText("Face + RFID Mode\n\nScan RFID first, then capture face")
            
    def _on_capture_clicked(self) -> None:
        """Handle capture button click."""
        if self._enrollment_state == "idle":
            self._start_capture()
        elif self._enrollment_state == "capturing":
            self._stop_capture()
            
    def _start_capture(self) -> None:
        """Start face capture."""
        self._enrollment_state = "capturing"
        self._capture_btn.setText("Capture")
        self._instructions.setText("Looking for face...")
        
        # Simulate capture after delay
        self._capture_timer = QTimer()
        self._capture_timer.timeout.connect(self._simulate_capture)
        self._capture_timer.setSingleShot(True)
        self._capture_timer.start(2000)
        
    def _simulate_capture(self) -> None:
        """Simulate face capture (replace with actual camera capture)."""
        self._enrollment_state = "verifying"
        self._instructions.setText("Verifying face...")
        self._progress.setValue(30)
        self._progress.show()
        
        # Simulate verification
        QTimer.singleShot(1000, lambda: self._on_capture_complete())
        
    def _on_capture_complete(self) -> None:
        """Handle capture completion."""
        self._enrollment_state = "complete"
        self._captured_face = True  # Would be actual face data
        self._progress.setValue(100)
        self._progress.hide()
        
        self._preview_label.setText("✓ Face Captured\n\nFace template created")
        self._preview_label.setStyleSheet("color: #4caf50; font-size: 16px;")
        self._capture_btn.setText("Recapture")
        self._retake_btn.setEnabled(True)
        self._instructions.setText("Face captured successfully. Complete the form below.")
        
    def _on_retake(self) -> None:
        """Handle retake button."""
        self._enrollment_state = "idle"
        self._captured_face = None
        self._preview_label.setText("Position face in camera")
        self._preview_label.setStyleSheet("color: #666; font-size: 14px;")
        self._capture_btn.setText("Start Capture")
        self._retake_btn.setEnabled(False)
        self._instructions.setText("Retake face photo")
        
    def _on_scan_rfid(self) -> None:
        """Handle RFID scan button."""
        self._instructions.setText("Waiting for RFID scan...")
        
        # Simulate RFID scan after delay
        QTimer.singleShot(1500, lambda: self._on_rfid_scanned("RFID123456"))
        
    def _on_rfid_scanned(self, uid: str) -> None:
        """Handle RFID scan result."""
        self._rfid_uid = uid
        self._rfid_input.setText(uid)
        self._instructions.setText(f"RFID Card detected: {uid}")
        
    def _on_emp_id_changed(self, text: str) -> None:
        """Handle employee ID change."""
        self._current_employee_id = text
        
    def _on_primary_action(self) -> None:
        """Handle complete enrollment."""
        # Validate form
        if not self._name_input.text().strip():
            self.show_message.emit("Please enter full name", "error")
            return
            
        if self._enrollment_mode == "face" and not self._captured_face:
            self.show_message.emit("Please capture face first", "error")
            return
            
        if self._enrollment_mode == "rfid" and not self._rfid_input.text():
            self.show_message.emit("Please scan RFID card", "error")
            return
            
        # Create user data
        user_data = {
            "employee_id": self._emp_id_input.text() or f"EMP{hash(self._name_input.text()) % 10000:04d}",
            "full_name": self._name_input.text(),
            "department": self._dept_input.currentText(),
            "role": self._role_input.currentText().lower(),
            "rfid_uid": self._rfid_input.text(),
            "face_captured": self._captured_face is not None,
        }
        
        self.show_message.emit("User enrolled successfully", "info")
        self.enrollment_complete.emit(user_data)
        self.navigate_back.emit()
        
    def _on_secondary_action(self) -> None:
        """Handle cancel."""
        reply = QMessageBox.question(
            self, "Cancel Enrollment",
            "Are you sure you want to cancel enrollment?",
            QMessageBox.Yes | QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            self.navigate_back.emit()
