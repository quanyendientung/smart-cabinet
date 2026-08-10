"""Reports API Router.

Phase A / Step 7 changes
------------------------
* Fixed a bug where ``created_at`` was being populated with a UUID
  (a leftover from copy-pasting ``uuid.uuid4()``). Now stores an
  ISO-8601 timestamp.
* ``/generate``, ``/status/{report_id}`` and ``/download/{report_id}``
  now require pharmacist-or-admin. Read access to ``status`` /
  ``download`` is granted to the original creator OR to any
  administrator. Audit 4 LOW #3.
"""

import uuid
from datetime import date, datetime
from typing import Any, Dict, List, Optional
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from pydantic import BaseModel

from app.core.database import get_db
from app.core.pagination import Pagination, pagination_params
from app.core.permissions import require_pharmacist_or_admin
from app.models.user import User
from app.services.reports.config import (
    ReportType,
    ReportFormat,
    ReportStatus,
    REPORT_REGISTRY,
)
from app.services.reports.generator import ReportGenerator
from app.services.reports.data_service import ReportDataService
from app.core.security import get_current_user_id

router = APIRouter(prefix="/reports", tags=["Reports"])

# Store for tracking report generation status
report_jobs: Dict[str, Dict[str, Any]] = {}

REPORTS_DIR = Path("reports")
REPORTS_DIR.mkdir(exist_ok=True)


def _can_read_job(user: User, job: Dict[str, Any]) -> bool:
    """Phase A / Step 7: owner-or-admin access for report status/download.

    Returns True when ``user`` is the original creator of the report
    OR is an administrator. Otherwise False - the caller will get 403.
    """
    role_value = user.role.value if hasattr(user.role, "value") else str(user.role)
    if role_value == "administrator":
        return True
    return job.get("created_by") == user.id


class ReportFilterRequest(BaseModel):
    """Filter parameters for report generation."""

    date_preset: Optional[str] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    user_ids: Optional[List[str]] = None
    patient_id: Optional[str] = None
    medication_ids: Optional[List[str]] = None
    device_ids: Optional[List[str]] = None
    drug_class: Optional[str] = None
    limit: Optional[int] = None


class GenerateReportRequest(BaseModel):
    """Request to generate a report."""

    report_type: ReportType
    format: ReportFormat = ReportFormat.PDF
    filters: Optional[ReportFilterRequest] = None
    columns: Optional[List[str]] = None


class ReportResponse(BaseModel):
    """Response model for report generation."""

    report_id: str
    status: str
    message: Optional[str] = None
    download_url: Optional[str] = None


@router.get("/", response_model=List[Dict[str, Any]])
async def list_reports(_user: User = Depends(require_pharmacist_or_admin)):
    """List all available report types. Pharmacist-or-admin.

    Phase A / Step 7: the report catalog is the entry point for
    audit-bearing data exfiltration, so we restrict it to roles
    that already have the underlying read access.
    """
    reports = []
    for report_type, config in REPORT_REGISTRY.items():
        reports.append({
            "type": report_type.value,
            "name": config.name,
            "description": config.description,
            "category": config.category,
            "icon": config.icon,
            "supports_scheduling": config.supports_scheduling,
            "requires_permission": config.requires_permission,
            "default_columns": [
                {"key": c.key, "header": c.header} for c in config.default_columns
            ],
        })
    return reports


@router.post("/generate", response_model=ReportResponse)
async def generate_report(
    request: GenerateReportRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    actor: User = Depends(require_pharmacist_or_admin),
):
    """Generate a report asynchronously.

    Phase A / Step 7: pharmacist-or-admin. ``actor.id`` is recorded
    as ``created_by`` so the owner-or-admin check on status/download
    resolves cleanly.
    """
    report_config = REPORT_REGISTRY.get(request.report_type)
    if not report_config:
        raise HTTPException(status_code=404, detail="Report type not found")

    report_id = str(uuid.uuid4())

    report_jobs[report_id] = {
        "status": ReportStatus.PROCESSING,
        "report_type": request.report_type,
        "format": request.format,
        "created_by": actor.id,
        "created_at": datetime.utcnow().isoformat(),
        "filters": request.filters.dict() if request.filters else None,
    }

    background_tasks.add_task(
        _generate_report_background,
        report_id,
        request.report_type,
        request.format,
        request.filters.dict() if request.filters else None,
    )

    return ReportResponse(
        report_id=report_id,
        status=ReportStatus.PROCESSING.value,
        message="Report generation started",
    )


@router.get("/status/{report_id}")
async def get_report_status(
    report_id: str,
    db: Session = Depends(get_db),
    actor: User = Depends(require_pharmacist_or_admin),
):
    """Get the status of a report generation job.

    Phase A / Step 7: visible to the original creator or any
    administrator; the previous check ``job["created_by"] ==
    current_user_id`` blocked admins from seeing pharmacist reports
    and didn't constrain a brute-force scan of report_ids at all.
    """
    job = report_jobs.get(report_id)

    if not job:
        raise HTTPException(status_code=404, detail="Report not found")

    if not _can_read_job(actor, job):
        raise HTTPException(status_code=403, detail="Access denied")

    return {
        "report_id": report_id,
        "status": job["status"].value if hasattr(job["status"], "value") else job["status"],
        "download_url": job.get("download_url"),
        "message": job.get("message"),
    }


