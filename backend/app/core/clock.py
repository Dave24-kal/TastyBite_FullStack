from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

from app.core.config import RESTAURANT_TIMEZONE


RESTAURANT_TZ = ZoneInfo(RESTAURANT_TIMEZONE)


def restaurant_today() -> date:
    """Today's date on the restaurant's clock."""
    return datetime.now(RESTAURANT_TZ).date()


def start_of_day(day: date) -> datetime:
    """Midnight at the start of `day`, restaurant time, as an aware UTC datetime."""
    return datetime.combine(day, time.min, tzinfo=RESTAURANT_TZ).astimezone(timezone.utc)


def next_midnight() -> datetime:
    """The coming midnight, restaurant time (when "today" ends)."""
    return start_of_day(restaurant_today() + timedelta(days=1))
