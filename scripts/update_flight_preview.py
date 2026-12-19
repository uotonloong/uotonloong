
"""Render the GitHub README preview; the live controls are served by FlightBoard Pages."""
from datetime import datetime, timedelta, timezone
from html import escape
import json
from pathlib import Path
import re
from urllib.request import urlopen

SNAPSHOT = "https://huggingface.co/buckets/milleleaf/hk-airport-flights/resolve/live/flights.json"
ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "assets" / "flightboard-departures.svg"
HK = timezone(timedelta(hours=8))
RULES = [
    ("cancel", "取消", "#ffb382"), ("delay", "延误", "#ffb382"),
    ("boarding soon", "即将登机", "#9ee4c2"), ("boarding", "登机中", "#9ee4c2"),
    ("final call", "催促登机", "#9ee4c2"), ("gate closed", "登机结束", "#ffb382"),
    ("dep", "已起飞", "#9ee4c2"), ("est", "预计", "#b5c8db"), ("divert", "备降", "#ffb382"),
]


def render(data, now):
    at = datetime.fromisoformat(data["fetched_at"])
    age = now - at
    if age < -timedelta(minutes=10) or age > timedelta(hours=72):
        return unavailable()
    stale = age > timedelta(minutes=45)
    anchor = at if stale else now
    start, end = anchor - timedelta(minutes=15), anchor + timedelta(hours=6)
    candidates = {}
    for f in data["flights"]:
        if not isinstance(f, dict) or f.get("arrival") is not False or f.get("cargo") is not False:
            continue
        date, time = f.get("date"), f.get("time")
        if not isinstance(date, str) or not isinstance(time, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", date) or not re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", time):
            continue
        try:
            planned = datetime.fromisoformat(f"{date}T{time}:00").replace(tzinfo=HK)
        except ValueError:
            continue
        if not start <= planned <= end:
            continue
        flights = f.get("flight")
        if not isinstance(flights, list) or not flights or not isinstance(flights[0], dict):
            continue
        number = re.sub(r"\s+", "", str(flights[0].get("no", ""))).upper()
        route = f.get("destination")
        dest = next((x for x in route if isinstance(x, str) and re.fullmatch(r"[A-Z0-9]{3}", x)), None) if isinstance(route, list) else None
        if not dest or not re.fullmatch(r"[A-Z0-9]{2,8}", number):
            continue
        raw = str(f.get("status_kind") or f.get("status") or "").strip().lower()
        label, tone = next(((label, tone) for prefix, label, tone in RULES if raw.startswith(prefix)), ("计划" if raw in ("", "unknown", "n/a", "未提供") else "—", "#b5c8db"))
        candidates[(planned, number, dest)] = (time, number, dest, label, tone)
    return draw([candidates[k] for k in sorted(candidates)[:4]], "历史快照" if stale else "快照预览")


def unavailable():
    return draw([], "快照暂不可用")


def draw(rows, note):
    lines = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="590" height="202" viewBox="0 0 590 202" role="img" aria-labelledby="preview-title">',
        '<title id="preview-title">出发航班四行预览</title><defs><clipPath id="frame"><rect width="590" height="202" rx="12"/></clipPath></defs>',
        '<g clip-path="url(#frame)" font-family="system-ui, Microsoft YaHei, sans-serif" font-size="19">',
        '<rect width="590" height="202" fill="#0b1727"/><rect width="590" height="42" fill="#245a75"/>',
        '<text x="295" y="28" fill="#f5fbff" font-size="21" text-anchor="middle" font-weight="700">出发</text>',
    ]
    if note:
        lines.append(f'<text x="568" y="28" fill="#ffe1a2" text-anchor="end" font-size="14">{escape(note)}</text>')
    for i in range(4):
        y = 42 + i * 40
        time, no, dest, status, tone = rows[i] if i < len(rows) else ("—", "—", "—", "—", "#b5c8db")
        lines.append(f'<rect y="{y}" width="590" height="40" fill="{("#0d1b2e","#0b1727")[i%2]}"/><path d="M0 {y}h590" stroke="#27384e"/>')
        lines.append(f'<text y="{y+26}" fill="#e5edf6"><tspan x="24" fill="#ffe097" font-weight="700">{escape(time)}</tspan><tspan x="162" font-weight="650">{escape(no)}</tspan><tspan x="315">{escape(dest)}</tspan><tspan x="568" text-anchor="end" fill="{tone}">{escape(status)}</tspan></text>')
    return "\n".join([*lines, "</g></svg>", ""])


def main():
    try:
        with urlopen(SNAPSHOT, timeout=20) as f:
            payload = f.read(12_000_001)
        if len(payload) > 12_000_000:
            raise ValueError("oversized snapshot")
        svg = render(json.loads(payload), datetime.now(timezone.utc))
    except (OSError, ValueError, TypeError, KeyError):
        svg = unavailable()
    with TARGET.open("w", encoding="utf-8", newline="\n") as f:
        f.write(svg)


if __name__ == "__main__":
    main()
