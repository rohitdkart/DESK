from django.contrib import admin

from .models import App, AppMembership


class AppMembershipInline(admin.TabularInline):
    model = AppMembership
    extra = 0
    raw_id_fields = ("user",)


@admin.register(App)
class AppAdmin(admin.ModelAdmin):
    list_display = ("key", "name", "accepts_reports", "archived_at")
    search_fields = ("key", "name")
    prepopulated_fields = {"slug": ("name",)}
    inlines = [AppMembershipInline]