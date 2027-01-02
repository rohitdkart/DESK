"""Demo data, created through the services so that history is real."""

import os

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.issues.models import Issue, IssuePriority, IssueStatus, IssueType
from apps.issues.services import add_comment, change_status, create_issue, update_issue
from apps.knowledge.services import publish, save_draft
from apps.workspace.models import App, AppMembership

PEOPLE = {
    "admin": "Demo Admin",
    "maintainer": "Demo Maintainer",
    "developer": "Demo Developer",
    "viewer": "Demo Viewer",
    "reporter": "Demo Reporter",
}
APPS = [("CHK", "Chakra", "chakra"), ("NTB", "Noticeboard", "noticeboard")]


class Command(BaseCommand):
    help = "Create demo users, apps and issues. Safe to run again."

    @transaction.atomic
    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("Demo data is only for DEBUG=True.")
        password = os.environ.get("SEED_PASSWORD")
        if not password:
            raise CommandError("Set SEED_PASSWORD in .env first.")

        users = {name: self.user(name, password) for name in PEOPLE}
        for key, name, slug in APPS:
            app, _ = App.objects.get_or_create(
                key=key, defaults={"name": name, "slug": slug}
            )
            for role in ("maintainer", "developer", "viewer"):
                AppMembership.objects.get_or_create(
                    user=users[role], app=app, defaults={"role": role}
                )
        self.issues(users)
        self.stdout.write(self.style.SUCCESS("Demo data is ready."))

    def user(self, name, password):
        email = f"{name}@example.com"
        User = get_user_model()
        existing = User.objects.filter(email=email).first()
        if existing:
            return existing
        create = User.objects.create_superuser if name == "admin" else User.objects.create_user
        return create(email=email, password=password, full_name=PEOPLE[name])

    def issues(self, users):
        reporter, lead, dev = users["reporter"], users["maintainer"], users["developer"]
        chk = App.objects.get(key="CHK")
        ntb = App.objects.get(key="NTB")

        def new(app, title, description, issue_type=IssueType.BUG):
            """Return the new issue, or None if it was seeded earlier."""
            if Issue.objects.filter(app=app, title=title).exists():
                return None
            return create_issue(
                app=app,
                reporter=reporter,
                title=title,
                description=description,
                issue_type=issue_type,
            )

        new(chk, "Export button does nothing", "Clicking Export shows no file.")

        issue = new(chk, "Login fails after password reset", "Says invalid credentials.")
        if issue:
            change_status(actor=lead, issue=issue, status=IssueStatus.TODO)
            update_issue(actor=lead, issue=issue, assignee=dev, priority=IssuePriority.HIGH)
            change_status(actor=dev, issue=issue, status=IssueStatus.IN_PROGRESS)
            add_comment(actor=dev, issue=issue, body="We are looking into this.")
            add_comment(
                actor=dev,
                issue=issue,
                body="Suspect the old session is not cleared.",
                visibility="internal",
            )

        issue = new(ntb, "Notices load very slowly", "Takes over 20 seconds.")
        if issue:
            change_status(actor=lead, issue=issue, status=IssueStatus.TODO)
            update_issue(actor=lead, issue=issue, assignee=dev)
            change_status(actor=dev, issue=issue, status=IssueStatus.DONE, note="Fixed.")
            workbook = save_draft(
                issue=issue,
                author=dev,
                title="Slow notice list",
                summary="The notice list was slow to load.",
                symptoms="Page takes over 20 seconds.",
                root_cause="One query per notice to fetch its author.",
                fix="Fetch authors in the same query with select_related.",
            )
            publish(workbook=workbook)

        issue = new(ntb, "Add a dark mode", "Easier at night.", IssueType.FEATURE_REQUEST)
        if issue:
            change_status(
                actor=lead,
                issue=issue,
                status=IssueStatus.CANCELLED,
                note="Not planned this semester.",
            )
