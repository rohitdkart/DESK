from enum import StrEnum

from apps.workspace.models import AppRole


class Action(StrEnum):
    APP_MANAGE = "app.manage"
    MEMBERS_MANAGE = "members.manage"
    ISSUE_VIEW = "issue.view"
    ISSUE_CREATE = "issue.create"
    ISSUE_UPDATE = "issue.update"
    ISSUE_TRIAGE = "issue.triage"
    ISSUE_REOPEN = "issue.reopen"
    COMMENT_VIEW_INTERNAL = "comment.view_internal"
    COMMENT_CREATE_PUBLIC = "comment.create_public"
    COMMENT_CREATE_INTERNAL = "comment.create_internal"
    INCIDENT_DECLARE = "incident.declare"
    INCIDENT_ACKNOWLEDGE = "incident.acknowledge"
    INCIDENT_UPDATE = "incident.update"
    WORKBOOK_VIEW = "workbook.view"
    WORKBOOK_WRITE = "workbook.write"
    WORKBOOK_PUBLISH = "workbook.publish"
    RUNBOOK_PROMOTE = "runbook.promote"
    DOCS_VIEW = "docs.view"
    DOCS_MANAGE = "docs.manage"
    KNOWLEDGE_SEARCH = "knowledge.search"
    TOKEN_CREATE = "token.create"


_VIEWER = frozenset({
    Action.ISSUE_VIEW,
    Action.COMMENT_VIEW_INTERNAL,
    Action.WORKBOOK_VIEW,
    Action.DOCS_VIEW,
    Action.KNOWLEDGE_SEARCH,
})

_DEVELOPER = _VIEWER | {
    Action.ISSUE_CREATE,
    Action.ISSUE_UPDATE,
    Action.ISSUE_REOPEN,
    Action.COMMENT_CREATE_PUBLIC,
    Action.COMMENT_CREATE_INTERNAL,
    Action.INCIDENT_DECLARE,
    Action.INCIDENT_ACKNOWLEDGE,
    Action.INCIDENT_UPDATE,
    Action.WORKBOOK_WRITE,
    Action.WORKBOOK_PUBLISH,
    Action.TOKEN_CREATE,
}

ROLE_ACTIONS = {
    AppRole.MAINTAINER: frozenset(Action),  # every action
    AppRole.DEVELOPER: _DEVELOPER,
    AppRole.VIEWER: _VIEWER,
    AppRole.REPORTER: frozenset(),
}


def actions_for(role):
    return ROLE_ACTIONS.get(role, frozenset())  # unknown role: nothing