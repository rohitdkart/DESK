import pytest
from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction

from apps.issues.models import (
    Issue, IssueLabel, IssueRelation, IssueSubscriber, Label,
)
from apps.workspace.models import App

pytestmark = pytest.mark.django_db


@pytest.fixture
def user():
    return get_user_model().objects.create_user(
        email="dev@example.com", password="test-pass-123"
    )


@pytest.fixture
def app():
    return App.objects.create(key="CHK", name="Chakra", slug="chakra")


@pytest.fixture
def pair(app, user):
    return [
        Issue.objects.create(app=app, number=n, title="x", type="bug", reporter=user)
        for n in (1, 2)
    ]


def assert_rejected(action):
    with pytest.raises(IntegrityError), transaction.atomic():
        action()


def test_label_name_is_unique_per_app_ignoring_case(app):
    Label.objects.create(app=app, name="UI")
    assert_rejected(lambda: Label.objects.create(app=app, name="ui"))
    other = App.objects.create(key="ABC", name="Other", slug="other")
    assert Label.objects.create(app=other, name="UI").pk


def test_issue_cannot_be_its_own_parent(pair):
    first = pair[0]
    first.parent = first
    assert_rejected(first.save)


def test_label_is_attached_once(app, pair):
    label = Label.objects.create(app=app, name="UI")
    IssueLabel.objects.create(issue=pair[0], label=label)
    assert_rejected(lambda: IssueLabel.objects.create(issue=pair[0], label=label))


def test_user_subscribes_once(user, pair):
    IssueSubscriber.objects.create(issue=pair[0], user=user)
    assert_rejected(lambda: IssueSubscriber.objects.create(issue=pair[0], user=user))


@pytest.mark.parametrize(
    "start, end, kind",
    [(0, 0, "duplicate_of"), (1, 0, "related"), (0, 1, "blocks")],
)
def test_bad_relations_are_rejected(pair, start, end, kind):
    assert_rejected(
        lambda: IssueRelation.objects.create(
            from_issue=pair[start], to_issue=pair[end], type=kind
        )
    )


def test_issue_is_duplicate_of_only_one(app, user, pair):
    third = Issue.objects.create(app=app, number=3, title="x", type="bug", reporter=user)

    def mark(target):
        IssueRelation.objects.create(
            from_issue=pair[0], to_issue=target, type="duplicate_of"
        )

    mark(pair[1])
    assert_rejected(lambda: mark(third))