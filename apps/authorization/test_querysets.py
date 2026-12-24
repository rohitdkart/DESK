import pytest
from django.contrib.auth import get_user_model

from apps.authorization.policy import can
from apps.authorization.querysets import comments_visible_to, issues_visible_to
from apps.authorization.roles import Action
from apps.issues.models import Comment, Issue
from apps.workspace.models import App, AppMembership

pytestmark = pytest.mark.django_db


def make_user(name, **extra):
    return get_user_model().objects.create_user(
        email=f"{name}@example.com", password="test-pass-123", **extra
    )


@pytest.fixture
def world():
    chk = App.objects.create(key="CHK", name="Chakra", slug="chakra")
    abc = App.objects.create(key="ABC", name="Other", slug="other")
    alice, bob, dev = make_user("alice"), make_user("bob"), make_user("dev")
    AppMembership.objects.create(user=dev, app=chk, role="developer")

    def issue(app, number, reporter):
        return Issue.objects.create(
            app=app, number=number, title="x", type="bug", reporter=reporter
        )

    a = issue(chk, 1, alice)
    b = issue(chk, 2, bob)
    c = issue(abc, 1, bob)
    for visibility in ("public", "internal"):
        Comment.objects.create(issue=a, author=dev, body="x", visibility=visibility)
    return {"alice": alice, "bob": bob, "dev": dev, "a": a, "b": b, "c": c}


@pytest.mark.parametrize(
    "who, expected", [("alice", "a"), ("bob", "bc"), ("dev", "ab")]
)
def test_each_user_sees_only_their_issues(world, who, expected):
    assert set(issues_visible_to(world[who])) == {world[k] for k in expected}


def test_list_agrees_with_can(world):
    for who in ("alice", "bob", "dev"):
        visible = set(issues_visible_to(world[who]))
        for key in "abc":
            allowed = can(world[who], Action.ISSUE_VIEW, issue=world[key])
            assert (world[key] in visible) == allowed


def test_reporter_never_sees_internal_comments(world):
    seen = comments_visible_to(world["alice"])
    assert [c.visibility for c in seen] == ["public"]
    assert comments_visible_to(world["dev"]).count() == 2


def test_inactive_and_superuser(world):
    world["alice"].is_active = False
    assert not issues_visible_to(world["alice"]).exists()
    assert not comments_visible_to(world["alice"]).exists()
    assert issues_visible_to(make_user("admin", is_superuser=True)).count() == 3