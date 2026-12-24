from django.conf import settings
from django.db import models
from django.db.models import F, Q
from django.db.models.functions import Lower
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

class Source(models.TextChoices):
    WEB = "web", "Web"
    MCP = "mcp", "MCP"
    EMAIL = "email", "Email"
    SYSTEM = "system", "System"


MAX_ATTACHMENT_BYTES = 10 * 1024 * 1024  # 10 MB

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
    parent = models.ForeignKey(
        "self", null=True, blank=True, on_delete=models.PROTECT, related_name="sub_issues"
    )
    due_date = models.DateField(null=True, blank=True)
    affected_url = models.URLField(max_length=500, blank=True)
    reopen_count = models.PositiveIntegerField(default=0)
    resolved_at = models.DateTimeField(null=True, blank=True)
    labels = models.ManyToManyField(
        "Label", through="IssueLabel", related_name="issues", blank=True
    )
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
            models.CheckConstraint(
                condition=~Q(parent=F("id")), name="issue_not_own_parent"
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
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="comments")
    source = models.CharField(max_length=10, choices=Source.choices, default=Source.WEB)
    edited_at = models.DateTimeField(null=True, blank=True)
    deleted_at = models.DateTimeField(null=True, blank=True)  # soft delete
    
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
            models.CheckConstraint(
                condition=Q(source__in=Source.values), name="comment_source_valid"
            ),
        ]
        indexes = [models.Index(fields=["issue", "created_at"], name="comment_issue_time_idx")]

    def __str__(self):
        return f"{self.visibility} comment on {self.issue.key}"

class Label(models.Model):
    app = models.ForeignKey(App, on_delete=models.CASCADE, related_name="labels")
    name = models.CharField(max_length=50)

    class Meta:
        db_table = "labels"
        constraints = [
            models.UniqueConstraint("app", Lower("name"), name="uniq_label_app_name"),
        ]


class IssueLabel(models.Model):
    issue = models.ForeignKey(Issue, on_delete=models.CASCADE)
    label = models.ForeignKey(Label, on_delete=models.CASCADE)

    class Meta:
        db_table = "issue_labels"
        constraints = [
            models.UniqueConstraint(fields=["issue", "label"], name="uniq_issue_label"),
        ]


class IssueSubscriber(models.Model):
    issue = models.ForeignKey(Issue, on_delete=models.CASCADE, related_name="subscriptions")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="subscriptions",
    )

    class Meta:
        db_table = "issue_subscribers"
        constraints = [
            models.UniqueConstraint(fields=["issue", "user"], name="uniq_issue_subscriber"),
        ]


class RelationType(models.TextChoices):
    DUPLICATE_OF = "duplicate_of", "Duplicate of"
    RELATED = "related", "Related"


class IssueRelation(models.Model):
    from_issue = models.ForeignKey(
        Issue, on_delete=models.CASCADE, related_name="relations_from"
    )
    to_issue = models.ForeignKey(Issue, on_delete=models.CASCADE, related_name="relations_to")
    type = models.CharField(max_length=20, choices=RelationType.choices)

    class Meta:
        db_table = "issue_relations"
        constraints = [
            models.CheckConstraint(
                condition=Q(type__in=RelationType.values), name="relation_type_valid"
            ),
            models.CheckConstraint(
                condition=~Q(from_issue=F("to_issue")), name="relation_not_self"
            ),
            # "related" has no direction, so store each pair once: lower id first
            models.CheckConstraint(
                condition=~Q(type="related") | Q(from_issue__lt=F("to_issue")),
                name="relation_related_ordered",
            ),
            models.UniqueConstraint(
                fields=["from_issue", "to_issue", "type"], name="uniq_relation"
            ),
            models.UniqueConstraint(
                fields=["from_issue"],
                condition=Q(type="duplicate_of"),
                name="uniq_one_duplicate_of",
            ),
        ]

class ActivityLog(models.Model):
    """Append-only history. Services only ever create rows."""

    issue = models.ForeignKey(Issue, on_delete=models.CASCADE, related_name="activity")
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.PROTECT, related_name="+",
    )
    action = models.CharField(max_length=50)
    changes = models.JSONField(default=dict, blank=True)
    visibility = models.CharField(
        max_length=10, choices=CommentVisibility.choices,
        default=CommentVisibility.INTERNAL,
    )
    source = models.CharField(max_length=10, choices=Source.choices, default=Source.WEB)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "activity_logs"
        constraints = [
            models.CheckConstraint(
                condition=Q(visibility__in=CommentVisibility.values),
                name="activity_visibility_valid",
            ),
            models.CheckConstraint(
                condition=Q(source__in=Source.values), name="activity_source_valid"
            ),
        ]
        indexes = [models.Index(fields=["issue", "created_at"], name="activity_issue_time_idx")]


class CommentMention(models.Model):
    comment = models.ForeignKey(Comment, on_delete=models.CASCADE, related_name="mentions")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="mentions"
    )

    class Meta:
        db_table = "comment_mentions"
        constraints = [
            models.UniqueConstraint(fields=["comment", "user"], name="uniq_comment_mention"),
        ]


class Attachment(models.Model):
    issue = models.ForeignKey(Issue, on_delete=models.CASCADE, related_name="attachments")
    comment = models.ForeignKey(
        Comment, null=True, blank=True,
        on_delete=models.CASCADE, related_name="attachments",
    )
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+"
    )
    storage_key = models.CharField(max_length=255, unique=True)
    filename = models.CharField(max_length=255)
    content_type = models.CharField(max_length=100)
    size = models.PositiveIntegerField()
    visibility = models.CharField(
        max_length=10, choices=CommentVisibility.choices,
        default=CommentVisibility.PUBLIC,
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "attachments"
        constraints = [
            models.CheckConstraint(
                condition=Q(size__gt=0, size__lte=MAX_ATTACHMENT_BYTES),
                name="attachment_size_valid",
            ),
            models.CheckConstraint(
                condition=Q(visibility__in=CommentVisibility.values),
                name="attachment_visibility_valid",
            ),
        ]