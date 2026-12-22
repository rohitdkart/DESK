from django.conf import settings
from django.contrib.postgres.fields import ArrayField
from django.db import models
from django.db.models import Q

from apps.issues.models import Issue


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