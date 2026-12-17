from django.db import transaction

from apps.workspace.models import App

from .models import Issue, IssuePriority, IssueType


@transaction.atomic
def create_issue(
    *,
    app,
    reporter,
    title,
    description="",
    issue_type=IssueType.BUG,
    priority=IssuePriority.NONE,
):
    """Create an issue with the next per-App number (CHK-1, CHK-2, ...)."""
    locked_app = App.objects.select_for_update().get(pk=app.pk)  # row lock until commit
    locked_app.issue_counter += 1
    locked_app.save(update_fields=["issue_counter"])
    return Issue.objects.create(
        app=locked_app,
        number=locked_app.issue_counter,
        title=title,
        description=description,
        type=issue_type,
        priority=priority,
        reporter=reporter,
    )