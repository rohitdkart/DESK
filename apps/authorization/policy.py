from apps.authorization.roles import Action, actions_for
from apps.workspace.models import AppMembership

OWN_ISSUE_ACTIONS = frozenset(
    {Action.ISSUE_VIEW, Action.COMMENT_CREATE_PUBLIC, Action.ISSUE_REOPEN}
)


def role_in(user, app):
    return (
        AppMembership.objects.filter(user=user, app=app)
        .values_list("role", flat=True)
        .first()
    )


def can(user, action, *, app=None, issue=None):
    if not user.is_active:
        return False
    if user.is_superuser:
        return True
    if issue is not None:
        app = issue.app
        if issue.reporter_id == user.pk and action in OWN_ISSUE_ACTIONS:
            return True
    if app is None:
        return False
    if action == Action.ISSUE_CREATE and app.accepts_reports and not app.archived_at:
        return True
    return action in actions_for(role_in(user, app))