from __future__ import annotations

from datetime import date, datetime, time, timedelta
from io import BytesIO
from zoneinfo import ZoneInfo

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter
from sqlalchemy.orm import Session

from app.models.models import Listener, ListenerCoinTransaction, ListenerPaymentDetails

IST = ZoneInfo("Asia/Kolkata")
HEADERS = [
    "Transaction ID", "Date (IST)", "Listener ID", "Listener Name", "Phone",
    "Coin Amount", "Reason", "Call ID", "Real Name", "Account Holder",
    "Bank", "Branch", "Account Number", "IFSC", "UPI ID",
]


def build_complete_payment_report(db: Session, from_date: date, to_date: date) -> bytes:
    start = datetime.combine(from_date, time.min, IST)
    end = datetime.combine(to_date + timedelta(days=1), time.min, IST)
    records = (
        db.query(ListenerCoinTransaction, Listener, ListenerPaymentDetails)
        .join(Listener, Listener.id == ListenerCoinTransaction.listener_id)
        .outerjoin(ListenerPaymentDetails, ListenerPaymentDetails.listener_id == Listener.id)
        .filter(ListenerCoinTransaction.created_at >= start, ListenerCoinTransaction.created_at < end)
        .order_by(ListenerCoinTransaction.created_at, ListenerCoinTransaction.id)
        .yield_per(500)
    )

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Listener Payments"
    sheet.append(["Complete Listener Payment Report"])
    sheet.merge_cells(start_row=1, start_column=1, end_row=1, end_column=len(HEADERS))
    sheet["A1"].font = Font(bold=True, size=14, color="FFFFFF")
    sheet["A1"].fill = PatternFill("solid", fgColor="243B53")
    sheet.append([f"Period: {from_date} to {to_date} | Timezone: Asia/Kolkata"])
    sheet.merge_cells(start_row=2, start_column=1, end_row=2, end_column=len(HEADERS))
    sheet.append(HEADERS)
    for cell in sheet[3]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="486581")

    for transaction, listener, details in records:
        created = transaction.created_at
        if created and created.tzinfo is None:
            created = created.replace(tzinfo=IST)
        sheet.append([
            transaction.id,
            created.astimezone(IST).strftime("%Y-%m-%d %H:%M:%S") if created else "",
            listener.id, listener.name or "", listener.phone or "",
            transaction.amount, transaction.reason or "", transaction.call_id or "",
            details.real_name if details else "",
            details.bank_account_holder if details else "",
            details.bank_name if details else "",
            details.bank_branch if details else "",
            details.bank_account_number if details else "",
            details.bank_ifsc if details else "",
            details.upi_id if details else "",
        ])

    sheet.freeze_panes = "A4"
    sheet.auto_filter.ref = f"A3:{get_column_letter(len(HEADERS))}{max(3, sheet.max_row)}"
    for column in sheet.columns:
        letter = get_column_letter(column[0].column)
        width = min(36, max(12, max((len(str(cell.value or "")) for cell in column), default=0) + 2))
        sheet.column_dimensions[letter].width = width
    output = BytesIO()
    workbook.save(output)
    return output.getvalue()
