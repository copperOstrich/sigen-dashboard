"""A year of car charging, day by day, for the calendar on the Car charging panel.

Each day's kWh comes from the dashboard's own daily totals (so days before charging sessions were
recorded count too); cost and how much came from the grid come from the charging sessions that
started that day. Summary figures: this month, this year (calendar), the share of the last year's
charging that didn't come from the grid, and the cost per 100 km at the car's efficiency.
"""
from datetime import date, datetime, timedelta

WEEKS = 53


def calendar(store, sessions, tz, today=None, kwh_per_100km=None):
    today = today or datetime.now(tz).date()
    # start on the Sunday 52 weeks back, like GitHub's graph
    start = today - timedelta(days=(today.weekday() + 1) % 7 + 7 * (WEEKS - 1))
    daily = {d["day"]: d for d in store.daily((date.today() - start).days + 2)}
    by_day = {}
    for s in sessions:
        day = datetime.fromtimestamp(s["start"], tz).date().isoformat()
        b = by_day.setdefault(day, {"kwh": 0.0, "grid": 0.0, "cost": 0.0, "priced": False})
        b["kwh"] += s.get("kwh") or 0.0
        b["grid"] += s.get("grid_kwh") or 0.0
        f = s.get("fuel") or {}
        c = f.get("charge_cost") if f.get("charge_cost") is not None else s.get("cost")
        if c is not None:
            b["cost"] += c
            b["priced"] = True
    first = min([d for d in daily if (daily[d].get("ev") or 0) > 0.05] + list(by_day) or [None], key=lambda x: x or "9")
    days, d = [], start
    while d <= today:
        k = d.isoformat()
        ev = (daily.get(k) or {}).get("ev")
        s = by_day.get(k)
        kwh = ev if ev is not None else (s["kwh"] if s else None)
        row = {"day": k, "kwh": round(kwh, 1) if kwh is not None else None}
        if s and s["kwh"] > 0.05:
            row["solar_pct"] = round(max(0.0, min(100.0, (1 - s["grid"] / s["kwh"]) * 100)))
            if s["priced"]:
                row["cost"] = round(s["cost"], 2)
        if k not in daily and not s:
            row["recorded"] = False          # before the dashboard was running
        days.append(row)
        d += timedelta(days=1)

    month, year = today.isoformat()[:7], today.isoformat()[:4]
    kwh_sum = lambda pred: round(sum(r["kwh"] or 0 for r in days if pred(r["day"])), 1)
    year_ago = (today - timedelta(days=365)).isoformat()
    recent = [s for s in sessions if datetime.fromtimestamp(s["start"], tz).date().isoformat() > year_ago]
    tot = sum(s.get("kwh") or 0 for s in recent)
    grid = sum(s.get("grid_kwh") or 0 for s in recent)
    priced = [s for s in recent if ((s.get("fuel") or {}).get("charge_cost") is not None or s.get("cost") is not None)
              and (s.get("kwh") or 0) > 0.05]
    pk = sum(s["kwh"] for s in priced)
    pc = sum((s.get("fuel") or {}).get("charge_cost") if (s.get("fuel") or {}).get("charge_cost") is not None
             else s["cost"] for s in priced)
    levels = sorted(r["kwh"] for r in days if (r["kwh"] or 0) > 0.05)
    return {
        "days": days, "first": first,
        "month_kwh": kwh_sum(lambda k: k.startswith(month)),
        "year_kwh": kwh_sum(lambda k: k.startswith(year)),
        "charging_days": sum(1 for r in days if (r["kwh"] or 0) > 0.05),
        "solar_pct": round(max(0.0, min(100.0, (1 - grid / tot) * 100))) if tot > 1 else None,
        "cost_per_100km": round(pc / pk * kwh_per_100km, 2) if pk > 1 and kwh_per_100km else None,
        "c_per_kwh": round(pc / pk * 100, 1) if pk > 1 else None,
        # colour steps (kWh): quarters of the charging days, so the scale fits how this car charges
        "steps": [round(levels[int(len(levels) * q)], 1) for q in (0.25, 0.5, 0.75)] if len(levels) >= 4 else [5, 15, 30],
    }
