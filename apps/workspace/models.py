from django.conf import settings
from django.core.validators import RegexValidator
from django.db import models
from django.db.models import Q

APP_KEY_PATTERN = r"^[A-Z]{2,5}$"


class AppRole(models.TextChoices):
    MAINTAINER = "maintainer", "Maintainer"
    DEVELOPER = "developer", "Developer"
    VIEWER = "viewer", "Viewer"
    REPORTER = "reporter", "Reporter"


class App(models.Model):
    

    key = models.CharField(
        max_length=5,
        unique=True,
        validators=[RegexValidator(APP_KEY_PATTERN, "2-5 uppercase letters, e.g. CHK")],
    )
    name = models.CharField(max_length=100)
    slug = models.SlugField(unique=True)
    accepts_reports = models.BooleanField(default=True)
    issue_counter = models.PositiveIntegerField(default=0)
    archived_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    ack_timeout_sev1_min = models.PositiveIntegerField(default=15)
    ack_timeout_sev2_min = models.PositiveIntegerField(default=60)
    ack_timeout_sev3_min = models.PositiveIntegerField(default=240)

    class Meta:
        db_table = "apps"
        constraints = [

                        models.CheckConstraint(
                condition=Q(key__regex=APP_KEY_PATTERN),
                name="apps_key_format",
            ),

                        models.CheckConstraint(
                condition=Q(
                    ack_timeout_sev1_min__gt=0,
                    ack_timeout_sev2_min__gt=0,
                    ack_timeout_sev3_min__gt=0,
                ),
                name="apps_ack_timeouts_positive",
            ),
        ]

    def __str__(self):
        return f"{self.key} ({self.name})"


class AppMembership(models.Model):
    

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="app_memberships",
    )
    app = models.ForeignKey(App, on_delete=models.CASCADE, related_name="memberships")
    role = models.CharField(max_length=20, choices=AppRole.choices)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "app_memberships"
        constraints = [
            models.UniqueConstraint(fields=["user", "app"], name="uniq_membership_user_app"),
            models.CheckConstraint(
                condition=Q(role__in=AppRole.values),
                name="membership_role_valid",
            ),
        ]
        indexes = [models.Index(fields=["app", "role"], name="membership_app_role_idx")]

    def __str__(self):
        return f"{self.user} is {self.role} on {self.app.key}"