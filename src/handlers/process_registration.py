"""SQS -> DynamoDB worker.

Writes the registration and increases the event's counter in ONE transaction,
so two students can never take the last seat and the same email cannot register
twice for the same event.
"""
import json
import logging

from common import client, env, now_iso

logger = logging.getLogger()
logger.setLevel(logging.INFO)


def _is_failed_condition(reasons, index):
    return len(reasons) > index and reasons[index] == "ConditionalCheckFailed"


def process(body):
    """Handle one queued registration. Returns what happened as a string."""
    data = json.loads(body)
    ddb = client("dynamodb")
    events_table = env("EVENTS_TABLE")

    found = ddb.get_item(TableName=events_table, Key={"eventId": {"S": data["eventId"]}})
    event = found.get("Item")
    if not event:
        return "unknown_event"
    capacity = int(event["capacity"]["N"])

    try:
        ddb.transact_write_items(
            TransactItems=[
                {
                    "Put": {
                        "TableName": env("REGISTRATIONS_TABLE"),
                        "Item": {
                            "eventId": {"S": data["eventId"]},
                            "email": {"S": data["email"]},
                            "name": {"S": data["name"]},
                            "registeredAt": {"S": now_iso()},
                        },
                        "ConditionExpression": "attribute_not_exists(eventId)",
                    }
                },
                {
                    "Update": {
                        "TableName": events_table,
                        "Key": {"eventId": {"S": data["eventId"]}},
                        "UpdateExpression": "ADD registeredCount :one",
                        "ConditionExpression": "attribute_not_exists(registeredCount) OR registeredCount < :cap",
                        "ExpressionAttributeValues": {":one": {"N": "1"}, ":cap": {"N": str(capacity)}},
                    }
                },
            ]
        )
    except ddb.exceptions.TransactionCanceledException as exc:
        reasons = [r.get("Code") for r in exc.response.get("CancellationReasons", [])]
        if _is_failed_condition(reasons, 0):
            return "duplicate"
        if _is_failed_condition(reasons, 1):
            return "full"
        raise

    try:
        client("sns").publish(
            TopicArn=env("TOPIC_ARN"),
            Subject="New fest registration",
            Message=f"{data['name']} registered for {event['title']['S']}.",
        )
    except Exception:  # the notification is best-effort; the registration is already saved
        logger.exception("could not publish notification")
    return "registered"


def handler(event, context):
    failures = []
    for record in event["Records"]:
        try:
            result = process(record["body"])
            logger.info("message %s: %s", record["messageId"], result)
        except Exception:
            logger.exception("message %s failed", record["messageId"])
            failures.append({"itemIdentifier": record["messageId"]})
    # Only failed messages go back to the queue (and later to the dead-letter queue).
    return {"batchItemFailures": failures}
