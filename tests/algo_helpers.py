from datetime import datetime, timedelta, timezone

from app.algorithms.types import AttemptData

NOW = datetime(2026, 1, 1, tzinfo=timezone.utc)


def att(node, correct, conf=3, days_ago=0.0, q="q"):
    return AttemptData(node, q, correct, conf, NOW - timedelta(days=days_ago))
