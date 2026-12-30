import pytest
from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.accounts.models import EmailOTP


def test_attempts_are_capped(user):
    with pytest.raises(IntegrityError), transaction.atomic():
        EmailOTP.objects.create(
            user=user, purpose="verify_email", code_hash="x",
            expires_at=timezone.now(), attempts=6,
        )