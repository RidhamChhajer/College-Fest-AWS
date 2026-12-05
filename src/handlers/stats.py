"""GET /stats - numbers for the organisers' dashboard."""
from common import env, response, scan_all


def handler(event, context):
    rows = []
    for item in scan_all(env("EVENTS_TABLE")):
        capacity = int(item.get("capacity", 0))
        registered = int(item.get("registeredCount", 0))
        rows.append(
            {
                "eventId": item["eventId"],
                "title": item.get("title", ""),
                "registered": registered,
                "capacity": capacity,
                "percentFull": round(100 * registered / capacity, 1) if capacity else 0,
            }
        )
    rows.sort(key=lambda r: r["registered"], reverse=True)
    return response(
        200,
        {
            "totalEvents": len(rows),
            "totalRegistrations": sum(r["registered"] for r in rows),
            "events": rows,
        },
    )
