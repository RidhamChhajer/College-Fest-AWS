"""Shared helpers for the Lambda handlers."""
import base64
import json
import os
import re
from datetime import datetime, timezone
from decimal import Decimal

import boto3
from boto3.dynamodb.types import TypeDeserializer

ISO_FORMAT = "%Y-%m-%dT%H:%M:%SZ"
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

_clients = {}
_deserializer = TypeDeserializer()


def client(service):
    """Return a cached boto3 client (reused across warm Lambda invocations)."""
    if service not in _clients:
        _clients[service] = boto3.client(service)
    return _clients[service]


def env(name):
    return os.environ[name]


def now_iso(now=None):
    return (now or datetime.now(timezone.utc)).strftime(ISO_FORMAT)


def unmarshal(item):
    """Convert a low-level DynamoDB item ({"S": "x"}) into plain Python values."""
    return {key: _deserializer.deserialize(value) for key, value in item.items()}


def scan_all(table, **kwargs):
    """Scan a whole table, following pagination."""
    ddb = client("dynamodb")
    items, start_key = [], None
    while True:
        if start_key:
            kwargs["ExclusiveStartKey"] = start_key
        page = ddb.scan(TableName=table, **kwargs)
        items.extend(unmarshal(item) for item in page.get("Items", []))
        start_key = page.get("LastEvaluatedKey")
        if not start_key:
            return items


def _json_default(value):
    if isinstance(value, Decimal):
        return int(value) if value == value.to_integral_value() else float(value)
    raise TypeError(f"Cannot serialise {type(value)}")


def response(status, body):
    return {
        "statusCode": status,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps(body, default=_json_default),
    }


def parse_body(event):
    """Parse the JSON body of an API Gateway (HTTP API) event."""
    body = event.get("body") or ""
    if event.get("isBase64Encoded"):
        body = base64.b64decode(body).decode("utf-8")
    try:
        data = json.loads(body)
    except json.JSONDecodeError:
        raise ValueError("body must be valid JSON")
    if not isinstance(data, dict):
        raise ValueError("body must be a JSON object")
    return data
