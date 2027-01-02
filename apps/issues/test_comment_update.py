import pytest

from apps.authorization.querysets import activity_visible_to, comments_visible_to
from apps.core import errors
from apps.issues.models import IssuePriority
from apps.issues.services import add_comment, create_issue, update_issue

pytestmark = pytest.mark.django_db


@pytest.fixture
def developer(app, make_user):
    return make_user("coder", app, "developer")


@pytest.fixture
def issue(app, reporter):
    return create_issue(app=app, reporter=reporter, title="Login fails")


def test_reporter_can_reply_but_not_write_internal_notes(issue, reporter):
    add_comment(actor=reporter, issue=issue, body="More detail")
    with pytest.raises(errors.PermissionDenied):
        add_comment(actor=reporter, issue=issue, body="x", visibility="internal")


def test_internal_note_is_hidden_from_reporter(issue, reporter, developer):
    add_comment(actor=developer, issue=issue, body="secret", visibility="internal")
    assert not comments_visible_to(reporter).exists()
    assert activity_visible_to(reporter).count() == 1  # only "created"
    assert activity_visible_to(developer).count() == 2


def test_empty_comment_and_stranger_are_refused(issue, developer, make_user):
    with pytest.raises(errors.ValidationFailed):
        add_comment(actor=developer, issue=issue, body="  ")
    with pytest.raises(errors.NotFound):
        add_comment(actor=make_user("stranger"), issue=issue, body="hi")


def test_developer_assigns_and_sets_priority(issue, developer):
    updated = update_issue(
        actor=developer, issue=issue, assignee=developer, priority=IssuePriority.HIGH
    )
    assert (updated.assignee, updated.priority) == (developer, IssuePriority.HIGH)
    update_issue(actor=developer, issue=issue, assignee=developer)  # no change
    assert issue.activity.filter(action="issue.updated").count() == 1
    assert update_issue(actor=developer, issue=issue, assignee=None).assignee is None


def test_reporter_cannot_update_or_be_assigned(issue, reporter, developer):
    with pytest.raises(errors.PermissionDenied):
        update_issue(actor=reporter, issue=issue, priority=IssuePriority.URGENT)
    with pytest.raises(errors.ValidationFailed):
        update_issue(actor=developer, issue=issue, assignee=reporter)
