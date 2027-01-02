import pytest

from apps.authorization.querysets import activity_visible_to
from apps.core import errors
from apps.issues.models import IssuePriority, IssueStatus
from apps.issues.services import change_status, create_issue

pytestmark = pytest.mark.django_db


@pytest.fixture
def lead(app, make_user):
    return make_user("lead", app, "maintainer")


@pytest.fixture
def developer(app, make_user):
    return make_user("coder", app, "developer")


@pytest.fixture
def issue(app, reporter):
    return create_issue(app=app, reporter=reporter, title="Login fails")


def move(actor, issue, status, note=""):
    return change_status(actor=actor, issue=issue, status=status, note=note)


def test_reporter_cannot_set_priority(app, reporter):
    with pytest.raises(errors.PermissionDenied):
        create_issue(app=app, reporter=reporter, title="t", priority=IssuePriority.URGENT)


def test_closed_app_refuses_outsiders_and_keeps_numbering(app, reporter):
    app.accepts_reports = False
    app.save()
    with pytest.raises(errors.PermissionDenied):
        create_issue(app=app, reporter=reporter, title="t")
    app.refresh_from_db()
    assert app.issue_counter == 0


def test_only_maintainer_triages(issue, developer, lead):
    with pytest.raises(errors.PermissionDenied):
        move(developer, issue, IssueStatus.TODO)
    assert move(lead, issue, IssueStatus.TODO).status == IssueStatus.TODO


def test_outsider_gets_not_found(issue, make_user):
    with pytest.raises(errors.NotFound):
        move(make_user("stranger"), issue, IssueStatus.TODO)


def test_decline_needs_a_reason(issue, lead):
    with pytest.raises(errors.ValidationFailed):
        move(lead, issue, IssueStatus.CANCELLED, "   ")
    declined = move(lead, issue, IssueStatus.CANCELLED, "Works as intended")
    assert declined.resolution == "declined"


def test_done_then_reporter_reopens(issue, lead, developer, reporter):
    move(lead, issue, IssueStatus.TODO)
    done = move(developer, issue, IssueStatus.DONE)
    assert done.resolved_at is not None
    again = move(reporter, issue, IssueStatus.TRIAGE, "Still broken")
    assert (again.resolved_at, again.resolution, again.reopen_count) == (None, "", 1)
    assert again.comments.get().body == "Still broken"


def test_reporter_does_not_see_internal_activity(issue, lead, developer, reporter):
    move(lead, issue, IssueStatus.TODO)
    move(developer, issue, IssueStatus.IN_PROGRESS)
    assert activity_visible_to(developer).count() == 3
    assert activity_visible_to(reporter).count() == 2
