from datetime import timedelta

import pytest
from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.accounts.models import PersonalAccessToken

pytestmark = pytest.mark.django_db


@pytest.fixture
def user():
    return get_user_model().objects.create_user(
        email="dev@example.com", password="test-pass-123"
    )


def make_token(user, **overrides):
    fields = {
        "user": user,
        "name": "laptop",
        "token_prefix": "imgd_abc",
        "token_hash": "a" * 64,
        "scopes": ["read"],
        "expires_at": timezone.now() + timedelta(days=90),
    }
    fields.update(overrides)
    return PersonalAccessToken.objects.create(**fields)


def assert_rejected(user, **overrides):
    with pytest.raises(IntegrityError), transaction.atomic():
        make_token(user, **overrides)


def test_valid_token_is_saved(user):
    assert make_token(user, scopes=["read", "write"]).pk


@pytest.mark.parametrize("scopes", [[], ["admin"], ["read", "admin"]])
def test_bad_scopes_rejected(user, scopes):
    assert_rejected(user, scopes=scopes)


def test_raw_token_cannot_be_stored_as_hash(user):
    assert_rejected(user, token_hash="imgd_this-is-a-raw-token")


def test_hash_is_unique(user):
    make_token(user)
    assert_rejected(user, name="second")