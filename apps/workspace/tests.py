import pytest
from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction

from apps.workspace.models import App, AppMembership, AppRole

pytestmark = pytest.mark.django_db


@pytest.fixture
def user():
    return get_user_model().objects.create_user(email="dev@example.com", password="pw12345!")


@pytest.fixture
def chakra():
    return App.objects.create(key="CHK", name="Chakra", slug="chakra")


def test_user_cannot_have_two_roles_in_same_app(user, chakra):
    AppMembership.objects.create(user=user, app=chakra, role=AppRole.DEVELOPER)
    with pytest.raises(IntegrityError), transaction.atomic():
        AppMembership.objects.create(user=user, app=chakra, role=AppRole.VIEWER)


def test_user_can_join_different_apps(user, chakra):
    other = App.objects.create(key="OMN", name="Channel i", slug="channel-i")
    AppMembership.objects.create(user=user, app=chakra, role=AppRole.DEVELOPER)
    AppMembership.objects.create(user=user, app=other, role=AppRole.VIEWER)
    assert user.app_memberships.count() == 2


def test_database_rejects_unknown_role(user, chakra):
    with pytest.raises(IntegrityError), transaction.atomic():
        AppMembership.objects.create(user=user, app=chakra, role="superhero")


@pytest.mark.parametrize("bad_key", ["chk", "C", "AB1", "A-B"])
def test_database_rejects_bad_app_key(bad_key):
    with pytest.raises(IntegrityError), transaction.atomic():
        App.objects.create(key=bad_key, name="X", slug=f"x-{bad_key}")