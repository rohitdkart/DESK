from enum import StrEnum

from apps.core import errors
from apps.issues.models import IssueStatus


class TransitionKind(StrEnum):
    TRIAGE = "triage"  # accept, decline or cancel: a maintainer's decision
    WORK = "work"  # day-to-day movement by developers
    REOPEN = "reopen"


WORK_STATUSES = {
    IssueStatus.BACKLOG,
    IssueStatus.TODO,
    IssueStatus.IN_PROGRESS,
    IssueStatus.IN_REVIEW,
}
CLOSED_STATUSES = {IssueStatus.DONE, IssueStatus.CANCELLED}


def transition_kind(old, new):
    """Return which kind of change old -> new is, or refuse it."""
    if old != new:
        if old == IssueStatus.TRIAGE and new in {
            IssueStatus.BACKLOG,
            IssueStatus.TODO,
            IssueStatus.CANCELLED,
        }:
            return TransitionKind.TRIAGE
        if old in WORK_STATUSES:
            if new in WORK_STATUSES or new == IssueStatus.DONE:
                return TransitionKind.WORK
            if new == IssueStatus.CANCELLED:
                return TransitionKind.TRIAGE
        if old in CLOSED_STATUSES and new == IssueStatus.TRIAGE:
            return TransitionKind.REOPEN
    raise errors.ValidationFailed(f"Cannot move an issue from {old} to {new}.")
