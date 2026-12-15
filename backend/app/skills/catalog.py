"""Read-only capability catalog for the Skills Library (Phase 3).

Built from the live tool registry so every card matches a real registered tool.
This is a *description* layer only: it never executes a tool and it never
changes permissions.
"""

from __future__ import annotations

from typing import Any, Dict, List

_RISK_BY_PERMISSION = {
    0: {"level": 0, "label": "Read-only", "note": "Inspects or reads; no changes."},
    1: {"level": 1, "label": "Write", "note": "Creates or changes local content."},
    2: {"level": 2, "label": "System", "note": "Touches system state or settings."},
    3: {"level": 3, "label": "Dangerous", "note": "Can delete or run commands; always asks first."},
}
_CATEGORY_LABELS = {
    "memory": "Memory",
    "coding": "Coding",
    "filesystem": "Files",
    "research": "Research",
    "media": "Media",
    "system": "System",
    "communication": "Communication",
    "browser": "Browser",
    "git": "Git",
    "security": "Security",
    "calendar": "Calendar",
    "notes": "Notes",
    "search": "Search",
    "misc": "Other",
}


def _bounded(value: Any, limit: int) -> str:
    text = " ".join(str(value or "").split())
    return text[:limit]


def build_skill_catalog() -> List[Dict[str, Any]]:
    """Return bounded cards for every registered tool, sorted by category then name."""
    from backend.app.tools.tool_registry import ToolRegistry

    cards: List[Dict[str, Any]] = []
    for tool in ToolRegistry().get_all_tools():
        permission = int(getattr(tool, "permission_level", 1) or 1)
        risk = _RISK_BY_PERMISSION.get(permission, _RISK_BY_PERMISSION[1])
        category = str(getattr(tool, "category", "misc") or "misc").lower()
        cards.append(
            {
                "id": _bounded(getattr(tool, "id", ""), 80),
                "name": _bounded(getattr(tool, "name", ""), 120),
                "description": _bounded(getattr(tool, "description", ""), 400),
                "category": category,
                "category_label": _CATEGORY_LABELS.get(category, category.title() or "Other"),
                "risk": risk,
                "tags": [_bounded(tag, 40) for tag in list(getattr(tool, "tags", []) or [])[:8]],
            }
        )
    cards.sort(key=lambda card: (card["category"], card["name"].lower()))
    return cards


def catalog_summary(cards: List[Dict[str, Any]]) -> Dict[str, Any]:
    categories: Dict[str, int] = {}
    risky = 0
    for card in cards:
        categories[card["category"]] = categories.get(card["category"], 0) + 1
        if card["risk"]["level"] >= 2:
            risky += 1
    return {
        "total": len(cards),
        "categories": categories,
        "requires_approval_or_higher": risky,
        "note": "Descriptions come from the registered tools. A card is not proof that a tool ran successfully.",
    }
