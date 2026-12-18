"""Day/night billing window configuration, expressed as IST wall-clock times."""
from dataclasses import dataclass
from datetime import time
import re
from pydantic import BaseModel, field_validator
from sqlalchemy import and_, or_, cast, func, Time

from app.models.models import BillingSchedule


class BillingScheduleUpdate(BaseModel):
    day_start: str
    day_end: str
    night_start: str
    night_end: str

    @field_validator("day_start", "day_end", "night_start", "night_end")
    @classmethod
    def valid_hhmm(cls, value: str) -> str:
        value = value.strip()
        if not re.fullmatch(r"(?:[01][0-9]|2[0-3]):[0-5][0-9]", value):
            raise ValueError("Times must use HH:MM format")
        return value

    def model_post_init(self, __context) -> None:
        if self.day_start == self.day_end:
            raise ValueError("Day start and end must be different")
        if self.night_start != self.day_end or self.night_end != self.day_start:
            raise ValueError("Day and night must cover 24 hours without gaps or overlaps")

    def minute_values(self) -> dict:
        return self.model_dump()


@dataclass(frozen=True)
class BillingWindow:
    day_start: str
    day_end: str
    night_start: str
    night_end: str

    def as_dict(self) -> dict:
        return {
            "day_start": self.day_start,
            "day_end": self.day_end,
            "night_start": self.night_start,
            "night_end": self.night_end,
        }

    def sql_is_day(self, timestamp_expression):
        local_time = cast(func.timezone("Asia/Kolkata", timestamp_expression), Time)
        start = time.fromisoformat(self.day_start)
        end = time.fromisoformat(self.day_end)
        if start < end:
            return and_(local_time >= start, local_time < end)
        return or_(local_time >= start, local_time < end)


def get_billing_window(db) -> BillingWindow:
    row = db.get(BillingSchedule, 1)
    if row is None:
        # Backward-compatible default split; admins can change it from the panel.
        return BillingWindow("06:00", "18:00", "18:00", "06:00")
    return BillingWindow(row.day_start, row.day_end, row.night_start, row.night_end)
