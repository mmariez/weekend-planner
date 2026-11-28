from django.conf import settings
from django.db import models

from catalog.models import SavedObject


class DayPlan(models.Model):
    """План одного дня с последовательностью посещений."""

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="day_plans",
        verbose_name="Владелец",
    )
    title = models.CharField(max_length=200, verbose_name="Название плана")
    plan_date = models.DateField(verbose_name="Дата плана")
    description = models.TextField(blank=True, verbose_name="Описание")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "day_plans"
        ordering = ["plan_date", "created_at"]
        verbose_name = "План дня"
        verbose_name_plural = "Планы дней"

    def __str__(self):
        return f"{self.title} — {self.plan_date:%d.%m.%Y}"


class DayPlanItem(models.Model):
    """Одно место или событие в маршруте на день."""

    plan = models.ForeignKey(
        DayPlan,
        on_delete=models.CASCADE,
        related_name="items",
        verbose_name="План",
    )
    saved_object = models.ForeignKey(
        SavedObject,
        on_delete=models.CASCADE,
        related_name="day_plan_items",
        verbose_name="Объект",
    )
    position = models.PositiveIntegerField(default=0, verbose_name="Порядок")
    scheduled_time = models.TimeField(null=True, blank=True, verbose_name="Время")
    note = models.CharField(max_length=500, blank=True, verbose_name="Заметка")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "day_plan_items"
        ordering = ["position", "scheduled_time", "created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["plan", "saved_object"],
                name="unique_saved_object_in_day_plan",
            )
        ]
        verbose_name = "Пункт плана"
        verbose_name_plural = "Пункты плана"

    def __str__(self):
        return f"{self.saved_object.title} — {self.plan.title}"
