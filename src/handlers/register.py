"""POST /register - validate a registration and put it on the queue.

The API answers immediately (202). The slow work (writing to the database,
enforcing capacity) happens later in process_registration, so a sudden rush
of students cannot overwhelm the database.
"""
import json
import logging

from common import EMAIL_RE, client, env, now_iso, parse_body, response

logger = logging.getLogger()
logger.setLevel(logging.INFO)


def validate(payload):
    event_id = str(payload.get("eventId", "")).strip()
    name = str(payload.get("name", "")).strip()
    email = str(payload.get("email", "")).strip().lower()
    errors = []
    if not event_id:
        errors.append("eventId is required")
    if not 1 <= len(name) <= 100:
        errors.append("name must be 1-100 characters")
    if len(email) > 254 or not EMAIL_RE.match(email):
        errors.append("email is not valid")
    return {"eventId": event_id, "name": name, "email": email}, errors


def handler(event, context):
    try:
        payload = parse_body(event)
    except ValueError as exc:
        return response(400, {"error": str(exc)})

    data, errors = validate(payload)
    if errors:
        return response(400, {"errors": errors})

    found = client("dynamodb").get_item(
        TableName=env("EVENTS_TABLE"),
        Key={"eventId": {"S": data["eventId"]}},
        ProjectionExpression="eventId",
    )
    if "Item" not in found:
        return response(404, {"error": "event not found"})

    message = {**data, "requestedAt": now_iso()}
    client("sqs").send_message(QueueUrl=env("QUEUE_URL"), MessageBody=json.dumps(message))
    logger.info("queued registration for event %s", data["eventId"])
    return response(202, {"message": "Registration received and queued"})
