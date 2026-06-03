from datetime import datetime
from typing import Any, Iterable, List


def iso(value: Any) -> Any:
    if isinstance(value, datetime):
        return value.isoformat()
    return value


def recommendation_texts(items: Iterable[Any]) -> List[str]:
    return [item.text for item in items]
