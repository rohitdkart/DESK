from django.contrib import admin

from .models import Workbook


@admin.register(Workbook)
class WorkbookAdmin(admin.ModelAdmin):
    list_display = ("issue", "title", "status", "author", "published_at")
    list_filter = ("status",)
    raw_id_fields = ("issue", "author")