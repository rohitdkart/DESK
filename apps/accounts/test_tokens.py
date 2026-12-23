from datetime import timedelta

import pytest
from django.contrib.auth import get_user_model
from django.utils import timezone

from apps.accounts.models import PersonalAccessToken
from apps.accounts.tokens import (
    authenticate_token,
    create_token,
    hash_token,
    revoke_token,
)

pytestmark = pytest.mark.django_db


def make_user(email):
    return get_user_model().objects.create_user(email=email, password="test-pass-123")


@pytest.fixture
def user():
    return make_user("dev@example.com")


@pytest.fixture
def issued(user):
    return create_token(user=user, name="laptop", scopes=["read"])


def test_only_the_hash_is_stored(issued):
    token, raw = issued
    token.refresh_from_db()
    assert token.token_hash == hash_token(raw)
    assert raw not in (token.name, token.token_prefix, token.token_hash)


def test_valid_token_authenticates(user, issued):
    _, raw = issued
    assert authenticate_token(raw).user == user


@pytest.mark.parametrize("raw", ["", "nonsense", "imgd_wrong"])
def test_unknown_token_is_refused(issued, raw):
    assert authenticate_token(raw) is None


def test_expired_token_is_refused(issued):
    token, raw = issued
    PersonalAccessToken.objects.filter(pk=token.pk).update(
        expires_at=timezone.now() - timedelta(seconds=1)
    )
    assert authenticate_token(raw) is None


def test_revoked_token_is_refused(user, issued):
    token, raw = issued
    assert revoke_token(user=user, token_id=token.pk)
    assert authenticate_token(raw) is None


def test_inactive_owner_is_refused(user, issued):
    _, raw = issued
    user.is_active = False
    user.save()
    assert authenticate_token(raw) is None


def test_cannot_revoke_someone_elses_token(issued):
    token, raw = issued
    other = make_user("other@example.com")
    assert not revoke_token(user=other, token_id=token.pk)
    assert authenticate_token(raw) is not None


@pytest.mark.parametrize(
    "bad",
    [{"name": "  "}, {"scopes": []}, {"scopes": ["admin"]}, {"days": 0}, {"days": 91}],
)
def test_bad_input_is_refused(user, bad):
    args = {"name": "laptop", "scopes": ["read"], "days": 30, **bad}
    with pytest.raises(ValueError):
        create_token(user=user, **args)


def test_last_used_is_not_rewritten_on_every_call(issued):
    _, raw = issued
    first = authenticate_token(raw).last_used_at
    assert authenticate_token(raw).last_used_at == first