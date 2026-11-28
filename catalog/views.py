from django.db.models import Case, IntegerField, Q, Value, When
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.dateparse import parse_date
from datetime import date
from calendar import monthrange

from rest_framework import generics, status
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import SavedObject
from .serializers import SavedObjectSerializer
from planning.models import DayPlan


class ObjectListCreateAPIView(generics.ListCreateAPIView):
    """Получение списка объектов и создание нового объекта."""

    serializer_class = SavedObjectSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        params = self.request.query_params
        archived = params.get("archived", "false").lower()

        if archived not in ("true", "false"):
            raise ValidationError({
                "archived": "Допустимые значения: true или false."
            })

        queryset = SavedObject.objects.filter(owner=self.request.user)
        queryset = queryset.filter(
            archived_at__isnull=(archived == "false")
        )

        # В активных разделах по умолчанию показываем ожидающие объекты.
        # Для архива по умолчанию показываем все архивные объекты.
        default_status = (
            SavedObject.Status.WANT_TO_VISIT
            if archived == "false"
            else "all"
        )
        object_status = params.get("status", default_status)

        if object_status != "all":
            if object_status not in SavedObject.Status.values:
                raise ValidationError({
                    "status": "Недопустимое значение статуса."
                })
            queryset = queryset.filter(status=object_status)

        object_type = params.get("object_type")
        if object_type:
            if object_type not in SavedObject.ObjectType.values:
                raise ValidationError({
                    "object_type": "Недопустимый тип объекта."
                })
            queryset = queryset.filter(object_type=object_type)

        search = params.get("q")
        if search:
            queryset = queryset.filter(
                Q(title__icontains=search)
                | Q(description__icontains=search)
                | Q(address__icontains=search)
                | Q(cost__icontains=search)
                | Q(comment__icontains=search)
                | Q(object_categories__category__name__icontains=search)
            )

        category_ids = params.getlist("category")
        if category_ids:
            try:
                category_ids = [int(value) for value in category_ids]
            except ValueError as exc:
                raise ValidationError({
                    "category": "ID категорий должны быть числами."
                }) from exc

            queryset = queryset.filter(
                object_categories__category_id__in=category_ids
            )

        date_from = params.get("date_from")
        date_to = params.get("date_to")

        if date_from or date_to:
            queryset = queryset.filter(
                object_type=SavedObject.ObjectType.EVENT
            )

        if date_from:
            date_from = parse_date(date_from)
            if not date_from:
                raise ValidationError({
                    "date_from": "Используйте формат YYYY-MM-DD."
                })

            queryset = queryset.filter(
                Q(end_date__gte=date_from)
                | Q(end_date__isnull=True, start_date__gte=date_from)
            )

        if date_to:
            date_to = parse_date(date_to)
            if not date_to:
                raise ValidationError({
                    "date_to": "Используйте формат YYYY-MM-DD."
                })

            queryset = queryset.filter(
                Q(start_date__lte=date_to)
                | Q(start_date__isnull=True, end_date__lte=date_to)
            )

        ordering_options = {
            "newest": "-created_at",
            "oldest": "created_at",
            "title": "title",
            "-title": "-title",
        }
        ordering = params.get("ordering")

        if ordering:
            if ordering not in ordering_options:
                raise ValidationError({
                    "ordering": "Недопустимый вариант сортировки."
                })
            queryset = queryset.order_by(ordering_options[ordering])
        elif object_type == SavedObject.ObjectType.EVENT:
            today = timezone.localdate()
            queryset = queryset.annotate(
                is_past=Case(
                    When(end_date__lt=today, then=Value(1)),
                    default=Value(0),
                    output_field=IntegerField(),
                )
            ).order_by(
                "is_past", "start_date", "end_date", "-created_at"
            )
        else:
            queryset = queryset.order_by("-created_at")

        return queryset.distinct()

    def perform_create(self, serializer):
        # owner скрыт от клиента, поэтому назначаем его здесь.
        serializer.save(owner=self.request.user)


