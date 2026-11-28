from django.urls import path
from .views import (
    DayPlanDetailAPIView,
    DayPlanItemCreateAPIView,
    DayPlanItemDetailAPIView,
    DayPlanListCreateAPIView,
)

urlpatterns = [
    path("plans/", DayPlanListCreateAPIView.as_view(), name="plan-list-create"),
    path("plans/<int:pk>/", DayPlanDetailAPIView.as_view(), name="plan-detail"),
    path("plans/<int:plan_pk>/items/", DayPlanItemCreateAPIView.as_view(), name="plan-item-create"),
    path("plans/<int:plan_pk>/items/<int:item_pk>/", DayPlanItemDetailAPIView.as_view(), name="plan-item-detail"),
]