@router.get("/download/{report_id}")
async def download_report(
    report_id: str,
    db: Session = Depends(get_db),
    actor: User = Depends(require_pharmacist_or_admin),
):
    """Download a generated report. Same access policy as status."""
    job = report_jobs.get(report_id)

    if not job:
        raise HTTPException(status_code=404, detail="Report not found")

    if not _can_read_job(actor, job):
        raise HTTPException(status_code=403, detail="Access denied")

    if job.get("status") != ReportStatus.COMPLETED:
        raise HTTPException(status_code=400, detail="Report not ready")

    file_path = job.get("file_path")
    if not file_path or not Path(file_path).exists():
        raise HTTPException(status_code=404, detail="Report file not found")

    content_types = {
        ReportFormat.PDF: "application/pdf",
        ReportFormat.EXCEL: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    }

    format_type = job.get("format", ReportFormat.PDF)
    content_type = content_types.get(format_type, "application/octet-stream")
    filename = Path(file_path).name

    def iterfile():
        with open(file_path, "rb") as f:
            while chunk := f.read(8192):
                yield chunk

    return StreamingResponse(
        iterfile(),
        media_type=content_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.post("/preview")
async def preview_report(
    request: GenerateReportRequest,
    page: Pagination = Depends(pagination_params),
    db: Session = Depends(get_db),
    actor: User = Depends(require_pharmacist_or_admin),
):
    """Preview report data without generating full report.

    Phase A / Step 7: pharmacist-or-admin. The preview data may
    include PHI-adjacent fields (patient, controlled substance
    logs), so restricting to roles that already have read access
    to those underlying tables keeps the principle of least
    privilege.
    """
    report_config = REPORT_REGISTRY.get(request.report_type)
    if not report_config:
        raise HTTPException(status_code=404, detail="Report type not found")

    data_service = ReportDataService(db)

    filters = request.filters.dict() if request.filters else {}
    start_date = filters.get("start_date") or date.today()
    end_date = filters.get("end_date") or date.today()

    data = _fetch_report_data(
        request.report_type,
        data_service,
        start_date,
        end_date,
        filters,
        page.limit,
    )

    return {
        "report_type": request.report_type.value,
        "total_records": len(data),
        "preview": data[: page.limit],
        "columns": [
            {"key": c.key, "header": c.header}
            for c in report_config.default_columns
        ],
    }


def _fetch_report_data(
    report_type: ReportType,
    data_service: ReportDataService,
    start_date: date,
    end_date: date,
    filters: Dict[str, Any],
    limit: int,
) -> List[Dict[str, Any]]:
    """Fetch data for a specific report type."""
    patient_id = filters.get("patient_id")
    user_ids = filters.get("user_ids")
    medication_ids = filters.get("medication_ids")
    device_ids = filters.get("device_ids")
    drug_class = filters.get("drug_class")

    if report_type == ReportType.DISPENSE_SUMMARY:
        return data_service.get_dispense_summary(start_date, end_date, user_ids)
    elif report_type == ReportType.DISPENSE_DETAIL:
        return data_service.get_dispense_detail(start_date, end_date, None, medication_ids, user_ids)[:limit]
    elif report_type == ReportType.INVENTORY_STATUS:
        return data_service.get_inventory_status(device_ids, drug_class)
    elif report_type == ReportType.LOW_STOCK_ALERT:
        return data_service.get_low_stock_items(device_ids)
    elif report_type == ReportType.EXPIRATION_REPORT:
        days = filters.get("expiry_window", 90)
        return data_service.get_expiring_medications(days, device_ids)
    elif report_type == ReportType.CONTROLLED_SUBSTANCE_LOG:
        return data_service.get_controlled_substance_log(start_date, end_date, medication_ids, user_ids)[:limit]
    elif report_type == ReportType.AUDIT_LOG_REPORT:
        event_types = filters.get("event_types")
        severity = filters.get("severity_levels")
        return data_service.get_audit_log_report(start_date, end_date, user_ids, event_types, severity)[:limit]
    elif report_type == ReportType.PATIENT_MEDICATION_HISTORY:
        if not patient_id:
            return []
        return data_service.get_patient_medication_history(patient_id, start_date, end_date, medication_ids)
    elif report_type == ReportType.MEDICATION_USAGE_COST:
        return data_service.get_medication_usage_cost(start_date, end_date, drug_class)
    elif report_type == ReportType.USER_WORKLOAD:
        role = filters.get("role")
        return data_service.get_user_workload(start_date, end_date, role)
    elif report_type == ReportType.DEVICE_UTILIZATION:
        return data_service.get_device_utilization(device_ids)

    return []


def _generate_report_background(
    report_id: str,
    report_type: ReportType,
    format: ReportFormat,
    filters: Optional[Dict[str, Any]],
):
    """Background task to generate report."""
    try:
        from app.core.database import SessionLocal

        db = SessionLocal()
        try:
            data_service = ReportDataService(db)

            start_date = filters.get("start_date") if filters else None
            end_date = filters.get("end_date") if filters else None

            if not start_date:
                start_date = date.today()
            if not end_date:
                end_date = date.today()

            data = _fetch_report_data(
                report_type,
                data_service,
                start_date,
                end_date,
                filters or {},
                limit=10000,
            )

            generator = ReportGenerator()
            content = generator.generate(
                report_type=report_type,
                data=data,
                format=format,
                filters=filters,
            )

            filename = generator.generate_file_name(report_type, format)
            file_path = REPORTS_DIR / filename

            with open(file_path, "wb") as f:
                f.write(content)

            report_jobs[report_id].update({
                "status": ReportStatus.COMPLETED,
                "file_path": str(file_path),
                "download_url": f"/api/v1/reports/download/{report_id}",
                "record_count": len(data),
            })
        finally:
            db.close()

    except Exception as e:
        report_jobs[report_id].update({
            "status": ReportStatus.FAILED,
            "message": str(e),
        })
