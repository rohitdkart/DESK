import pytest
from django.contrib.auth import get_user_model
from django.utils import timezone

from apps.authorization.policy import can
from apps.authorization.roles import Action
from apps.issues.models import Issue
from apps.workspace.models import App, AppMembership

pytestmark = pytest.mark.django_db


def make_user(email, app=None, role=None, **extra):
    user = get_user_model().objects.create_user(
        email=email, password="test-pass-123", **extra
    )
    if role:
        AppMembership.objects.create(user=user, app=app, role=role)
    return user


@pytest.fixture
def app():
    return App.objects.create(key="CHK", name="Chakra", slug="chakra")


@pytest.fixture
def reporter():
    return make_user("reporter@example.com")


@pytest.fixture
def issue(app, reporter):
    return Issue.objects.create(
        app=app, number=1, title="Broken", type="bug", reporter=reporter
    )


def test_reporter_has_limited_rights_on_own_issue(reporter, issue):
    for action in (Action.ISSUE_VIEW, Action.COMMENT_CREATE_PUBLIC, Action.ISSUE_REOPEN):
        assert can(reporter, action, issue=issue)
    for action in (Action.COMMENT_VIEW_INTERNAL, Action.ISSUE_UPDATE, Action.ISSUE_TRIAGE):
        assert not can(reporter, action, issue=issue)


def test_stranger_cannot_view_the_issue(issue):
    assert not can(make_user("x@example.com"), Action.ISSUE_VIEW, issue=issue)


def test_only_maintainer_can_triage(app, issue):
    dev = make_user("dev@example.com", app, "developer")
    lead = make_user("lead@example.com", app, "maintainer")
    assert can(dev, Action.ISSUE_UPDATE, issue=issue)
    assert not can(dev, Action.ISSUE_TRIAGE, issue=issue)
    assert can(lead, Action.ISSUE_TRIAGE, issue=issue)


def test_role_does_not_carry_to_another_app(issue):
    other = App.objects.create(key="ABC", name="Other", slug="other")
    dev = make_user("dev@example.com", other, "developer")
    assert not can(dev, Action.ISSUE_VIEW, issue=issue)


def test_inactive_user_is_refused(reporter, issue):
    reporter.is_active = False
    assert not can(reporter, Action.ISSUE_VIEW, issue=issue)


def test_anyone_can_report_only_on_an_open_app(app, reporter):
    assert can(reporter, Action.ISSUE_CREATE, app=app)
    app.accepts_reports = False
    assert not can(reporter, Action.ISSUE_CREATE, app=app)
    app.accepts_reports, app.archived_at = True, timezone.now()
    assert not can(reporter, Action.ISSUE_CREATE, app=app)


def test_superuser_can_do_anything(issue):
    admin = make_user("admin@example.com", is_superuser=True)
    assert can(admin, Action.ISSUE_TRIAGE, issue=issue)