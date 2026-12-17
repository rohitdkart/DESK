from django.contrib import admin

from .models import Comment, Issue


class CommentInline(admin.TabularInline):
    model = Comment
    extra = 0
    raw_id_fields = ("author",)


@admin.register(Issue)
class IssueAdmin(admin.ModelAdmin):
    list_display = ("key", "title", "status", "priority", "assignee")
    list_filter = ("app", "status", "type")
    search_fields = ("title",)
    raw_id_fields = ("reporter", "assignee")
    inlines = [CommentInline]