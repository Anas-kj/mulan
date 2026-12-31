"""Opening hours: periods per weekday in the shop's local time.

{"mon": [{"open": "11:30", "close": "23:30"}], "fri": [{"open": "18:00", "close": "02:00"}]}

A close at or before the open runs past midnight into the next day. "24:00" means midnight at the
end of the day. A day that is missing or empty is closed.
"""

from datetime import datetime
from zoneinfo import ZoneInfo

DAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")
DAY = 24 * 60
WEEK = 7 * DAY


def _minutes(clock: str) -> int:
    hours, minutes = clock.split(":")
    return int(hours) * 60 + int(minutes)


def week_periods(opening_hours: dict) -> list[tuple[int, int]]:
    """Sorted (start, end) minutes since Monday 00:00. The end can pass WEEK on Sunday night."""
    periods = []
    for day, name in enumerate(DAYS):
        for period in opening_hours.get(name, []):
            start, end = _minutes(period["open"]), _minutes(period["close"])
            if end <= start:
                end += DAY
            periods.append((day * DAY + start, day * DAY + end))
    return sorted(periods)


def has_overlap(opening_hours: dict) -> bool:
    periods = week_periods(opening_hours)
    if not periods:
        return False
    first_again = (periods[0][0] + WEEK, periods[0][1] + WEEK)  # Sunday night against Monday morning
    following = [*periods[1:], first_again]
    return any(end > next_start for (_, end), (next_start, _) in zip(periods, following))


def is_open(opening_hours: dict, timezone: str, now: datetime) -> bool:
    local = now.astimezone(ZoneInfo(timezone))
    minute = local.weekday() * DAY + local.hour * 60 + local.minute
    return any(start <= m < end for start, end in week_periods(opening_hours) for m in (minute, minute + WEEK))
