from django.urls import path

from .views import (
    ObjectArchiveAPIView,
    ObjectDetailAPIView,
    ObjectListCreateAPIView,
    ObjectRestoreAPIView,
    CalendarAPIView,
)

urlpatterns = [
    path("calendar/", CalendarAPIView.as_view(), name="calendar"),
    path("objects/", ObjectListCreateAPIView.as_view(), name="object-list-create"),
    path("objects/<int:pk>/archive/", ObjectArchiveAPIView.as_view(), name="object-archive"),
    path("objects/<int:pk>/restore/", ObjectRestoreAPIView.as_view(), name="object-restore"),
    path("objects/<int:pk>/", ObjectDetailAPIView.as_view(), name="object-detail"),
]