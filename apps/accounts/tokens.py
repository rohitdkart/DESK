import hashlib
import secrets
from datetime import timedelta

from django.utils import timezone

from apps.accounts.models import PersonalAccessToken, TokenScope

TOKEN_MARKER = "imgd_"
PREFIX_LENGTH = 12
MAX_LIFETIME_DAYS = 90
LAST_USED_INTERVAL = timedelta(minutes=5)


def hash_token(raw):
    return hashlib.sha256(raw.encode()).hexdigest()


def create_token(*, user, name, scopes, days=MAX_LIFETIME_DAYS):
    name = name.strip()
    scopes = sorted(set(scopes))
    if not 1 <= len(name) <= 100:
        raise ValueError("Name must be 1 to 100 characters.")
    if not scopes or not set(scopes) <= set(TokenScope.values):
        raise ValueError("Scopes must be read and/or write.")
    if not 1 <= days <= MAX_LIFETIME_DAYS:
        raise ValueError("Lifetime must be 1 to 90 days.")

    raw = TOKEN_MARKER + secrets.token_urlsafe(32)
    token = PersonalAccessToken.objects.create(
        user=user,
        name=name,
        token_prefix=raw[:PREFIX_LENGTH],
        token_hash=hash_token(raw),
        scopes=scopes,
        expires_at=timezone.now() + timedelta(days=days),
    )
    return token, raw  # raw is shown once and never stored


def authenticate_token(raw):
    if not raw.startswith(TOKEN_MARKER):
        return None
    now = timezone.now()
    token = (
        PersonalAccessToken.objects.select_related("user")
        .filter(
            token_hash=hash_token(raw),
            revoked_at__isnull=True,
            expires_at__gt=now,
            user__is_active=True,
        )
        .first()
    )
    if token is None:
        return None
    if token.last_used_at is None or now - token.last_used_at >= LAST_USED_INTERVAL:
        PersonalAccessToken.objects.filter(pk=token.pk).update(last_used_at=now)
        token.last_used_at = now
    return token


def revoke_token(*, user, token_id):
    updated = PersonalAccessToken.objects.filter(
        pk=token_id, user=user, revoked_at__isnull=True
    ).update(revoked_at=timezone.now())
    return updated == 1