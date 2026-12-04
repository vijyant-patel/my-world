from django.db import models
from django.conf import settings
from .core import TimeStampedModel


class RoadmapTopicProgress(TimeStampedModel):
    class StatusChoices(models.TextChoices):
        NOT_STARTED = "NOT_STARTED", "Not Started"
        REVISE = "REVISE", "Needs Revision"
        MASTERED = "MASTERED", "Mastered"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="roadmap_progress",
    )
    topic_slug = models.CharField(max_length=120)
    status = models.CharField(
        max_length=20,
        choices=StatusChoices.choices,
        default=StatusChoices.NOT_STARTED,
    )
    personal_note = models.TextField(blank=True)

    class Meta:
        unique_together = ("user", "topic_slug")
        ordering = ["topic_slug"]

    def __str__(self):
        return f"{self.user} - {self.topic_slug} ({self.status})"
