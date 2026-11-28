from rest_framework import serializers

from catalog.serializers import SavedObjectSerializer
from .models import DayPlan, DayPlanItem


class DayPlanItemSerializer(serializers.ModelSerializer):
    saved_object = SavedObjectSerializer(read_only=True)

    class Meta:
        model = DayPlanItem
        fields = [
            "id",
            "saved_object",
            "position",
            "scheduled_time",
            "note",
            "created_at",
        ]
        read_only_fields = ["id", "saved_object", "created_at"]


class DayPlanSerializer(serializers.ModelSerializer):
    items = DayPlanItemSerializer(many=True, read_only=True)
    items_count = serializers.IntegerField(source="items.count", read_only=True)

    class Meta:
        model = DayPlan
        fields = [
            "id",
            "title",
            "plan_date",
            "description",
            "items",
            "items_count",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "items", "items_count", "created_at", "updated_at"]
