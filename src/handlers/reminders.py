"""EventBridge schedule (daily) -> reminder for events starting in the next 24 hours."""
import logging
from datetime import datetime, timedelta, timezone

from common import ISO_FORMAT, client, env, now_iso, scan_all

logger = logging.getLogger()
logger.setLevel(logging.INFO)


def handler(event, context):
    # "now" can be passed in an event for testing; the scheduled event has no such key.
    now = datetime.strptime(event["now"], ISO_FORMAT).replace(tzinfo=timezone.utc) if "now" in event else datetime.now(timezone.utc)
    soon = now + timedelta(hours=24)
    upcoming = scan_all(
        env("EVENTS_TABLE"),
        FilterExpression="#d >= :now AND #d < :soon",
        ExpressionAttributeNames={"#d": "date"},
        ExpressionAttributeValues={":now": {"S": now_iso(now)}, ":soon": {"S": now_iso(soon)}},
    )
    for item in upcoming:
        client("sns").publish(
            TopicArn=env("TOPIC_ARN"),
            Subject="Fest reminder",
            Message=(
                f"Reminder: {item['title']} at {item.get('venue', 'TBA')} starts {item['date']}. "
                f"{int(item.get('registeredCount', 0))} students registered."
            ),
        )
    logger.info("sent %d reminders", len(upcoming))
    return {"reminders": len(upcoming)}
