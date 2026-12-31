from datetime import date, datetime, timedelta, timezone

XP_BY_DIFFICULTY = {"easy": 10, "medium": 20, "hard": 40}
MANILA = timezone(timedelta(hours=8))


def today(now=None):
    """Return the date in Philippine time, such as '2027-01-31'."""
    now = now or datetime.now(MANILA)
    return now.astimezone(MANILA).date().isoformat()


def level_info(total_xp):
    """Return the level and the XP earned toward the next one."""
    return {"level": total_xp // 100 + 1, "progress": total_xp % 100}

def streak_length(dates, current):
    """Count consecutive active days up to today or yesterday."""
    done = set(dates)
    day = date.fromisoformat(current)
    if current not in done:
        day -= timedelta(days=1)

    streak = 0
    while day.isoformat() in done:
        streak += 1
        day -= timedelta(days=1)
    return streak