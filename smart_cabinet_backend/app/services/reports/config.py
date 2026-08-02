"""
Report Configuration and Types

Defines all report types, configurations, and schemas.
"""

from datetime import datetime, date
from enum import Enum
from typing import Any, Dict, List, Optional
from dataclasses import dataclass, field
from pydantic import BaseModel, Field


class ReportType(str, Enum):
    """Types of reports available in the system."""

    # Dispensing Reports
    DISPENSE_SUMMARY = "dispense_summary"
    DISPENSE_DETAIL = "dispense_detail"
    DISPENSE_BY_USER = "dispense_by_user"
    DISPENSE_BY_MEDICATION = "dispense_by_medication"
    CONTROLLED_SUBSTANCE_LOG = "controlled_substance_log"

    # Inventory Reports
    INVENTORY_STATUS = "inventory_status"
    INVENTORY_VALUATION = "inventory_valuation"
    EXPIRATION_REPORT = "expiration_report"
    LOW_STOCK_ALERT = "low_stock_alert"
    REORDER_RECOMMENDATION = "reorder_recommendation"

    # Compliance Reports (HIPAA)
    AUDIT_LOG_REPORT = "audit_log_report"
    ACCESS_LOG_REPORT = "access_log_report"
    SECURITY_INCIDENT_REPORT = "security_incident_report"

    # Patient Reports
    PATIENT_MEDICATION_HISTORY = "patient_medication_history"

    # Financial Reports
    MEDICATION_USAGE_COST = "medication_usage_cost"

    # Administrative Reports
    DEVICE_UTILIZATION = "device_utilization"
    USER_WORKLOAD = "user_workload"


class ReportFormat(str, Enum):
    """Output formats for reports."""

    PDF = "pdf"
    EXCEL = "xlsx"
    CSV = "csv"


class ReportStatus(str, Enum):
    """Status of a generated report."""

    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class DateRangePreset(str, Enum):
    """Preset date range options."""

    TODAY = "today"
    YESTERDAY = "yesterday"
    LAST_7_DAYS = "last_7_days"
    LAST_30_DAYS = "last_30_days"
    THIS_MONTH = "this_month"
    LAST_MONTH = "last_month"
    THIS_QUARTER = "this_quarter"
    THIS_YEAR = "this_year"
    CUSTOM = "custom"


@dataclass
class DateRange:
    """Date range for report filtering."""

    start_date: date
    end_date: date

    @classmethod
    def from_preset(cls, preset: DateRangePreset) -> "DateRange":
        """Create date range from preset."""
        from datetime import timedelta
        today = date.today()

        if preset == DateRangePreset.TODAY:
            return cls(today, today)
        elif preset == DateRangePreset.YESTERDAY:
            yesterday = today - timedelta(days=1)
            return cls(yesterday, yesterday)
        elif preset == DateRangePreset.LAST_7_DAYS:
            return cls(today - timedelta(days=6), today)
        elif preset == DateRangePreset.LAST_30_DAYS:
            return cls(today - timedelta(days=29), today)
        elif preset == DateRangePreset.THIS_MONTH:
            start = today.replace(day=1)
            return cls(start, today)
        elif preset == DateRangePreset.LAST_MONTH:
            from datetime import timedelta
            first_this_month = today.replace(day=1)
            last_month_end = first_this_month - timedelta(days=1)
            last_month_start = last_month_end.replace(day=1)
            return cls(last_month_start, last_month_end)
        elif preset == DateRangePreset.THIS_QUARTER:
            quarter = (today.month - 1) // 3
            quarter_start = date(today.year, quarter * 3 + 1, 1)
            return cls(quarter_start, today)
        elif preset == DateRangePreset.THIS_YEAR:
            return cls(date(today.year, 1, 1), today)
        else:
            return cls(today, today)


@dataclass
class ReportColumn:
    """Definition of a report column."""

    key: str
    header: str
    width: Optional[int] = None
    align: str = "left"
    format: Optional[str] = None  # currency, percentage, date, datetime
    bold: bool = False
    visible: bool = True


