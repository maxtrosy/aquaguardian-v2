from typing import Dict, List


def recommendation_priority(severity: str) -> str:
    priorities: Dict[str, str] = {
        "normal": "low",
        "low": "low",
        "medium": "medium",
        "high": "high",
    }
    return priorities.get(severity, "medium")


def fallback_recommendations() -> List[str]:
    return ["Continuar monitoreo regular."]
