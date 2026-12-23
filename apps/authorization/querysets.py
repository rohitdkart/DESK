from django.db.models import Q

from apps.authorization.roles import ROLE_ACTIONS, Action
from apps.issues.models import Comment, CommentVisibility, Issue
from apps.workspace.models import AppMembership


def _app_ids(user, action):
    roles = [role for role, actions in ROLE_ACTIONS.items() if action in actions]
    return AppMembership.objects.filter(user=user, role__in=roles).values("app_id")


def issues_visible_to(user):
    if not user.is_active:
        return Issue.objects.none()
    if user.is_superuser:
        return Issue.objects.all()
    return Issue.objects.filter(
        Q(reporter=user) | Q(app_id__in=_app_ids(user, Action.ISSUE_VIEW))
    )


def comments_visible_to(user):
    if not user.is_active:
        return Comment.objects.none()
    comments = Comment.objects.filter(issue__in=issues_visible_to(user))
    if user.is_superuser:
        return comments
    return comments.filter(
        Q(visibility=CommentVisibility.PUBLIC)
        | Q(issue__app_id__in=_app_ids(user, Action.COMMENT_VIEW_INTERNAL))
    )