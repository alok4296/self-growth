from django.test import Client, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from .models import DailyLog, Task


@override_settings(ALLOWED_HOSTS=["testserver", "localhost"])
class DashboardTests(TestCase):
    def setUp(self):
        self.client = Client(HTTP_HOST="localhost")

    def test_dashboard_seeds_default_growth_goals(self):
        response = self.client.get(reverse("dashboard"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(Task.objects.count(), 5)
        self.assertContains(response, "Growth Dashboard")
        self.assertContains(response, "DSA practice")

    def test_progress_post_persists_daily_log(self):
        self.client.get(reverse("dashboard"))
        task = Task.objects.get(title="DSA practice")

        response = self.client.post(
            reverse("dashboard"),
            {
                "action": "update_progress",
                "task_id": task.id,
                "date": timezone.localdate().isoformat(),
                "progress": "2",
                "note": "Solved arrays",
            },
        )

        self.assertEqual(response.status_code, 302)
        log = DailyLog.objects.get(task=task, date=timezone.localdate())
        self.assertEqual(log.progress, 2)
        self.assertTrue(log.completed)
        self.assertEqual(log.note, "Solved arrays")
