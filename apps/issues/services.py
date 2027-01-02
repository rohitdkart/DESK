"""Issue rules. REST and MCP must change issues only through these functions."""

from django.db import transaction
from django.utils import timezone

from apps.authorization.policy import can
from apps.authorization.querysets import issues_visible_to
from apps.authorization.roles import Action
from apps.core import errors
from apps.workspace.models import App

from .models import (
    ActivityLog,
    Comment,
    CommentVisibility,
    Issue,
    IssuePriority,
    IssueResolution,
    IssueStatus,
    IssueType,
    Source,
)
from .transitions import TransitionKind, transition_kind

ACTION_FOR_KIND = {
    TransitionKind.TRIAGE: Action.ISSUE_TRIAGE,
    TransitionKind.WORK: Action.ISSUE_UPDATE,
    TransitionKind.REOPEN: Action.ISSUE_REOPEN,
}


@transaction.atomic
def create_issue(
    *,
    app,
    reporter,
    title,
    description="",
    issue_type=IssueType.BUG,
    priority=IssuePriority.NONE,
    source=Source.WEB,
):
    """Create an issue with the next per-App number (CHK-1, CHK-2, ...)."""
    locked_app = App.objects.select_for_update().get(pk=app.pk)  # row lock until commit
    if not can(reporter, Action.ISSUE_CREATE, app=locked_app):
        raise errors.PermissionDenied("You cannot raise issues on this app.")
    if priority != IssuePriority.NONE and not can(
        reporter, Action.ISSUE_UPDATE, app=locked_app
    ):
        raise errors.PermissionDenied("Only the app's developers can set priority.")
    title = title.strip()
    if not 1 <= len(title) <= 200:
        raise errors.ValidationFailed("Title must be 1 to 200 characters.")

    locked_app.issue_counter += 1
    locked_app.save(update_fields=["issue_counter"])
    issue = Issue.objects.create(
        app=locked_app,
        number=locked_app.issue_counter,
        title=title,
        description=description,
        type=issue_type,
        priority=priority,
        reporter=reporter,
    )
    ActivityLog.objects.create(
        issue=issue,
        actor=reporter,
        action="issue.created",
        visibility=CommentVisibility.PUBLIC,
        source=source,
    )
    return issue


@transaction.atomic
def change_status(*, actor, issue, status, note="", source=Source.WEB):
    """Move an issue to a new status: triage, decline, work, close or reopen.

    `note` is shown to the reporter. It is required to cancel or reopen.
    """
    # Lock the row, looking only among issues this user is allowed to see.
    locked = issues_visible_to(actor).select_for_update().filter(pk=issue.pk).first()
    if locked is None:
        raise errors.NotFound("Issue not found.")
    if status not in IssueStatus.values:
        raise errors.ValidationFailed("Unknown status.")

    old = locked.status
    kind = transition_kind(old, status)
    if not can(actor, ACTION_FOR_KIND[kind], issue=locked):
        raise errors.PermissionDenied("You cannot make this status change.")

    note = note.strip()
    needs_note = status == IssueStatus.CANCELLED or kind == TransitionKind.REOPEN
    if needs_note and not note:
        raise errors.ValidationFailed("A reason is required.")

    locked.status = status
    locked.resolution = ""
    locked.resolution_note = ""
    locked.resolved_at = None
    if status == IssueStatus.DONE:
        locked.resolution = IssueResolution.COMPLETED
        locked.resolution_note = note
        locked.resolved_at = timezone.now()
    elif status == IssueStatus.CANCELLED:
        locked.resolution = IssueResolution.DECLINED
        locked.resolution_note = note
    if kind == TransitionKind.REOPEN:
        locked.reopen_count += 1
        Comment.objects.create(
            issue=locked,
            author=actor,
            body=note,
            visibility=CommentVisibility.PUBLIC,
            source=source,
        )
    locked.save()

    # The reporter's timeline shows decisions, not day-to-day movement.
    internal = kind == TransitionKind.WORK and status != IssueStatus.DONE
    ActivityLog.objects.create(
        issue=locked,
        actor=actor,
        action="issue.status_changed",
        changes={"status": [old, str(status)]},
        visibility=CommentVisibility.INTERNAL if internal else CommentVisibility.PUBLIC,
        source=source,
    )
    return locked
