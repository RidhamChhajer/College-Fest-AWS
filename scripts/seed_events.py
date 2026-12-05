"""Load sample events into the Events table.

Usage:
    python scripts/seed_events.py <EventsTableName> [--region ap-south-1]

The table name is in the stack outputs (EventsTableName).
Dates are set relative to today so the demo always has upcoming events.
One event starts in 20 hours, so the daily reminder function has something to send.
"""
import argparse
from datetime import datetime, timedelta, timezone

import boto3

ISO_FORMAT = "%Y-%m-%dT%H:%M:%SZ"


def sample_events(now):
    def at(**delta):
        return (now + timedelta(**delta)).strftime(ISO_FORMAT)

    return [
        {"eventId": "hackathon", "title": "24-hour Hackathon", "date": at(hours=20), "venue": "Main Auditorium", "capacity": 100},
        {"eventId": "cloud-talk", "title": "Tech Talk: Cloud Careers", "date": at(days=5), "venue": "Seminar Hall 2", "capacity": 3},
        {"eventId": "cultural-night", "title": "Cultural Night", "date": at(days=12), "venue": "Open Air Theatre", "capacity": 250},
    ]


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("table", help="EventsTableName from the stack outputs")
    parser.add_argument("--region", help="AWS region (defaults to your AWS CLI configuration)")
    args = parser.parse_args()

    ddb = boto3.client("dynamodb", region_name=args.region)
    for event in sample_events(datetime.now(timezone.utc)):
        ddb.put_item(
            TableName=args.table,
            Item={
                "eventId": {"S": event["eventId"]},
                "title": {"S": event["title"]},
                "date": {"S": event["date"]},
                "venue": {"S": event["venue"]},
                "capacity": {"N": str(event["capacity"])},
            },
        )
        print(f"added {event['eventId']}: {event['title']} ({event['date']})")


if __name__ == "__main__":
    main()
