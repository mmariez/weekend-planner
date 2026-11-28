from django.urls import path

from .views import (
    CollectionListCreateAPIView,
    CollectionDetailAPIView,
    CollectionObjectAddAPIView,
    CollectionObjectRemoveAPIView,
    CollectionShareAPIView,
    SharedCollectionAPIView,
    SharedCollectionLikeAPIView,
)


urlpatterns = [
    path(
        "collections/",
        CollectionListCreateAPIView.as_view(),
        name="collection-list-create"
    ),
    path(
        "collections/<int:pk>/",
        CollectionDetailAPIView.as_view(),
        name="collection-detail"
    ),
    path(
        "collections/<int:collection_pk>/objects/",
        CollectionObjectAddAPIView.as_view(),
        name="collection-object-add"
    ),
    path(
        "collections/<int:collection_pk>/objects/<int:object_id>/",
        CollectionObjectRemoveAPIView.as_view(),
        name="collection-object-remove"
    ),
    path(
        "collections/<int:pk>/share/",
        CollectionShareAPIView.as_view(),
        name="collection-share"
    ),
    path(
        "shared/<uuid:token>/",
        SharedCollectionAPIView.as_view(),
        name="shared-collection"
    ),
    path(
    "shared/<uuid:token>/objects/<int:object_id>/like/",
    SharedCollectionLikeAPIView.as_view(),
    name="shared-collection-like"
    ),
]
