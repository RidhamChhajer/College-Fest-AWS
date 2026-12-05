import os

import boto3
import pytest
from moto import mock_aws

import common


@pytest.fixture
def aws():
    """Fake AWS (moto) with the same resources the CloudFormation template creates."""
    os.environ.update(
        AWS_ACCESS_KEY_ID="test",
        AWS_SECRET_ACCESS_KEY="test",
        AWS_DEFAULT_REGION="us-east-1",
        EVENTS_TABLE="Events",
        REGISTRATIONS_TABLE="Registrations",
        POSTERS_BUCKET="posters-test",
    )
    with mock_aws():
        common._clients.clear()
        ddb = boto3.client("dynamodb")
        ddb.create_table(
            TableName="Events",
            AttributeDefinitions=[{"AttributeName": "eventId", "AttributeType": "S"}],
            KeySchema=[{"AttributeName": "eventId", "KeyType": "HASH"}],
            BillingMode="PAY_PER_REQUEST",
        )
        ddb.create_table(
            TableName="Registrations",
            AttributeDefinitions=[
                {"AttributeName": "eventId", "AttributeType": "S"},
                {"AttributeName": "email", "AttributeType": "S"},
            ],
            KeySchema=[
                {"AttributeName": "eventId", "KeyType": "HASH"},
                {"AttributeName": "email", "KeyType": "RANGE"},
            ],
            BillingMode="PAY_PER_REQUEST",
        )
        sqs = boto3.client("sqs")
        os.environ["QUEUE_URL"] = sqs.create_queue(QueueName="registrations")["QueueUrl"]
        os.environ["TOPIC_ARN"] = boto3.client("sns").create_topic(Name="notifications")["TopicArn"]
        boto3.client("s3").create_bucket(Bucket="posters-test")
        yield


def add_event(event_id="hack", title="Hackathon", date="2030-01-01T10:00:00Z", capacity=2, **extra):
    item = {
        "eventId": {"S": event_id},
        "title": {"S": title},
        "date": {"S": date},
        "venue": {"S": "Main Hall"},
        "capacity": {"N": str(capacity)},
    }
    item.update(extra)
    boto3.client("dynamodb").put_item(TableName="Events", Item=item)
