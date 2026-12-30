from django.conf import settings
from django.db import models
from django.db.models import F, Q
from django.utils import timezone

from apps.issues.models import CommentVisibility, Issue


class Severity(models.IntegerChoices):
    SEV1 = 1, "SEV1"
    SEV2 = 2, "SEV2"
    SEV3 = 3, "SEV3"


class IncidentPhase(models.TextChoices):
    INVESTIGATING = "investigating", "Investigating"
    IDENTIFIED = "identified", "Identified"
    MONITORING = "monitoring", "Monitoring"
    RESOLVED = "resolved", "Resolved"


def not_before_declared(field):
    return Q(**{f"{field}__isnull": True}) | Q(**{f"{field}__gte": F("declared_at")})


class Incident(models.Model):
    issue = models.OneToOneField(Issue, on_delete=models.CASCADE, related_name="incident")
    severity = models.SmallIntegerField(choices=Severity.choices)
    phase = models.CharField(
        max_length=20, choices=IncidentPhase.choices, default=IncidentPhase.INVESTIGATING
    )
    declared_at = models.DateTimeField(default=timezone.now)
    ack_deadline_at = models.DateTimeField()
    acknowledged_at = models.DateTimeField(null=True, blank=True)
    escalated_at = models.DateTimeField(null=True, blank=True)
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "incidents"
        constraints = [
            models.CheckConstraint(
                condition=Q(severity__in=Severity.values), name="incident_severity_valid"
            ),
            models.CheckConstraint(
                condition=Q(phase__in=IncidentPhase.values), name="incident_phase_valid"
            ),
            models.CheckConstraint(
                condition=not_before_declared("acknowledged_at")
                & not_before_declared("escalated_at")
                & not_before_declared("resolved_at"),
                name="incident_times_ordered",
            ),
        ]
        indexes = [
            models.Index(
                fields=["ack_deadline_at"],
                condition=Q(
                    acknowledged_at__isnull=True,
                    escalated_at__isnull=True,
                    resolved_at__isnull=True,
                ),
                name="incident_sweep_idx",
            ),
        ]


class IncidentEvent(models.Model):
    incident = models.ForeignKey(Incident, on_delete=models.CASCADE, related_name="events")
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.PROTECT, related_name="+",
    )
    type = models.CharField(max_length=50)
    message = models.TextField(blank=True)
    visibility = models.CharField(
        max_length=10, choices=CommentVisibility.choices,
        default=CommentVisibility.INTERNAL,
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "incident_events"
        constraints = [
            models.CheckConstraint(
                condition=Q(visibility__in=CommentVisibility.values),
                name="incident_event_visibility_valid",
            ),
        ]