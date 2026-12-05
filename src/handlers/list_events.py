"""GET /events - upcoming events with seats left and a temporary poster link."""
from common import client, env, response, scan_all


def handler(event, context):
    s3 = client("s3")
    events = []
    for item in scan_all(env("EVENTS_TABLE")):
        capacity = int(item.get("capacity", 0))
        registered = int(item.get("registeredCount", 0))
        entry = {
            "eventId": item["eventId"],
            "title": item.get("title", ""),
            "date": item.get("date", ""),
            "venue": item.get("venue", ""),
            "capacity": capacity,
            "registered": registered,
            "seatsLeft": max(capacity - registered, 0),
            "posterUrl": None,
        }
        if item.get("posterKey"):
            entry["posterUrl"] = s3.generate_presigned_url(
                "get_object",
                Params={"Bucket": env("POSTERS_BUCKET"), "Key": item["posterKey"]},
                ExpiresIn=3600,
            )
        events.append(entry)
    events.sort(key=lambda e: e["date"])
    return response(200, {"events": events})
