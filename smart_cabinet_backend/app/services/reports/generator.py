"""
Report Generator Service

Handles PDF and Excel report generation.
"""

import io
from datetime import datetime
from typing import Any, Dict, List, Optional

from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, Border, Side, PatternFill
from openpyxl.utils import get_column_letter

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
)

from app.services.reports.config import ReportType, ReportFormat, ReportColumn


class BaseReportGenerator:
    """Base class for report generators."""

    def __init__(self, config):
        self.config = config
        self.title = config.name
        self.columns = config.default_columns

    def _format_value(self, value: Any, column: ReportColumn) -> str:
        """Format a value based on column configuration."""
        if value is None:
            return ""

        if column.format:
            if column.format == "currency":
                return f"${value:,.2f}"
            elif column.format == "percentage":
                return f"{value:.1f}%"
            elif column.format == "date":
                if hasattr(value, "strftime"):
                    return value.strftime("%Y-%m-%d")
                return str(value)
            elif column.format == "datetime":
                if hasattr(value, "strftime"):
                    return value.strftime("%Y-%m-%d %H:%M")
                return str(value)

        return str(value)


class ExcelReportGenerator(BaseReportGenerator):
    """Excel report generator with formatting."""

    def __init__(self, config):
        super().__init__(config)
        self.workbook = Workbook()
        self._create_styles()

    def _create_styles(self):
        self.styles = {
            "header": {
                "font": Font(bold=True, color="FFFFFF", size=11),
                "fill": PatternFill(start_color="2563EB", end_color="2563EB", fill_type="solid"),
                "alignment": Alignment(horizontal="center", vertical="center"),
            },
            "data": {
                "font": Font(size=10),
                "alignment": Alignment(vertical="center"),
            },
            "title": {
                "font": Font(bold=True, size=16, color="1E3A8A"),
            },
        }

    def generate(self, data: List[Dict[str, Any]], filters: Optional[Dict[str, Any]] = None) -> bytes:
        """Generate Excel report."""
        ws = self.workbook.active
        ws.title = self.title[:31]

        current_row = 1

        # Title
        ws.merge_cells(f"A1:{get_column_letter(len(self.columns))}1")
        ws.cell(row=current_row, column=1, value=self.title)
        ws.cell(row=current_row, column=1).font = self.styles["title"]["font"]
        ws.row_dimensions[current_row].height = 30
        current_row += 2

        # Filters
        if filters:
            ws.merge_cells(f"A{current_row}:{get_column_letter(len(self.columns))}{current_row}")
            ws.cell(row=current_row, column=1, value="Filters Applied:")
            ws.cell(row=current_row, column=1).font = Font(bold=True, size=10)
            current_row += 1
            for key, value in filters.items():
                if value is not None:
                    ws.cell(row=current_row, column=1, value=f"  {key}: {value}")
                    current_row += 1
            current_row += 1

        # Headers
        for col_idx, column in enumerate(self.columns, 1):
            cell = ws.cell(row=current_row, column=col_idx, value=column.header)
            cell.font = self.styles["header"]["font"]
            cell.fill = self.styles["header"]["fill"]
            cell.alignment = self.styles["header"]["alignment"]
        ws.row_dimensions[current_row].height = 25
        current_row += 1

        # Data
        for row_idx, row_data in enumerate(data):
            style = self.styles["data"]
            for col_idx, column in enumerate(self.columns, 1):
                value = row_data.get(column.key, "")
                formatted = self._format_value(value, column)
                cell = ws.cell(row=current_row, column=col_idx, value=formatted)
                cell.font = style["font"]
                cell.alignment = Alignment(horizontal=column.align, vertical="center")
            current_row += 1

        # Column widths
        for col_idx, column in enumerate(self.columns, 1):
            ws.column_dimensions[get_column_letter(col_idx)].width = column.width or 15

        # Freeze panes
        ws.freeze_panes = f"A{current_row - len(data)}"

        output = io.BytesIO()
        self.workbook.save(output)
        output.seek(0)
        return output.getvalue()


