from __future__ import annotations

from datetime import date, datetime, time, timedelta
from io import BytesIO
from zoneinfo import ZoneInfo

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter

from app.models.models import Listener, ListenerPaymentDetails, WithdrawalRequest

IST = ZoneInfo("Asia/Kolkata")
COLUMNS = [
    "Withdrawal ID", "Request Date (IST)", "Listener ID", "Listener Name",
    "Phone", "Coins", "Status", "Decision Date (IST)", "Admin",
    "Real Name", "Account Holder", "Bank", "Branch", "Account Number",
    "IFSC", "UPI ID",
]


def _excel_bytes(title: str, headers: list[str], rows: list[list[object]], period: str) -> bytes:
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = title[:31]
    sheet.append([title])
    sheet.merge_cells(start_row=1, start_column=1, end_row=1, end_column=len(headers))
    sheet["A1"].font = Font(bold=True, size=14, color="FFFFFF")
    sheet["A1"].fill = PatternFill("solid", fgColor="243B53")
    sheet.append([f"Generated: {datetime.now(IST).strftime('%Y-%m-%d %H:%M:%S %Z')} | Period: {period}"])
    sheet.merge_cells(start_row=2, start_column=1, end_row=2, end_column=len(headers))
    sheet.append(headers)
    for cell in sheet[3]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="486581")
    for row in rows:
        sheet.append(row)
    sheet.freeze_panes = "A4"
    sheet.auto_filter.ref = f"A3:{get_column_letter(len(headers))}{max(3, sheet.max_row)}"
    for column in sheet.columns:
        letter = get_column_letter(column[0].column)
        width = min(36, max(12, max((len(str(c.value or "")) for c in column), default=0) + 2))
        sheet.column_dimensions[letter].width = width
    output = BytesIO()
    workbook.save(output)
    return output.getvalue()


def build_payment_report(rows, from_date: date | None, to_date: date | None, status: str) -> bytes:
    report_rows = []
    for request, listener, details in rows:
        created = request.created_at
        decided = request.decided_at
        if created and created.tzinfo is None:
            created = created.replace(tzinfo=IST)
        if decided and decided.tzinfo is None:
            decided = decided.replace(tzinfo=IST)
        report_rows.append([
            request.id,
            created.astimezone(IST).strftime("%Y-%m-%d %H:%M:%S") if created else "",
            listener.id, listener.name or "", listener.phone or "", request.coins,
            request.status, decided.astimezone(IST).strftime("%Y-%m-%d %H:%M:%S") if decided else "",
            request.admin_username or "", details.real_name if details else "",
            details.bank_account_holder if details else "", details.bank_name if details else "",
            details.bank_branch if details else "", details.bank_account_number if details else "",
            details.bank_ifsc if details else "", details.upi_id if details else "",
        ])
    period = f"{from_date or 'all'} to {to_date or 'latest'}; status={status}"
    return _excel_bytes("Withdrawal Payments", COLUMNS, report_rows, period)
