from datetime import timedelta

import pytest
from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.incidents.models import Incident
from apps.issues.models import Issue
from apps.workspace.models import App

pytestmark = pytest.mark.django_db


@pytest.fixture
def issue(app, user):
    return Issue.objects.create(app=app, number=1, title="x", type="outage", reporter=user)


def declare(issue, **overrides):
    now = timezone.now()
    fields = {"severity": 1, "declared_at": now, "ack_deadline_at": now, **overrides}
    return Incident.objects.create(issue=issue, **fields)


def assert_rejected(action):
    with pytest.raises(IntegrityError), transaction.atomic():
        action()


def test_bad_severity_is_rejected(issue):
    assert_rejected(lambda: declare(issue, severity=4))


def test_one_incident_per_issue(issue):
    declare(issue)
    assert_rejected(lambda: declare(issue))


def test_cannot_acknowledge_before_declaring(issue):
    earlier = timezone.now() - timedelta(hours=1)
    assert_rejected(lambda: declare(issue, acknowledged_at=earlier))


def test_ack_timeout_must_be_positive(db):
    assert_rejected(
        lambda: App.objects.create(
            key="ABC", name="x", slug="x", ack_timeout_sev1_min=0
        )
    )