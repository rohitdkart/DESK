from django.db import transaction
from django.utils import timezone

from .models import Workbook, WorkbookStatus


class WorkbookError(Exception):
    pass


class WorkbookAlreadyPublished(WorkbookError):
    pass


class WorkbookIncomplete(WorkbookError):
    def __init__(self, missing):
        self.missing = missing
        super().__init__(f"Missing required sections: {', '.join(missing)}")


REQUIRED_TO_PUBLISH = ("summary", "root_cause", "fix")


@transaction.atomic
def save_draft(
    *,
    issue,
    author,
    title,
    summary="",
    symptoms="",
    root_cause="",
    affected_components=None,
    steps_taken="",
    fix="",
    verification="",
    prevention="",
    links=None,
):
    """Create or update the draft workbook of an issue. Never edits a published one."""
    fields = dict(
        title=title,
        summary=summary,
        symptoms=symptoms,
        root_cause=root_cause,
        affected_components=affected_components or [],
        steps_taken=steps_taken,
        fix=fix,
        verification=verification,
        prevention=prevention,
        links=links or [],
    )
    existing = Workbook.objects.select_for_update().filter(issue=issue).first()
    if existing is None:
        return Workbook.objects.create(issue=issue, author=author, **fields)
    if existing.status == WorkbookStatus.PUBLISHED:
        raise WorkbookAlreadyPublished("A published workbook cannot be edited as a draft.")
    for name, value in fields.items():
        setattr(existing, name, value)
    existing.save()
    return existing


@transaction.atomic
def publish(*, workbook):
    """Publish a draft after checking the required sections."""
    locked = Workbook.objects.select_for_update().get(pk=workbook.pk)
    if locked.status == WorkbookStatus.PUBLISHED:
        raise WorkbookAlreadyPublished("Already published.")
    missing = [name for name in REQUIRED_TO_PUBLISH if not getattr(locked, name).strip()]
    if missing:
        raise WorkbookIncomplete(missing)
    locked.status = WorkbookStatus.PUBLISHED
    locked.published_at = timezone.now()
    locked.save()
    return locked