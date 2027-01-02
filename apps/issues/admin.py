"""Admin is for looking. Workflow changes go through the services."""

from django.contrib import admin

from .models import ActivityLog, Comment, Issue


class ReadOnlyInline(admin.TabularInline):
    extra = 0
    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False


class CommentInline(ReadOnlyInline):
    model = Comment
    fields = ("author", "visibility", "body", "created_at")
    readonly_fields = fields


class ActivityInline(ReadOnlyInline):
    model = ActivityLog
    fields = ("actor", "action", "changes", "visibility", "source", "created_at")
    readonly_fields = fields


@admin.register(Issue)
class IssueAdmin(admin.ModelAdmin):
    list_display = ("key", "title", "status", "priority", "assignee")
    list_filter = ("app", "status", "type")
    search_fields = ("title",)
    readonly_fields = (
        "app", "number", "status", "priority", "assignee", "reporter",
        "resolution", "resolution_note", "resolved_at", "reopen_count", "parent",
    )
    inlines = (CommentInline, ActivityInline)

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