@dataclass
class ChartConfig:
    """Configuration for charts in reports."""

    type: str  # bar, line, pie
    title: str
    data_key: str
    label_key: str
    colors: Optional[List[str]] = None


@dataclass
class ReportConfig:
    """Configuration for a report type."""

    type: ReportType
    name: str
    description: str
    category: str
    icon: str
    default_columns: List[ReportColumn]
    available_filters: List[str]
    requires_permission: Optional[str] = None
    supports_scheduling: bool = True
    max_date_range_days: int = 365


class ReportRequest(BaseModel):
    """Request model for generating a report."""

    report_type: ReportType
    format: ReportFormat = ReportFormat.PDF
    filters: Optional[Dict[str, Any]] = None
    columns: Optional[List[str]] = None
    include_charts: bool = True
    title: Optional[str] = None
    description: Optional[str] = None


class ReportResponse(BaseModel):
    """Response model for report generation."""

    report_id: str
    status: ReportStatus
    message: Optional[str] = None
    download_url: Optional[str] = None


# Report Registry
REPORT_REGISTRY: Dict[ReportType, ReportConfig] = {
    ReportType.DISPENSE_SUMMARY: ReportConfig(
        type=ReportType.DISPENSE_SUMMARY,
        name="Dispense Summary",
        description="Overview of all dispensing activities",
        category="Dispensing",
        icon="clipboard",
        default_columns=[
            ReportColumn(key="date", header="Date", format="date"),
            ReportColumn(key="total_dispense", header="Total Dispense"),
            ReportColumn(key="total_items", header="Items Dispensed"),
            ReportColumn(key="controlled", header="Controlled Items"),
        ],
        available_filters=["date_range", "user", "department", "device"],
    ),
    ReportType.DISPENSE_DETAIL: ReportConfig(
        type=ReportType.DISPENSE_DETAIL,
        name="Dispense Detail",
        description="Detailed list of all dispensing transactions",
        category="Dispensing",
        icon="list",
        default_columns=[
            ReportColumn(key="timestamp", header="Timestamp", format="datetime"),
            ReportColumn(key="order_number", header="Order #"),
            ReportColumn(key="patient_name", header="Patient"),
            ReportColumn(key="medication_name", header="Medication"),
            ReportColumn(key="quantity", header="Qty", align="right"),
            ReportColumn(key="dispensed_by", header="Dispensed By"),
        ],
        available_filters=["date_range", "user", "patient", "medication", "device"],
    ),
    ReportType.INVENTORY_STATUS: ReportConfig(
        type=ReportType.INVENTORY_STATUS,
        name="Inventory Status",
        description="Current inventory levels across all devices",
        category="Inventory",
        icon="package",
        default_columns=[
            ReportColumn(key="medication_name", header="Medication"),
            ReportColumn(key="ndc_code", header="NDC Code"),
            ReportColumn(key="current_stock", header="Current Stock", align="right"),
            ReportColumn(key="minimum_quantity", header="Min Qty", align="right"),
            ReportColumn(key="status", header="Status"),
            ReportColumn(key="expiration_date", header="Expires", format="date"),
            ReportColumn(key="device_location", header="Location"),
        ],
        available_filters=["device", "drug_class", "stock_status"],
    ),
    ReportType.LOW_STOCK_ALERT: ReportConfig(
        type=ReportType.LOW_STOCK_ALERT,
        name="Low Stock Alert",
        description="Medications below minimum stock levels",
        category="Inventory",
        icon="alert",
        default_columns=[
            ReportColumn(key="medication_name", header="Medication"),
            ReportColumn(key="current_stock", header="Current", align="right"),
            ReportColumn(key="minimum_quantity", header="Minimum", align="right"),
            ReportColumn(key="shortage", header="Shortage", align="right"),
            ReportColumn(key="reorder_quantity", header="Reorder Qty", align="right"),
        ],
        available_filters=["device", "drug_class"],
    ),
    ReportType.EXPIRATION_REPORT: ReportConfig(
        type=ReportType.EXPIRATION_REPORT,
        name="Expiration Report",
        description="Medications approaching expiration",
        category="Inventory",
        icon="calendar",
        default_columns=[
            ReportColumn(key="medication_name", header="Medication"),
            ReportColumn(key="lot_number", header="Lot #"),
            ReportColumn(key="current_stock", header="Quantity", align="right"),
            ReportColumn(key="expiration_date", header="Expiration Date", format="date"),
            ReportColumn(key="days_until_expiry", header="Days Until Expiry", align="right"),
            ReportColumn(key="device_location", header="Location"),
        ],
        available_filters=["device", "expiry_window"],
    ),
    ReportType.CONTROLLED_SUBSTANCE_LOG: ReportConfig(
        type=ReportType.CONTROLLED_SUBSTANCE_LOG,
        name="Controlled Substance Log",
        description="Detailed log of Schedule II-V medication dispensing (DEA compliant)",
        category="Compliance",
        icon="shield",
        default_columns=[
            ReportColumn(key="timestamp", header="Date/Time", format="datetime"),
            ReportColumn(key="order_number", header="Rx Number"),
            ReportColumn(key="patient_name", header="Patient Name"),
            ReportColumn(key="medication_name", header="Drug Name"),
            ReportColumn(key="quantity_dispensed", header="Qty Dispensed", align="right"),
            ReportColumn(key="dispenser_name", header="Dispensed By"),
            ReportColumn(key="verifier_name", header="Witness"),
        ],
        available_filters=["date_range", "medication", "user"],
        requires_permission="reports:controlled",
        supports_scheduling=False,
    ),
    ReportType.AUDIT_LOG_REPORT: ReportConfig(
        type=ReportType.AUDIT_LOG_REPORT,
        name="Audit Log Report",
        description="HIPAA-compliant audit trail report",
        category="Compliance",
        icon="clipboard-list",
        default_columns=[
            ReportColumn(key="timestamp", header="Timestamp", format="datetime"),
            ReportColumn(key="event_type", header="Event Type"),
            ReportColumn(key="severity", header="Severity"),
            ReportColumn(key="user_id", header="User"),
            ReportColumn(key="action", header="Action"),
            ReportColumn(key="status", header="Status"),
        ],
        available_filters=["date_range", "user", "event_type", "severity"],
        requires_permission="reports:audit",
    ),
    ReportType.PATIENT_MEDICATION_HISTORY: ReportConfig(
        type=ReportType.PATIENT_MEDICATION_HISTORY,
        name="Patient Medication History",
        description="Complete medication dispensing history for a patient",
        category="Patient",
        icon="user",
        default_columns=[
            ReportColumn(key="date", header="Date", format="date"),
            ReportColumn(key="order_number", header="Order #"),
            ReportColumn(key="medication_name", header="Medication"),
            ReportColumn(key="quantity", header="Quantity", align="right"),
            ReportColumn(key="dispensed_by", header="Dispensed By"),
        ],
        available_filters=["patient", "date_range", "medication"],
        supports_scheduling=False,
    ),
    ReportType.MEDICATION_USAGE_COST: ReportConfig(
        type=ReportType.MEDICATION_USAGE_COST,
        name="Medication Usage & Cost",
        description="Medication usage statistics and cost analysis",
        category="Financial",
        icon="dollar",
        default_columns=[
            ReportColumn(key="medication_name", header="Medication"),
            ReportColumn(key="total_dispensed", header="Total Dispensed", align="right"),
            ReportColumn(key="unit_cost", header="Unit Cost", format="currency"),
            ReportColumn(key="total_cost", header="Total Cost", format="currency", bold=True),
            ReportColumn(key="dispense_count", header="Dispense Count", align="right"),
        ],
        available_filters=["date_range", "drug_class", "department"],
    ),
}


REPORT_CATEGORIES = {
    "Dispensing": {"icon": "clipboard", "color": "blue"},
    "Inventory": {"icon": "package", "color": "emerald"},
    "Compliance": {"icon": "shield", "color": "purple"},
    "Patient": {"icon": "user", "color": "pink"},
    "Financial": {"icon": "dollar", "color": "amber"},
}
