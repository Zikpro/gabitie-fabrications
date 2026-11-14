"""Production dates, as the job form works them out.

Excel's WORKDAY excludes the start date, skips weekends and skips listed holidays.
"""

from datetime import date, timedelta


def workday(start: date, days: int, holidays: set[date]) -> date:
	"""The date `days` working days after `start` (before it when negative). Zero returns `start`, as WORKDAY does."""
	current = start
	step = 1 if days > 0 else -1
	remaining = abs(days)
	while remaining > 0:
		current += timedelta(days=step)
		if current.weekday() < 5 and current not in holidays:
			remaining -= 1
	return current


def dispatch_day(finishing: date, holidays: set[date]) -> date:
	"""The Friday of the week finishing ends, or that week's last working day if the Friday is a holiday."""
	# Finishing can only fall on a weekend when zero working days leave a weekend start date.
	days_to_friday = (4 - finishing.weekday()) % 7
	current = finishing + timedelta(days=days_to_friday)
	while current in holidays and current > finishing:
		current -= timedelta(days=1)
	return current
