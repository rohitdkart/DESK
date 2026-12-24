import pytest
from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction

from apps.issues.models import (
    MAX_ATTACHMENT_BYTES, ActivityLog, Attachment, Comment, CommentMention, Issue,
)
from apps.workspace.models import App

pytestmark = pytest.mark.django_db


@pytest.fixture
def user():
    return get_user_model().objects.create_user(
        email="dev@example.com", password="test-pass-123"
    )


@pytest.fixture
def issue(user):
    app = App.objects.create(key="CHK", name="Chakra", slug="chakra")
    return Issue.objects.create(app=app, number=1, title="x", type="bug", reporter=user)


def assert_rejected(model, **fields):
    with pytest.raises(IntegrityError), transaction.atomic():
        model.objects.create(**fields)


def test_activity_is_internal_by_default(issue):
    log = ActivityLog.objects.create(issue=issue, action="created")
    assert (log.visibility, log.source) == ("internal", "web")


@pytest.mark.parametrize("bad", [{"visibility": "secret"}, {"source": "fax"}])
def test_bad_activity_is_rejected(issue, bad):
    assert_rejected(ActivityLog, issue=issue, action="created", **bad)


def test_bad_comment_source_is_rejected(issue, user):
    assert_rejected(Comment, issue=issue, author=user, body="x", source="fax")


def test_user_is_mentioned_once(issue, user):
    comment = Comment.objects.create(issue=issue, author=user, body="x")
    CommentMention.objects.create(comment=comment, user=user)
    assert_rejected(CommentMention, comment=comment, user=user)


def attachment(issue, user, **overrides):
    return {
        "issue": issue, "uploaded_by": user, "storage_key": "k1",
        "filename": "a.png", "content_type": "image/png", "size": 100, **overrides,
    }


@pytest.mark.parametrize("size", [0, MAX_ATTACHMENT_BYTES + 1])
def test_bad_attachment_size_is_rejected(issue, user, size):
    assert_rejected(Attachment, **attachment(issue, user, size=size))


def test_storage_key_is_unique(issue, user):
    Attachment.objects.create(**attachment(issue, user))
    assert_rejected(Attachment, **attachment(issue, user))