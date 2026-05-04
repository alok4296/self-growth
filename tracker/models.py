from django.db import models
from django.utils import timezone

class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)
    color = models.CharField(max_length=7, default="#2563eb")

    def __str__(self):
        return self.name

    class Meta:
        ordering = ["name"]


class Task(models.Model):
    title = models.CharField(max_length=200)
    category = models.ForeignKey(Category, on_delete=models.CASCADE)
    description = models.TextField(blank=True)
    target = models.IntegerField(help_text="Target (e.g. 30 mins, 5 problems)", default=1)
    unit = models.CharField(max_length=40, default="units")
    active = models.BooleanField(default=True)
    created_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return self.title

    class Meta:
        ordering = ["category__name", "title"]


class DailyLog(models.Model):
    task = models.ForeignKey(Task, on_delete=models.CASCADE)
    date = models.DateField(default=timezone.localdate)
    progress = models.IntegerField(default=0)
    completed = models.BooleanField(default=False)
    note = models.TextField(blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.task.title} - {self.date}"

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["task", "date"], name="unique_daily_task_log")
        ]
        ordering = ["-date", "task__title"]