class ObjectDetailAPIView(generics.RetrieveUpdateDestroyAPIView):
    """Просмотр, редактирование и постоянное удаление объекта."""

    serializer_class = SavedObjectSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return SavedObject.objects.filter(owner=self.request.user)


class ObjectArchiveAPIView(APIView):
    """Перемещение объекта в архив."""

    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        saved_object = get_object_or_404(
            SavedObject,
            pk=pk,
            owner=request.user,
        )

        if saved_object.archived_at is not None:
            return Response({"detail": "Объект уже находится в архиве."})

        if saved_object.status != SavedObject.Status.WANT_TO_VISIT:
            raise ValidationError(
                "В архив можно переместить только сохранённый объект."
            )

        saved_object.archived_at = timezone.now()
        saved_object.save(update_fields=["archived_at", "updated_at"])

        return Response({"detail": "Объект перемещён в архив."})


class ObjectRestoreAPIView(APIView):
    """Восстановление объекта из архива."""

    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        saved_object = get_object_or_404(
            SavedObject,
            pk=pk,
            owner=request.user,
        )

        if saved_object.archived_at is None:
            return Response({"detail": "Объект не находится в архиве."})

        saved_object.archived_at = None
        saved_object.save(update_fields=["archived_at", "updated_at"])

        return Response({"detail": "Объект восстановлен."})


class CalendarAPIView(APIView):
    """События и запланированные посещения на выбранный месяц."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        month_value = request.query_params.get("month")
        if month_value:
            try:
                year, month = [int(part) for part in month_value.split("-")]
                first_day = date(year, month, 1)
            except (ValueError, TypeError):
                raise ValidationError({"month": "Используйте формат YYYY-MM."})
        else:
            today = timezone.localdate()
            first_day = date(today.year, today.month, 1)

        last_day = date(
            first_day.year,
            first_day.month,
            monthrange(first_day.year, first_day.month)[1],
        )
        objects = SavedObject.objects.filter(
            owner=request.user,
            archived_at__isnull=True,
        ).filter(
            Q(
                object_type=SavedObject.ObjectType.EVENT,
                status=SavedObject.Status.WANT_TO_VISIT,
                start_date__lte=last_day,
            ) | Q(
                object_type=SavedObject.ObjectType.EVENT,
                status=SavedObject.Status.WANT_TO_VISIT,
                start_date__isnull=True,
                end_date__gte=first_day,
            ) | Q(
                planned_visit_date__gte=first_day,
                planned_visit_date__lte=last_day,
                status=SavedObject.Status.WANT_TO_VISIT,
            )
        ).prefetch_related("photos", "object_categories__category").distinct()

        items = []
        for item in objects:
            if item.object_type == SavedObject.ObjectType.EVENT and (item.start_date or item.end_date):
                start = item.start_date or item.end_date
                end = item.end_date or item.start_date
                if start and end and start <= last_day and end >= first_day:
                    items.append({
                        "id": item.id,
                        "title": item.title,
                        "object_type": item.object_type,
                        "status": item.status,
                        "start_date": start.isoformat(),
                        "end_date": end.isoformat(),
                        "planned_visit_date": None,
                        "kind": "object",
                    })
            elif item.planned_visit_date:
                items.append({
                    "id": item.id,
                    "title": item.title,
                    "object_type": item.object_type,
                    "status": item.status,
                    "start_date": item.planned_visit_date.isoformat(),
                    "end_date": item.planned_visit_date.isoformat(),
                    "planned_visit_date": item.planned_visit_date.isoformat(),
                    "kind": "object",
                })

        plans = DayPlan.objects.filter(
            owner=request.user,
            plan_date__gte=first_day,
            plan_date__lte=last_day,
        ).only("id", "title", "plan_date")
        for plan in plans:
            items.append({
                "id": plan.id,
                "plan_id": plan.id,
                "title": plan.title,
                "object_type": "plan",
                "status": "planned",
                "start_date": plan.plan_date.isoformat(),
                "end_date": plan.plan_date.isoformat(),
                "planned_visit_date": plan.plan_date.isoformat(),
                "kind": "plan",
            })

        return Response({
            "month": first_day.strftime("%Y-%m"),
            "items": items,
        })
