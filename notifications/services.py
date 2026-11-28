from datetime import datetime, time, timedelta

from django.utils import timezone

from catalog.models import SavedObject
from .models import Notification, NotificationPreference


def _at_local_time(day, hour=9):
    naive = datetime.combine(day, time(hour=hour))
    return timezone.make_aware(naive, timezone.get_current_timezone())


def sync_user_notifications(user):
    """Создаёт напоминания по событиям и запланированным посещениям без дублей."""
    preference, _ = NotificationPreference.objects.get_or_create(user=user)
    today = timezone.localdate()
    now = timezone.now()

    objects = SavedObject.objects.filter(
        owner=user,
        archived_at__isnull=True,
    )

    for saved_object in objects:
        reminders = []

        if saved_object.object_type == SavedObject.ObjectType.EVENT and saved_object.end_date:
            if saved_object.end_date >= today:
                if saved_object.end_date >= today + timedelta(days=7):
                    reminders.append((
                        Notification.NotificationType.EVENT_WEEK,
                        saved_object.end_date - timedelta(days=7),
                        "Событие заканчивается через неделю",
                        f"До окончания события «{saved_object.title}» осталась неделя.",
                    ))
                if saved_object.end_date >= today + timedelta(days=1):
                    reminders.append((
                        Notification.NotificationType.EVENT_DAY,
                        saved_object.end_date - timedelta(days=1),
                        "Событие заканчивается завтра",
                        f"Завтра последний день события «{saved_object.title}».",
                    ))
                reminders.append((
                    Notification.NotificationType.EVENT_END_DAY,
                    saved_object.end_date,
                    "Сегодня последний день события",
                    f"Сегодня заканчивается событие «{saved_object.title}».",
                ))

        if saved_object.planned_visit_date and saved_object.status == SavedObject.Status.WANT_TO_VISIT:
            reminders.append((
                Notification.NotificationType.PLANNED_VISIT,
                saved_object.planned_visit_date,
                "Сегодня запланировано посещение",
                f"Сегодня ты планировала посетить «{saved_object.title}».",
            ))

        saved_date = timezone.localtime(saved_object.created_at).date()
        if (saved_object.status == SavedObject.Status.WANT_TO_VISIT
                and saved_date + timedelta(days=30) <= today):
            reminders.append((
                Notification.NotificationType.OBJECT_30_DAYS,
                saved_date + timedelta(days=30),
                "Идея ждёт своего часа",
                f"«{saved_object.title}» сохранено уже 30 дней. Может, пора запланировать посещение?",
            ))

        for notification_type, day, title, message in reminders:
            scheduled_at = _at_local_time(day)
            notification, created = Notification.objects.get_or_create(
                user=user,
                saved_object=saved_object,
                notification_type=notification_type,
                defaults={
                    "title": title,
                    "message": message,
                    "scheduled_at": scheduled_at,
                },
            )
            if not created and notification.scheduled_at != scheduled_at:
                notification.title = title
                notification.message = message
                notification.scheduled_at = scheduled_at
                notification.in_app_delivered_at = None
                notification.read_at = None
                notification.save(update_fields=[
                    "title", "message", "scheduled_at",
                    "in_app_delivered_at", "read_at",
                ])

    if preference.in_app_enabled:
        Notification.objects.filter(
            user=user,
            scheduled_at__lte=now,
            in_app_delivered_at__isnull=True,
        ).update(in_app_delivered_at=now)


def create_like_notification(owner, saved_object, actor_name):
    """Создаёт одно уведомление о лайке объекта владельцу."""
    preference, _ = NotificationPreference.objects.get_or_create(user=owner)
    if not preference.in_app_enabled:
        return

    now = timezone.now()
    notification, created = Notification.objects.get_or_create(
        user=owner,
        saved_object=saved_object,
        notification_type=Notification.NotificationType.LIKE_RECEIVED,
        defaults={
            "title": "Кто-то поставил лайк",
            "message": f"{actor_name} поставил(а) лайк объекту «{saved_object.title}».",
            "scheduled_at": now,
            "in_app_delivered_at": now,
        },
    )
    if not created:
        notification.title = "Кто-то поставил лайк"
        notification.message = f"{actor_name} поставил(а) лайк объекту «{saved_object.title}»."
        notification.scheduled_at = now
        notification.in_app_delivered_at = now
        notification.read_at = None
        notification.save(update_fields=[
            "title", "message", "scheduled_at", "in_app_delivered_at", "read_at",
        ])
