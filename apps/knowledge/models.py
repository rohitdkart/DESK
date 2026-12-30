from django.conf import settings
from django.contrib.postgres.fields import ArrayField
from django.db import models
from django.db.models import Q

from apps.issues.models import Issue
from apps.workspace.models import App

class WorkbookStatus(models.TextChoices):
    DRAFT = "draft", "Draft"
    PUBLISHED = "published", "Published"


class Workbook(models.Model):
    """How an issue was fixed. At most one per issue."""

    issue = models.OneToOneField(Issue, on_delete=models.PROTECT, related_name="workbook")
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="workbooks"
    )
    status = models.CharField(
        max_length=10, choices=WorkbookStatus.choices, default=WorkbookStatus.DRAFT
    )
    title = models.CharField(max_length=200)
    summary = models.TextField(blank=True)
    symptoms = models.TextField(blank=True)
    root_cause = models.TextField(blank=True)
    affected_components = ArrayField(models.CharField(max_length=100), default=list, blank=True)
    steps_taken = models.TextField(blank=True)
    fix = models.TextField(blank=True)
    verification = models.TextField(blank=True)
    prevention = models.TextField(blank=True)
    links = models.JSONField(default=list, blank=True)
    published_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "workbooks"
        constraints = [
            models.CheckConstraint(
                condition=Q(status__in=WorkbookStatus.values), name="workbook_status_valid"
            ),
            models.CheckConstraint(
                condition=(
                    Q(status=WorkbookStatus.DRAFT, published_at__isnull=True)
                    | (
                        Q(status=WorkbookStatus.PUBLISHED, published_at__isnull=False)
                        & ~Q(summary="")
                        & ~Q(root_cause="")
                        & ~Q(fix="")
                    )
                ),
                name="workbook_publish_rules",
            ),
        ]
        indexes = [models.Index(fields=["status"], name="workbook_status_idx")]

    def __str__(self):
        return f"Workbook for {self.issue.key} ({self.status})"
    
class Runbook(models.Model):
    app = models.OneToOneField(App, on_delete=models.CASCADE, related_name="runbook")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "runbooks"


class RunbookSection(models.Model):
    runbook = models.ForeignKey(Runbook, on_delete=models.CASCADE, related_name="sections")
    topic = models.CharField(max_length=100)
    title = models.CharField(max_length=200)
    body = models.TextField()
    position = models.PositiveIntegerField(default=0)
    source_workbook = models.ForeignKey(
        Workbook, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    source_field = models.CharField(max_length=50, blank=True)

    class Meta:
        db_table = "runbook_sections"


class DocOrigin(models.TextChoices):
    GIT = "git", "Git"
    NATIVE = "native", "Native"


class DocSource(models.Model):
    app = models.ForeignKey(App, on_delete=models.CASCADE, related_name="doc_sources")
    repo_url = models.URLField(max_length=500)
    branch = models.CharField(max_length=100, default="main")
    path_patterns = ArrayField(models.CharField(max_length=200), default=list)
    sync_interval_minutes = models.PositiveIntegerField(default=60)
    last_sync_status = models.CharField(max_length=20, blank=True)
    last_sync_sha = models.CharField(max_length=64, blank=True)
    last_synced_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "doc_sources"


class Document(models.Model):
    app = models.ForeignKey(App, on_delete=models.CASCADE, related_name="documents")
    origin = models.CharField(max_length=10, choices=DocOrigin.choices)
    source = models.ForeignKey(
        DocSource, null=True, blank=True,
        on_delete=models.CASCADE, related_name="documents",
    )
    path = models.CharField(max_length=500, blank=True)
    slug = models.SlugField(max_length=200)
    title = models.CharField(max_length=200)
    content = models.TextField(blank=True)
    content_sha = models.CharField(max_length=64, blank=True)

    class Meta:
        db_table = "documents"
        constraints = [
            models.CheckConstraint(
                condition=Q(origin="native", source__isnull=True)
                | Q(origin="git", source__isnull=False),
                name="document_source_matches_origin",
            ),
            models.UniqueConstraint(fields=["app", "slug"], name="uniq_document_app_slug"),
        ]


class DocumentSection(models.Model):
    document = models.ForeignKey(Document, on_delete=models.CASCADE, related_name="sections")
    position = models.PositiveIntegerField()
    level = models.PositiveSmallIntegerField()
    heading = models.CharField(max_length=300, blank=True)
    heading_path = models.TextField(blank=True)
    anchor = models.CharField(max_length=300, blank=True)
    body = models.TextField(blank=True)

    class Meta:
        db_table = "document_sections"
        constraints = [
            models.CheckConstraint(
                condition=Q(level__lte=6), name="document_section_level_valid"
            ),
            models.UniqueConstraint(
                fields=["document", "position"], name="uniq_document_section_position"
            ),
        ]