import pytest

from apps.authorization.roles import Action, actions_for

VIEWER = {
    "issue.view", "comment.view_internal", "workbook.view",
    "docs.view", "knowledge.search",
}
DEVELOPER = VIEWER | {
    "issue.create", "issue.update", "issue.reopen",
    "comment.create_public", "comment.create_internal",
    "incident.declare", "incident.acknowledge", "incident.update",
    "workbook.write", "workbook.publish", "token.create",
}
MAINTAINER = DEVELOPER | {
    "app.manage", "members.manage", "issue.triage",
    "runbook.promote", "docs.manage",
}


@pytest.mark.parametrize(
    "role, expected",
    [
        ("maintainer", MAINTAINER),
        ("developer", DEVELOPER),
        ("viewer", VIEWER),
        ("reporter", set()),
        ("stranger", set()),
    ],
)
def test_role_matrix(role, expected):
    assert actions_for(role) == expected


def test_every_action_is_covered_by_the_expected_matrix():
    assert MAINTAINER == set(Action)