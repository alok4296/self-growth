from datetime import datetime, timedelta

from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .models import Category, DailyLog, Task


DEFAULT_GOALS = [
    {
        "category": "Diet",
        "color": "#16a34a",
        "title": "Balanced diet",
        "target": 3,
        "unit": "meals",
        "description": "Track healthy meals and mindful food choices.",
    },
    {
        "category": "Yoga & Exercise",
        "color": "#ea580c",
        "title": "Yoga / exercise",
        "target": 30,
        "unit": "minutes",
        "description": "Daily movement, yoga, stretching, or workout time.",
    },
    {
        "category": "DSA",
        "color": "#2563eb",
        "title": "DSA practice",
        "target": 2,
        "unit": "problems",
        "description": "Problems solved, revised, or discussed deeply.",
    },
    {
        "category": "Git & Dev",
        "color": "#7c3aed",
        "title": "Git / development",
        "target": 60,
        "unit": "minutes",
        "description": "Coding, commits, debugging, projects, and reviews.",
    },
    {
        "category": "Academic",
        "color": "#db2777",
        "title": "Academic study",
        "target": 2,
        "unit": "hours",
        "description": "Focused college, course, reading, or exam work.",
    },
]


def seed_default_goals():
    if Task.objects.exists():
        return

    for goal in DEFAULT_GOALS:
        category, created = Category.objects.get_or_create(
            name=goal["category"],
            defaults={"color": goal["color"]},
        )
        if not created and category.color != goal["color"]:
            category.color = goal["color"]
            category.save(update_fields=["color"])

        Task.objects.get_or_create(
            title=goal["title"],
            category=category,
            defaults={
                "target": goal["target"],
                "unit": goal["unit"],
                "description": goal["description"],
            },
        )


def clean_int(value, default=0):
    try:
        return max(0, int(value))
    except (TypeError, ValueError):
        return default


def clean_date(value):
    if not value:
        return timezone.localdate()
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError:
        return timezone.localdate()


def period_bounds(period):
    today = timezone.localdate()
    if period == "month":
        return today - timedelta(days=29), today, "Last 30 days"
    return today - timedelta(days=6), today, "Last 7 days"


def build_dashboard_context(period):
    start_date, end_date, period_label = period_bounds(period)
    tasks = list(Task.objects.filter(active=True).select_related("category"))
    today = timezone.localdate()
    today_logs = {
        log.task_id: log
        for log in DailyLog.objects.filter(date=today, task__active=True).select_related("task")
    }

    total_daily_target = sum(task.target for task in tasks) or 1
    today_total = sum(min(today_logs.get(task.id).progress, task.target) for task in tasks if task.id in today_logs)
    today_percent = round((today_total / total_daily_target) * 100)

    goal_cards = []
    category_map = {}
    for task in tasks:
        log = today_logs.get(task.id)
        progress = log.progress if log else 0
        percent = round((min(progress, task.target) / task.target) * 100) if task.target else 0
        goal_cards.append(
            {
                "task": task,
                "log": log,
                "progress": progress,
                "percent": min(percent, 100),
                "remaining": max(task.target - progress, 0),
            }
        )

        key = task.category_id
        category_map.setdefault(
            key,
            {
                "name": task.category.name,
                "color": task.category.color,
                "target": 0,
                "progress": 0,
            },
        )
        category_map[key]["target"] += task.target
        category_map[key]["progress"] += min(progress, task.target)

    category_today = []
    for item in category_map.values():
        percent = round((item["progress"] / item["target"]) * 100) if item["target"] else 0
        item["percent"] = min(percent, 100)
        category_today.append(item)

    logs = list(
        DailyLog.objects.filter(date__range=(start_date, end_date), task__active=True)
        .select_related("task", "task__category")
        .order_by("date")
    )
    dates = [start_date + timedelta(days=offset) for offset in range((end_date - start_date).days + 1)]
    day_totals = {day: 0 for day in dates}
    category_period = {}

    for log in logs:
        capped_progress = min(log.progress, log.task.target)
        day_totals[log.date] += capped_progress

        category = log.task.category
        period_item = category_period.setdefault(
            category.id,
            {
                "name": category.name,
                "color": category.color,
                "progress": 0,
                "target": 0,
            },
        )
        period_item["progress"] += capped_progress

    period_days = len(dates)
    for task in tasks:
        period_item = category_period.setdefault(
            task.category_id,
            {
                "name": task.category.name,
                "color": task.category.color,
                "progress": 0,
                "target": 0,
            },
        )
        period_item["target"] += task.target * period_days

    chart_data = [
        {
            "label": day.strftime("%d %b"),
            "value": round((day_totals[day] / total_daily_target) * 100),
            "raw": day_totals[day],
        }
        for day in dates
    ]
    category_period = sorted(category_period.values(), key=lambda item: item["name"])
    for item in category_period:
        item["percent"] = min(round((item["progress"] / item["target"]) * 100), 100) if item["target"] else 0

    best_day = max(chart_data, key=lambda item: item["value"], default={"label": "Today", "value": 0})
    recent_logs = DailyLog.objects.select_related("task", "task__category").order_by("-date", "-updated_at")[:10]

    return {
        "period": period,
        "period_label": period_label,
        "today": today,
        "goal_cards": goal_cards,
        "category_today": category_today,
        "chart_data": chart_data,
        "category_period": category_period,
        "today_percent": min(today_percent, 100),
        "today_total": today_total,
        "total_daily_target": total_daily_target,
        "best_day": best_day,
        "recent_logs": recent_logs,
    }


def dashboard(request):
    seed_default_goals()

    if request.method == "POST":
        action = request.POST.get("action")

        if action == "update_progress":
            task = get_object_or_404(Task, pk=request.POST.get("task_id"), active=True)
            progress = clean_int(request.POST.get("progress"))
            log_date = clean_date(request.POST.get("date"))
            note = request.POST.get("note", "").strip()

            DailyLog.objects.update_or_create(
                task=task,
                date=log_date,
                defaults={
                    "progress": progress,
                    "completed": progress >= task.target,
                    "note": note,
                },
            )

        if action == "add_goal":
            category_name = request.POST.get("category", "").strip() or "Personal"
            title = request.POST.get("title", "").strip()
            if title:
                category, _ = Category.objects.get_or_create(
                    name=category_name,
                    defaults={"color": request.POST.get("color") or "#2563eb"},
                )
                Task.objects.create(
                    title=title,
                    category=category,
                    target=max(1, clean_int(request.POST.get("target"), 1)),
                    unit=request.POST.get("unit", "").strip() or "units",
                    description=request.POST.get("description", "").strip(),
                )

        return redirect(f"{request.path}?period={request.GET.get('period', 'week')}")

    period = request.GET.get("period", "week")
    if period not in {"week", "month"}:
        period = "week"

    return render(request, "tracker/dashboard.html", build_dashboard_context(period))
