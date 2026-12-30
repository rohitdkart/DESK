import pytest
from django.contrib.auth import get_user_model

from apps.workspace.models import App, AppMembership


@pytest.fixture
def make_user(db):
    def make(name, app=None, role=None, **extra):
        user = get_user_model().objects.create_user(
            email=f"{name}@example.com", password="test-pass-123", **extra
        )
        if role:
            AppMembership.objects.create(user=user, app=app, role=role)
        return user

    return make


@pytest.fixture
def user(make_user):
    return make_user("dev")


@pytest.fixture
def reporter(make_user):
    return make_user("reporter")


@pytest.fixture
def app(db):
    return App.objects.create(key="CHK", name="Chakra", slug="chakra")