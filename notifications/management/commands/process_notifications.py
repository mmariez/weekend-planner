from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model

from notifications.services import sync_user_notifications


class Command(BaseCommand):
    help = "Создаёт и доставляет in-app напоминания Weekend Planner."

    def handle(self, *args, **options):
        user_model = get_user_model()
        for user in user_model.objects.filter(is_active=True).iterator():
            sync_user_notifications(user)
        self.stdout.write(self.style.SUCCESS("Напоминания обновлены."))
