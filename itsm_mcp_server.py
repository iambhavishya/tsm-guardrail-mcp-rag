import json
from pathlib import Path
from fastmcp import FastMCP

INCIDENTS_FILE = Path(__file__).resolve().parent / "data" / "incidents.json"

mcp = FastMCP("ITSM-Incident-Server")


def _load_incidents() -> list[dict]:
    if not INCIDENTS_FILE.exists():
        return []
    with open(INCIDENTS_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


@mcp.tool()
def get_incident(incident_id: str) -> dict:
    """Look up a single ITSM incident by its ID (e.g., INC1001)."""
    target_id = incident_id.strip().upper()
    for inc in _load_incidents():
        if inc.get("incident_id", "").upper() == target_id:
            return inc
    return {"error": f"Incident {target_id} was not found in incidents.json."}


@mcp.tool()
def search_incidents(
    status: str | None = None,
    priority: str | None = None,
    category: str | None = None,
    limit: int = 5,
) -> list[dict]:
    """Filter incidents by status, priority, or category without using GenAI."""
    results = _load_incidents()

    if status:
        s_lower = status.strip().lower()
        results = [r for r in results if r.get("status", "").lower() == s_lower]

    if priority:
        p_lower = priority.strip().lower()
        results = [r for r in results if p_lower in r.get("priority", "").lower()]

    if category:
        c_lower = category.strip().lower()
        results = [r for r in results if c_lower in r.get("category", "").lower()]

    return results[: max(1, min(limit, 20))]


if __name__ == "__main__":
    mcp.run()