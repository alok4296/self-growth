from django.contrib import admin
from .models import Category, Task, DailyLog

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "color")
    search_fields = ("name",)


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    list_display = ("title", "category", "target", "unit", "active")
    list_filter = ("active", "category")
    search_fields = ("title", "description")


@admin.register(DailyLog)
class DailyLogAdmin(admin.ModelAdmin):
    list_display = ("date", "task", "progress", "completed", "updated_at")
    list_filter = ("completed", "date", "task__category")
    search_fields = ("task__title", "note")
