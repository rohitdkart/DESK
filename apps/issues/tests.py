from concurrent.futures import ThreadPoolExecutor

import pytest
from django.contrib.auth import get_user_model
from django.db import IntegrityError, connection, transaction

from apps.issues.models import (
    Comment, Issue, IssueResolution, IssueStatus, IssueType,
)
from apps.issues.services import create_issue
from apps.workspace.models import App


@pytest.fixture
def reporter(db):
    return get_user_model().objects.create_user(email="rep@example.com", password="pw12345!")


@pytest.fixture
def chakra(db):
    return App.objects.create(key="CHK", name="Chakra", slug="chakra")


@pytest.mark.django_db
def test_numbers_are_sequential_per_app(chakra, reporter):
    other = App.objects.create(key="OMN", name="Channel i", slug="channel-i")
    a = create_issue(app=chakra, reporter=reporter, title="a")
    b = create_issue(app=chakra, reporter=reporter, title="b")
    c = create_issue(app=other, reporter=reporter, title="c")
    assert (a.key, b.key, c.key) == ("CHK-1", "CHK-2", "OMN-1")


@pytest.mark.django_db
def test_db_rejects_duplicate_number_in_same_app(chakra, reporter):
    create_issue(app=chakra, reporter=reporter, title="a")
    with pytest.raises(IntegrityError), transaction.atomic():
        Issue.objects.create(app=chakra, number=1, title="dup", type=IssueType.BUG, reporter=reporter)


@pytest.mark.django_db
def test_failed_creation_does_not_burn_a_number(chakra, reporter):
    with pytest.raises(IntegrityError), transaction.atomic():
        create_issue(app=chakra, reporter=reporter, title="x", issue_type="not-a-type")
    chakra.refresh_from_db()
    assert chakra.issue_counter == 0


@pytest.mark.django_db
@pytest.mark.parametrize(
    "status, resolution, note, ok",
    [
        (IssueStatus.DONE, IssueResolution.COMPLETED, "", True),
        (IssueStatus.DONE, "", "", False),
        (IssueStatus.CANCELLED, IssueResolution.DECLINED, "Out of scope", True),
        (IssueStatus.CANCELLED, IssueResolution.DUPLICATE, "Same as CHK-1", True),
        (IssueStatus.CANCELLED, IssueResolution.DECLINED, "", False),
        (IssueStatus.CANCELLED, "", "note", False),
        (IssueStatus.TODO, IssueResolution.COMPLETED, "", False),
        (IssueStatus.TODO, "", "", True),
    ],
)
def test_resolution_rules(chakra, reporter, status, resolution, note, ok):
    issue = create_issue(app=chakra, reporter=reporter, title="t")
    issue.status, issue.resolution, issue.resolution_note = status, resolution, note
    if ok:
        issue.save()
    else:
        with pytest.raises(IntegrityError), transaction.atomic():
            issue.save()


@pytest.mark.django_db
def test_comment_visibility_is_constrained(chakra, reporter):
    issue = create_issue(app=chakra, reporter=reporter, title="t")
    Comment.objects.create(issue=issue, author=reporter, body="hi", visibility="internal")
    with pytest.raises(IntegrityError), transaction.atomic():
        Comment.objects.create(issue=issue, author=reporter, body="x", visibility="secret")


@pytest.mark.django_db(transaction=True)
def test_concurrent_creates_get_unique_gapless_numbers(chakra, reporter):
    def make(i):
        try:
            return create_issue(app=chakra, reporter=reporter, title=f"t{i}").number
        finally:
            connection.close()  # each thread owns its DB connection

    with ThreadPoolExecutor(max_workers=8) as pool:
        numbers = list(pool.map(make, range(20)))
    assert sorted(numbers) == list(range(1, 21))