from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Notification
from .serializers import NotificationSerializer
from .services import sync_user_notifications


class NotificationListAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        sync_user_notifications(request.user)
        notifications = Notification.objects.filter(
            user=request.user,
            in_app_delivered_at__isnull=False,
        ).select_related("saved_object")
        return Response({
            "unread_count": notifications.filter(read_at__isnull=True).count(),
            "results": NotificationSerializer(notifications[:100], many=True).data,
        })


class NotificationReadAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        notification = get_object_or_404(Notification, pk=pk, user=request.user)
        if notification.read_at is None:
            notification.read_at = timezone.now()
            notification.save(update_fields=["read_at"])
        return Response({"detail": "Уведомление отмечено прочитанным."})


class NotificationReadAllAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        Notification.objects.filter(
            user=request.user,
            in_app_delivered_at__isnull=False,
            read_at__isnull=True,
        ).update(read_at=timezone.now())
        return Response({"detail": "Все уведомления отмечены прочитанными."})
