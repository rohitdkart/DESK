import pytest
from django.core.management import call_command
from django.core.management.base import CommandError
from django.urls import reverse

from apps.issues.models import Comment, Issue

pytestmark = pytest.mark.django_db


@pytest.fixture
def dev_mode(settings, monkeypatch):
    settings.DEBUG = True
    monkeypatch.setenv("SEED_PASSWORD", "only-for-tests-123")


def test_seed_runs_twice_without_duplicates(dev_mode):
    call_command("seed_demo")
    first = (Issue.objects.count(), Comment.objects.count())
    call_command("seed_demo")
    assert first == (4, 2)
    assert (Issue.objects.count(), Comment.objects.count()) == first


def test_seed_refuses_outside_debug(settings):
    settings.DEBUG = False
    with pytest.raises(CommandError):
        call_command("seed_demo")


def test_admin_shows_issue_but_cannot_add_one(dev_mode, admin_client):
    call_command("seed_demo")
    issue = Issue.objects.first()
    assert admin_client.get(reverse("admin:issues_issue_changelist")).status_code == 200
    page = admin_client.get(reverse("admin:issues_issue_change", args=[issue.pk]))
    assert page.status_code == 200
    assert admin_client.get(reverse("admin:issues_issue_add")).status_code == 403
