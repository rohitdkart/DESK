import pytest
from django.db import IntegrityError, transaction

from apps.knowledge.models import Document, DocumentSection, Runbook

pytestmark = pytest.mark.django_db


def assert_rejected(model, **fields):
    with pytest.raises(IntegrityError), transaction.atomic():
        model.objects.create(**fields)


@pytest.fixture
def document(app):
    return Document.objects.create(app=app, origin="native", slug="a", title="A")


def test_one_runbook_per_app(app):
    Runbook.objects.create(app=app)
    assert_rejected(Runbook, app=app)


@pytest.mark.parametrize("origin", ["git", "other"])
def test_document_origin_rules(app, origin):
    assert_rejected(Document, app=app, origin=origin, slug="b", title="B")


def test_section_position_is_unique(document):
    DocumentSection.objects.create(document=document, position=0, level=1)
    assert_rejected(DocumentSection, document=document, position=0, level=1)


def test_section_level_is_limited(document):
    assert_rejected(DocumentSection, document=document, position=0, level=7)