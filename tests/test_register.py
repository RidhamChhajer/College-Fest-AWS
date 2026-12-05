import json

import boto3

from conftest import add_event
from handlers.register import handler


def call(body):
    return handler({"body": json.dumps(body) if not isinstance(body, str) else body}, None)


def test_valid_registration_is_queued(aws):
    import os

    add_event()
    res = call({"eventId": "hack", "name": "Asha", "email": "Asha@Example.com"})
    assert res["statusCode"] == 202
    messages = boto3.client("sqs").receive_message(QueueUrl=os.environ["QUEUE_URL"])["Messages"]
    queued = json.loads(messages[0]["Body"])
    assert queued["email"] == "asha@example.com"  # normalised to lower case
    assert queued["eventId"] == "hack"


def test_invalid_input_is_rejected(aws):
    add_event()
    res = call({"eventId": "hack", "name": "", "email": "not-an-email"})
    assert res["statusCode"] == 400
    assert len(json.loads(res["body"])["errors"]) == 2


def test_unknown_event_returns_404(aws):
    res = call({"eventId": "nope", "name": "Asha", "email": "a@b.co"})
    assert res["statusCode"] == 404


def test_bad_json_returns_400(aws):
    assert call("{not json")["statusCode"] == 400
