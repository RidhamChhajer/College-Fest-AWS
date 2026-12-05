import json

import boto3

from conftest import add_event
from handlers.process_registration import handler, process


def body(email, event_id="hack", name="Student"):
    return json.dumps({"eventId": event_id, "name": name, "email": email})


def registered_count(event_id="hack"):
    item = boto3.client("dynamodb").get_item(TableName="Events", Key={"eventId": {"S": event_id}})["Item"]
    return int(item.get("registeredCount", {"N": "0"})["N"])


def test_registration_is_saved_and_counted(aws):
    add_event()
    assert process(body("a@x.com")) == "registered"
    assert registered_count() == 1
    saved = boto3.client("dynamodb").get_item(
        TableName="Registrations", Key={"eventId": {"S": "hack"}, "email": {"S": "a@x.com"}}
    )
    assert "Item" in saved


def test_duplicate_email_is_ignored(aws):
    add_event()
    process(body("a@x.com"))
    assert process(body("a@x.com")) == "duplicate"
    assert registered_count() == 1


def test_capacity_is_enforced(aws):
    add_event(capacity=2)
    assert process(body("a@x.com")) == "registered"
    assert process(body("b@x.com")) == "registered"
    assert process(body("c@x.com")) == "full"
    assert registered_count() == 2


def test_unknown_event(aws):
    assert process(body("a@x.com", event_id="ghost")) == "unknown_event"


def test_bad_message_is_reported_as_batch_failure(aws):
    add_event()
    records = [
        {"messageId": "good", "body": body("a@x.com")},
        {"messageId": "bad", "body": "{not json"},
    ]
    result = handler({"Records": records}, None)
    assert result == {"batchItemFailures": [{"itemIdentifier": "bad"}]}
    assert registered_count() == 1  # the good message still went through
