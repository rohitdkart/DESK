import pytest
from django.contrib.auth import get_user_model

from apps.workspace.models import App, AppMembership


@pytest.fixture
def create_user(db):
    def create(email, password="test-pass-123", **extra):
        return get_user_model().objects.create_user(
            email=email, password=password, **extra
        )

    return create


@pytest.fixture
def make_user(create_user):
    def make(email_or_name, app=None, role=None, **extra):
        email = email_or_name
        if "@" not in email:
            email = f"{email}@example.com"
        user = create_user(email, **extra)
        if role:
            AppMembership.objects.create(user=user, app=app, role=role)
        return user

    return make


@pytest.fixture
def user(create_user):
    return create_user("dev@example.com", "test-pass-123")


@pytest.fixture
def member(create_user):
    return create_user("dev@example.com", "pw12345!")


@pytest.fixture
def author(create_user):
    return create_user("dev@example.com", "pw12345!")


@pytest.fixture
def reporter(create_user):
    return create_user("rep@example.com", "pw12345!")


@pytest.fixture
def chakra(db):
    return App.objects.create(key="CHK", name="Chakra", slug="chakra")


@pytest.fixture
def app(chakra):
    return chakra