import pytest
from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.issues.services import create_issue
from apps.knowledge.models import Workbook, WorkbookStatus
from apps.knowledge.services import (
    WorkbookAlreadyPublished, WorkbookIncomplete, publish, save_draft,
)
from apps.workspace.models import App

pytestmark = pytest.mark.django_db


@pytest.fixture
def author():
    return get_user_model().objects.create_user(email="dev@example.com", password="pw12345!")


@pytest.fixture
def issue(author):
    app = App.objects.create(key="CHK", name="Chakra", slug="chakra")
    return create_issue(app=app, reporter=author, title="Login fails")


FULL = dict(title="Login fix", summary="s", root_cause="r", fix="f")


def test_db_allows_only_one_workbook_per_issue(issue, author):
    Workbook.objects.create(issue=issue, author=author, title="a")
    with pytest.raises(IntegrityError), transaction.atomic():
        Workbook.objects.create(issue=issue, author=author, title="b")


def test_save_draft_creates_then_updates_the_same_row(issue, author):
    first = save_draft(issue=issue, author=author, title="v1")
    second = save_draft(issue=issue, author=author, title="v2", summary="more")
    assert first.pk == second.pk and Workbook.objects.count() == 1
    assert second.title == "v2" and second.status == WorkbookStatus.DRAFT
    assert second.published_at is None


def test_array_and_json_fields_round_trip(issue, author):
    wb = save_draft(
        issue=issue, author=author, title="t",
        affected_components=["auth", "db"], links=[{"label": "PR", "url": "https://x.test/1"}],
    )
    wb.refresh_from_db()
    assert wb.affected_components == ["auth", "db"]
    assert wb.links[0]["label"] == "PR"


@pytest.mark.parametrize("missing", ["summary", "root_cause", "fix"])
def test_publish_requires_summary_root_cause_and_fix(issue, author, missing):
    fields = {**FULL, missing: "  "}
    wb = save_draft(issue=issue, author=author, **fields)
    with pytest.raises(WorkbookIncomplete):
        publish(workbook=wb)
    wb.refresh_from_db()
    assert wb.status == WorkbookStatus.DRAFT


def test_publish_sets_status_and_timestamp(issue, author):
    wb = publish(workbook=save_draft(issue=issue, author=author, **FULL))
    assert wb.status == WorkbookStatus.PUBLISHED and wb.published_at is not None


def test_published_workbook_cannot_be_overwritten_as_draft(issue, author):
    publish(workbook=save_draft(issue=issue, author=author, **FULL))
    with pytest.raises(WorkbookAlreadyPublished):
        save_draft(issue=issue, author=author, **{**FULL, "title": "changed"})
    assert Workbook.objects.get(issue=issue).title == "Login fix"


def test_db_rejects_published_without_fix_even_if_service_is_bypassed(issue, author):
    wb = save_draft(issue=issue, author=author, title="t", summary="s", root_cause="r")
    with pytest.raises(IntegrityError), transaction.atomic():
        Workbook.objects.filter(pk=wb.pk).update(
            status=WorkbookStatus.PUBLISHED, published_at=timezone.now()
        )


def test_db_rejects_draft_with_published_timestamp(issue, author):
    wb = save_draft(issue=issue, author=author, title="t")
    with pytest.raises(IntegrityError), transaction.atomic():
        Workbook.objects.filter(pk=wb.pk).update(published_at=timezone.now())