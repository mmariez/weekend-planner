from django.shortcuts import get_object_or_404
from django.db.models import Max
from rest_framework import generics, status
from rest_framework.exceptions import ValidationError
from rest_framework.fields import TimeField, IntegerField, CharField
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from catalog.models import SavedObject
from .models import DayPlan, DayPlanItem
from .serializers import DayPlanSerializer


class DayPlanListCreateAPIView(generics.ListCreateAPIView):
    serializer_class = DayPlanSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return DayPlan.objects.filter(owner=self.request.user).prefetch_related(
            "items__saved_object__photos",
            "items__saved_object__object_categories__category",
        )

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)


class DayPlanDetailAPIView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = DayPlanSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return DayPlan.objects.filter(owner=self.request.user).prefetch_related(
            "items__saved_object__photos",
            "items__saved_object__object_categories__category",
        )


class DayPlanItemCreateAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, plan_pk):
        plan = get_object_or_404(DayPlan, pk=plan_pk, owner=request.user)
        object_id = request.data.get("saved_object_id")
        if not object_id:
            raise ValidationError({"saved_object_id": "Выберите сохранённый объект."})

        saved_object = get_object_or_404(
            SavedObject,
            pk=object_id,
            owner=request.user,
            archived_at__isnull=True,
            status=SavedObject.Status.WANT_TO_VISIT,
        )
        max_position = plan.items.aggregate(max_position=Max("position"))["max_position"]
        next_position = 0 if max_position is None else max_position + 1
        item, created = DayPlanItem.objects.get_or_create(
            plan=plan,
            saved_object=saved_object,
            defaults={
                "position": next_position,
                "scheduled_time": TimeField(allow_null=True, required=False).run_validation(
                    request.data.get("scheduled_time") or None
                ),
                "note": CharField(max_length=500, allow_blank=True).run_validation(
                    request.data.get("note", "")
                ),
            },
        )
        if not created:
            raise ValidationError({"saved_object_id": "Это место уже добавлено в план."})

        return Response(DayPlanSerializer(plan, context={"request": request}).data,
                        status=status.HTTP_201_CREATED)


class DayPlanItemDetailAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def patch(self, request, plan_pk, item_pk):
        plan = get_object_or_404(DayPlan, pk=plan_pk, owner=request.user)
        item = get_object_or_404(DayPlanItem, pk=item_pk, plan=plan)
        allowed_fields = {"scheduled_time", "note", "position"}
        unknown_fields = set(request.data.keys()) - allowed_fields
        if unknown_fields:
            raise ValidationError({
                field: "Это поле нельзя изменить здесь."
                for field in sorted(unknown_fields)
            })
        changed_fields = []
        if "scheduled_time" in request.data:
            item.scheduled_time = TimeField(allow_null=True, required=False).run_validation(
                request.data.get("scheduled_time") or None
            )
            changed_fields.append("scheduled_time")
        if "note" in request.data:
            item.note = CharField(max_length=500, allow_blank=True).run_validation(request.data["note"])
            changed_fields.append("note")
        if "position" in request.data:
            item.position = IntegerField(min_value=0).run_validation(request.data["position"])
            changed_fields.append("position")
        if changed_fields:
            item.save(update_fields=changed_fields)
        return Response(DayPlanSerializer(plan, context={"request": request}).data)

    def delete(self, request, plan_pk, item_pk):
        plan = get_object_or_404(DayPlan, pk=plan_pk, owner=request.user)
        item = get_object_or_404(DayPlanItem, pk=item_pk, plan=plan)
        item.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