class PDFReportGenerator(BaseReportGenerator):
    """PDF report generator with professional formatting."""

    def __init__(self, config):
        super().__init__(config)
        self.styles = getSampleStyleSheet()
        self._create_custom_styles()

    def _create_custom_styles(self):
        self.styles.add(ParagraphStyle(
            name="ReportTitle",
            parent=self.styles["Heading1"],
            fontSize=20,
            textColor=colors.HexColor("#1E3A8A"),
            spaceAfter=20,
        ))
        self.styles.add(ParagraphStyle(
            name="SectionHeader",
            parent=self.styles["Heading2"],
            fontSize=14,
            textColor=colors.HexColor("#334155"),
            spaceBefore=15,
            spaceAfter=10,
        ))

    def generate(self, data: List[Dict[str, Any]], filters: Optional[Dict[str, Any]] = None) -> bytes:
        """Generate PDF report."""
        output = io.BytesIO()

        doc = SimpleDocTemplate(
            output,
            pagesize=letter,
            rightMargin=0.75 * inch,
            leftMargin=0.75 * inch,
            topMargin=0.75 * inch,
            bottomMargin=0.75 * inch,
        )

        elements = []

        # Title
        elements.append(Paragraph(self.title, self.styles["ReportTitle"]))
        elements.append(Spacer(1, 0.1 * inch))

        # Generated timestamp
        generated_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        elements.append(Paragraph(f"Generated: {generated_at}", self.styles["Normal"]))
        elements.append(Spacer(1, 0.2 * inch))

        # Filters
        if filters:
            elements.append(Paragraph("Filters Applied:", self.styles["SectionHeader"]))
            for key, value in filters.items():
                if value is not None:
                    elements.append(Paragraph(f"- {key}: {value}", self.styles["Normal"]))
            elements.append(Spacer(1, 0.2 * inch))

        # Data table
        if data:
            table_data = [[col.header for col in self.columns]]
            for row_data in data:
                row = [self._format_value(row_data.get(col.key, ""), col) for col in self.columns]
                table_data.append(row)

            col_widths = [1.5 * inch for _ in self.columns]
            table = Table(table_data, colWidths=col_widths)

            table.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2563EB")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, 0), 10),
                ("ALIGN", (0, 0), (-1, 0), "CENTER"),
                ("BOTTOMPADDING", (0, 0), (-1, 0), 12),
                ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
                ("FONTSIZE", (0, 1), (-1, -1), 9),
                ("ALIGN", (0, 1), (-1, -1), "LEFT"),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 1), (-1, -1), 8),
                ("BOTTOMPADDING", (0, 1), (-1, -1), 8),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#E2E8F0")),
            ]))

            elements.append(table)

        doc.build(elements)
        output.seek(0)
        return output.getvalue()


class ReportGenerator:
    """Main report generator."""

    def __init__(self):
        self.generators = {
            ReportFormat.PDF: self._generate_pdf,
            ReportFormat.EXCEL: self._generate_excel,
        }

    def generate(
        self,
        report_type: ReportType,
        data: List[Dict[str, Any]],
        format: ReportFormat,
        filters: Optional[Dict[str, Any]] = None,
    ) -> bytes:
        """Generate report in specified format."""
        from .config import REPORT_REGISTRY

        config = REPORT_REGISTRY.get(report_type)
        if not config:
            raise ValueError(f"Unknown report type: {report_type}")

        generator = self.generators.get(format, self._generate_pdf)
        return generator(config, data, filters)

    def _generate_pdf(self, config, data, filters):
        return PDFReportGenerator(config).generate(data, filters)

    def _generate_excel(self, config, data, filters):
        return ExcelReportGenerator(config).generate(data, filters)

    def generate_file_name(self, report_type: ReportType, format: ReportFormat) -> str:
        """Generate a filename for the report."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        extension = "pdf" if format == ReportFormat.PDF else "xlsx"
        return f"{report_type.value}_{timestamp}.{extension}"
