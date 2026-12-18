"""Listener presence history and daily activity report helpers."""
from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

from app.models.models import ListenerActivity

ACTIVITY_TIMEZONE = ZoneInfo("Asia/Kolkata")


def set_listener_presence(db, listener, reason: str, **changes) -> None:
    """Apply presence fields and append a timestamped event when state changes.

    The first invocation records a tracking_started baseline. Later rows are
    written only when effective online/offline state changes, avoiding noise
    from repeated status requests.
    """
    before = bool(listener.is_logged_in) and bool(listener.is_online) and not bool(listener.admin_forced_offline)
    for key, value in changes.items():
        setattr(listener, key, value)
    after = bool(listener.is_logged_in) and bool(listener.is_online) and not bool(listener.admin_forced_offline)
    has_history = db.query(ListenerActivity.id).filter(
        ListenerActivity.listener_id == listener.id
    ).first()
    now = datetime.now(timezone.utc)
    if not has_history:
        db.add(ListenerActivity(
            listener_id=listener.id,
            is_online=before,
            reason="tracking_started",
            occurred_at=now,
        ))
    if before != after:
        db.add(ListenerActivity(
            listener_id=listener.id,
            is_online=after,
            reason=reason,
            occurred_at=now,
        ))


def activity_report(listener, first, previous, events, from_date, to_date, now, page, page_size):
    """Build IST daily totals and paginated state-change history."""
    start = datetime.combine(from_date, time.min, ACTIVITY_TIMEZONE).astimezone(timezone.utc)
    end = min(datetime.combine(to_date + timedelta(days=1), time.min, ACTIVITY_TIMEZONE).astimezone(timezone.utc), now)
    prior = previous or (first if first and first.occurred_at <= start else None)
    state = bool(prior.is_online) if prior else None
    cursor = max(start, prior.occurred_at) if prior else start
    totals = {"online_seconds": 0, "offline_seconds": 0, "untracked_seconds": 0}
    days = []
    event_list = sorted(events, key=lambda e: (e.occurred_at, e.id))
    day_start = start
    event_index = 0

    while day_start < end:
        next_day = min(day_start + timedelta(days=1), end)
        day_events = []
        while event_index < len(event_list) and event_list[event_index].occurred_at < next_day:
            if event_list[event_index].occurred_at >= day_start:
                day_events.append(event_list[event_index])
            event_index += 1
        online = offline = untracked = 0
        segment_start = day_start
        for event in day_events:
            event_time = max(day_start, min(event.occurred_at, next_day))
            seconds = max(0, int((event_time - segment_start).total_seconds()))
            if state is True:
                online += seconds
            elif state is False:
                offline += seconds
            else:
                untracked += seconds
            segment_start = event_time
            state = bool(event.is_online)
        seconds = max(0, int((next_day - segment_start).total_seconds()))
        if state is True:
            online += seconds
        elif state is False:
            offline += seconds
        else:
            untracked += seconds
        totals["online_seconds"] += online
        totals["offline_seconds"] += offline
        totals["untracked_seconds"] += untracked
        days.append({
            "date": day_start.astimezone(ACTIVITY_TIMEZONE).date().isoformat(),
            "online_seconds": online,
            "offline_seconds": offline,
            "untracked_seconds": untracked,
        })
        day_start = next_day

    total_events = len(event_list)
    total_pages = max(1, (total_events + page_size - 1) // page_size)
    page_events = event_list[(page - 1) * page_size:page * page_size]
    last_online = next((e.occurred_at for e in reversed(event_list) if e.is_online), None)
    last_offline = next((e.occurred_at for e in reversed(event_list) if not e.is_online), None)
    return {
        "listener_id": listener.id,
        "from_date": from_date.isoformat(),
        "to_date": to_date.isoformat(),
        "totals": totals,
        "days": days,
        "events": [{
            "id": e.id,
            "occurred_at": e.occurred_at.isoformat(),
            "is_online": bool(e.is_online),
            "reason": e.reason,
        } for e in page_events],
        "page": page,
        "page_size": page_size,
        "total_events": total_events,
        "total_pages": total_pages,
        "last_online_at": last_online.isoformat() if last_online else None,
        "last_offline_at": last_offline.isoformat() if last_offline else None,
    }
