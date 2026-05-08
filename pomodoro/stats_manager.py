import json
import os
from datetime import datetime, timedelta


DATA_FILE = os.path.join(os.path.dirname(__file__), "data", "stats.json")


class StatsManager:
    def __init__(self):
        self._ensure_file()

    def _ensure_file(self):
        if not os.path.exists(DATA_FILE):
            os.makedirs(os.path.dirname(DATA_FILE), exist_ok=True)
            with open(DATA_FILE, "w", encoding="utf-8") as f:
                json.dump([], f)

    def _read(self):
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, FileNotFoundError):
            return []

    def _write(self, records):
        with open(DATA_FILE, "w", encoding="utf-8") as f:
            json.dump(records, f, ensure_ascii=False, indent=2)

    def record_focus(self, duration_seconds):
        records = self._read()
        now = datetime.now()
        records.append({
            "date": now.strftime("%Y-%m-%d"),
            "timestamp": now.isoformat(),
            "type": "focus",
            "duration_seconds": duration_seconds,
        })
        self._write(records)

    def today_count(self):
        today = datetime.now().strftime("%Y-%m-%d")
        records = self._read()
        return sum(1 for r in records if r["date"] == today and r["type"] == "focus")

    def week_count(self):
        records = self._read()
        today = datetime.now().date()
        start = today - timedelta(days=today.weekday())
        count = 0
        for r in records:
            try:
                d = datetime.strptime(r["date"], "%Y-%m-%d").date()
                if start <= d <= today and r["type"] == "focus":
                    count += 1
            except ValueError:
                pass
        return count

    def total_count(self):
        records = self._read()
        return sum(1 for r in records if r["type"] == "focus")
