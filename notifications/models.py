from django.conf import settings
from django.db import models

from catalog.models import SavedObject


class NotificationPreference(models.Model):
    """Настройки уведомлений пользователя."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notification_preferences",
        verbose_name="Пользователь",
    )

    in_app_enabled = models.BooleanField(
        default=True,
        verbose_name="Уведомления внутри приложения",
    )

    email_enabled = models.BooleanField(
        default=True,
        verbose_name="Уведомления по email",
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Дата создания",
    )

    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="Дата изменения",
    )

    class Meta:
        db_table = "notification_preferences"
        verbose_name = "Настройки уведомлений"
        verbose_name_plural = "Настройки уведомлений"

    def __str__(self):
        return f"Настройки уведомлений: {self.user}"

class Notification(models.Model):
    """Уведомление пользователя."""

    class NotificationType(models.TextChoices):
        EVENT_WEEK = "event_week", "Событие заканчивается через неделю"
        EVENT_DAY = "event_day", "Событие заканчивается завтра"
        EVENT_END_DAY = "event_end_day", "Сегодня последний день события"
        OBJECT_30_DAYS = "object_30_days", "Объект давно не посещали"
        PLANNED_VISIT = "planned_visit", "Сегодня запланировано посещение"
        LIKE_RECEIVED = "like_received", "Поставлен лайк вашему объекту"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notifications",
        verbose_name="Получатель",
    )

    saved_object = models.ForeignKey(
        SavedObject,
        on_delete=models.CASCADE,
        related_name="notifications",
        verbose_name="Объект",
    )

    notification_type = models.CharField(
        max_length=30,
        choices=NotificationType.choices,
        verbose_name="Тип уведомления",
    )

    title = models.CharField(
        max_length=200,
        verbose_name="Заголовок",
    )

    message = models.TextField(
        verbose_name="Текст уведомления",
    )

    scheduled_at = models.DateTimeField(
        verbose_name="Время отправки",
    )

    in_app_delivered_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="Время появления в приложении",
    )

    email_sent_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="Время отправки email",
    )

    read_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="Время прочтения",
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Дата создания",
    )

    class Meta:
        db_table = "notifications"
        ordering = ["-scheduled_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "saved_object", "notification_type"],
                name="unique_object_notification_type",
            )
        ]
        verbose_name = "Уведомление"
        verbose_name_plural = "Уведомления"

    def __str__(self):
        return self.title

