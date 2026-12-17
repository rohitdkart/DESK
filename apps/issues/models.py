from django.conf import settings
from django.db import models
from django.db.models import Q

from apps.workspace.models import App


class IssueStatus(models.TextChoices):
    TRIAGE = "triage", "Triage"
    BACKLOG = "backlog", "Backlog"
    TODO = "todo", "Todo"
    IN_PROGRESS = "in_progress", "In Progress"
    IN_REVIEW = "in_review", "In Review"
    DONE = "done", "Done"
    CANCELLED = "cancelled", "Cancelled"


class IssueType(models.TextChoices):
    BUG = "bug", "Bug"
    CONTENT_UPDATE = "content_update", "Content Update"
    USER_DATA_CHANGE = "user_data_change", "User Data Change"
    FEATURE_REQUEST = "feature_request", "Feature Request"
    OUTAGE = "outage", "Something is Down"


class IssuePriority(models.IntegerChoices):
    URGENT = 1, "Urgent"
    HIGH = 2, "High"
    MEDIUM = 3, "Medium"
    LOW = 4, "Low"
    NONE = 5, "None"


class IssueResolution(models.TextChoices):
    COMPLETED = "completed", "Completed"
    DECLINED = "declined", "Declined"
    DUPLICATE = "duplicate", "Duplicate"


class CommentVisibility(models.TextChoices):
    PUBLIC = "public", "Public"
    INTERNAL = "internal", "Internal"


class Issue(models.Model):
    app = models.ForeignKey(App, on_delete=models.PROTECT, related_name="issues")
    number = models.PositiveIntegerField()  # per-App sequence: CHK-1, CHK-2, ...
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=IssueStatus.choices, default=IssueStatus.TRIAGE)
    type = models.CharField(max_length=20, choices=IssueType.choices)
    priority = models.SmallIntegerField(choices=IssuePriority.choices, default=IssuePriority.NONE)
    reporter = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="reported_issues"
    )
    assignee = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="assigned_issues",
    )
    resolution = models.CharField(
        max_length=20, choices=IssueResolution.choices, blank=True, default=""
    )
    resolution_note = models.TextField(blank=True)  # public reason shown to the reporter
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "issues"
        constraints = [
            models.UniqueConstraint(fields=["app", "number"], name="uniq_issue_app_number"),
            models.CheckConstraint(
                condition=Q(status__in=IssueStatus.values), name="issue_status_valid"
            ),
            models.CheckConstraint(
                condition=Q(type__in=IssueType.values), name="issue_type_valid"
            ),
            models.CheckConstraint(
                condition=Q(priority__in=IssuePriority.values), name="issue_priority_valid"
            ),
            models.CheckConstraint(
                condition=(
                    Q(status=IssueStatus.DONE, resolution=IssueResolution.COMPLETED)
                    | (
                        Q(
                            status=IssueStatus.CANCELLED,
                            resolution__in=[IssueResolution.DECLINED, IssueResolution.DUPLICATE],
                        )
                        & ~Q(resolution_note="")
                    )
                    | (~Q(status__in=[IssueStatus.DONE, IssueStatus.CANCELLED]) & Q(resolution=""))
                ),
                name="issue_resolution_consistent",
            ),
        ]
        indexes = [
            models.Index(fields=["app", "status"], name="issue_app_status_idx"),
            models.Index(fields=["assignee", "status"], name="issue_assignee_status_idx"),
            models.Index(fields=["reporter"], name="issue_reporter_idx"),
        ]

    @property
    def key(self):
        return f"{self.app.key}-{self.number}"

    def __str__(self):
        return f"{self.key}: {self.title}"


class Comment(models.Model):
    issue = models.ForeignKey(Issue, on_delete=models.CASCADE, related_name="comments")
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="comments"
    )
    body = models.TextField()
    visibility = models.CharField(
        max_length=10, choices=CommentVisibility.choices, default=CommentVisibility.PUBLIC
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "comments"
        constraints = [
            models.CheckConstraint(
                condition=Q(visibility__in=CommentVisibility.values),
                name="comment_visibility_valid",
            ),
        ]
        indexes = [models.Index(fields=["issue", "created_at"], name="comment_issue_time_idx")]

    def __str__(self):
        return f"{self.visibility} comment on {self.issue.key}"