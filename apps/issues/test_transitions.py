import pytest

from apps.core import errors
from apps.issues.models import IssueStatus as S
from apps.issues.transitions import TransitionKind as K
from apps.issues.transitions import transition_kind


@pytest.mark.parametrize(
    "old,new,kind",
    [
        (S.TRIAGE, S.TODO, K.TRIAGE),
        (S.TRIAGE, S.CANCELLED, K.TRIAGE),
        (S.TODO, S.IN_PROGRESS, K.WORK),
        (S.IN_REVIEW, S.IN_PROGRESS, K.WORK),
        (S.IN_REVIEW, S.DONE, K.WORK),
        (S.IN_PROGRESS, S.CANCELLED, K.TRIAGE),
        (S.DONE, S.TRIAGE, K.REOPEN),
        (S.CANCELLED, S.TRIAGE, K.REOPEN),
    ],
)
def test_allowed(old, new, kind):
    assert transition_kind(old, new) == kind


@pytest.mark.parametrize(
    "old,new",
    [
        (S.TRIAGE, S.DONE),
        (S.TRIAGE, S.IN_PROGRESS),
        (S.DONE, S.IN_PROGRESS),
        (S.TODO, S.TRIAGE),
        (S.TODO, S.TODO),
    ],
)
def test_refused(old, new):
    with pytest.raises(errors.ValidationFailed):
        transition_kind(old, new)
