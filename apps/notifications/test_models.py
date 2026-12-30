import pytest
from django.db import IntegrityError, transaction

from apps.notifications.models import Notification

pytestmark = pytest.mark.django_db


def test_dedupe_key_is_unique_per_recipient(user):
    def notify(key):
        Notification.objects.create(recipient=user, type="x", dedupe_key=key)

    notify(None)
    notify(None)
    notify("escalation-1")
    with pytest.raises(IntegrityError), transaction.atomic():
        notify("escalation-1")