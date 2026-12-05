from conftest import add_event
from handlers.reminders import handler

NOW = "2030-01-01T04:00:00Z"


def test_only_events_in_next_24_hours_get_reminders(aws):
    add_event("soon", date="2030-01-01T16:00:00Z")
    add_event("later", date="2030-01-05T16:00:00Z")
    add_event("past", date="2029-12-31T16:00:00Z")
    assert handler({"now": NOW}, None) == {"reminders": 1}


def test_no_events_no_reminders(aws):
    assert handler({"now": NOW}, None) == {"reminders": 0}
