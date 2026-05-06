import hashlib
import json
from datetime import datetime, date
from pathlib import Path
from typing import Any


def make_cache_key(*args: Any) -> str:
    payload = json.dumps(args, sort_keys=True, default=str)
    return hashlib.md5(payload.encode()).hexdigest()


def save_json(data: Any, path: str | Path) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2, default=str)


def load_json(path: str | Path) -> Any:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def format_currency(value: float, currency: str = "TWD") -> str:
    symbols = {"TWD": "NT$", "USD": "$", "HKD": "HK$", "JPY": "¥", "EUR": "€", "GBP": "£"}
    sym = symbols.get(currency, currency + " ")
    return f"{sym}{value:,.2f}"


def date_range_str(start: date, end: date) -> str:
    return f"{start.isoformat()} ~ {end.isoformat()}"


def pct_change_color(value: float) -> str:
    if value > 0:
        return "green"
    elif value < 0:
        return "red"
    return "gray"


def truncate_text(text: str, max_len: int = 200) -> str:
    return text if len(text) <= max_len else text[:max_len] + "..."
