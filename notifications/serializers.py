from rest_framework import serializers
from .models import Notification


class NotificationSerializer(serializers.ModelSerializer):
    object_title = serializers.CharField(source="saved_object.title", read_only=True)
    object_id = serializers.IntegerField(source="saved_object_id", read_only=True)

    class Meta:
        model = Notification
        fields = [
            "id", "notification_type", "title", "message",
            "scheduled_at", "read_at", "created_at", "object_title", "object_id",
        ]
        read_only_fields = fields
