import json

import boto3

from conftest import add_event
from handlers.list_events import handler as list_handler
from handlers.stats import handler as stats_handler


def test_events_sorted_with_seats_left_and_poster(aws):
    add_event("late", "Late Show", "2030-03-01T10:00:00Z", capacity=10)
    add_event("early", "Early Talk", "2030-01-01T10:00:00Z", capacity=5,
              registeredCount={"N": "2"}, posterKey={"S": "early.png"})
    events = json.loads(list_handler({}, None)["body"])["events"]
    assert [e["eventId"] for e in events] == ["early", "late"]
    assert events[0]["seatsLeft"] == 3
    assert "early.png" in events[0]["posterUrl"]
    assert events[1]["posterUrl"] is None


def test_stats_totals(aws):
    add_event("a", capacity=10, registeredCount={"N": "5"})
    add_event("b", capacity=4, registeredCount={"N": "1"})
    stats = json.loads(stats_handler({}, None)["body"])
    assert stats["totalEvents"] == 2
    assert stats["totalRegistrations"] == 6
    assert stats["events"][0]["eventId"] == "a"
    assert stats["events"][0]["percentFull"] == 50.0
