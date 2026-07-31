from django.contrib import admin

from .models import TimeEntry


@admin.register(TimeEntry)
class TimeEntryAdmin(admin.ModelAdmin):
    list_display = ["project", "user", "date", "hours", "description"]
    list_filter = ["date"]
    search_fields = ["description"]
