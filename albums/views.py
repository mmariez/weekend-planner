from django.shortcuts import get_object_or_404
from django.urls import reverse

from rest_framework import generics, status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.exceptions import ValidationError, PermissionDenied

from catalog.models import SavedObject
from .models import Collection, CollectionObject, Like
from notifications.services import create_like_notification
from .serializers import CollectionSerializer


class CollectionListCreateAPIView(generics.ListCreateAPIView):
    """Получение своих коллекций и создание новых."""

    serializer_class = CollectionSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Collection.objects.filter(
            owner=self.request.user
        ).prefetch_related(
            "collection_objects__saved_object"
        )

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)


class CollectionDetailAPIView(generics.RetrieveUpdateDestroyAPIView):
    """Просмотр, редактирование и удаление коллекции."""

    serializer_class = CollectionSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Collection.objects.filter(
            owner=self.request.user
        )


class CollectionObjectAddAPIView(APIView):
    """Добавление существующего объекта в коллекцию."""

    permission_classes = [IsAuthenticated]

    def post(self, request, collection_pk):
        collection = get_object_or_404(
            Collection,
            pk=collection_pk,
            owner=request.user
        )

        object_id = request.data.get("saved_object_id")

        if not object_id:
            raise ValidationError({
                "saved_object_id": "Укажите ID объекта."
            })

        saved_object = get_object_or_404(
            SavedObject,
            pk=object_id,
            owner=request.user,
            status=SavedObject.Status.WANT_TO_VISIT,
            archived_at__isnull=True
        )

        membership, created = CollectionObject.objects.get_or_create(
            collection=collection,
            saved_object=saved_object
        )

        if not created:
            return Response(
                {"detail": "Объект уже находится в этой коллекции."},
                status=status.HTTP_200_OK
            )

        return Response(
            {
                "detail": "Объект успешно добавлен.",
                "collection_object_id": membership.id
            },
            status=status.HTTP_201_CREATED
        )


class CollectionObjectRemoveAPIView(APIView):
    """Удаление объекта только из конкретной коллекции."""

    permission_classes = [IsAuthenticated]

    def delete(self, request, collection_pk, object_id):
        collection = get_object_or_404(
            Collection,
            pk=collection_pk,
            owner=request.user
        )

        membership = get_object_or_404(
            CollectionObject,
            collection=collection,
            saved_object_id=object_id
        )

        # Удаляем объект только из этой коллекции. Сам объект и его лайки
        # остаются в личной базе и в других коллекциях.
        membership.delete()

        return Response(status=status.HTTP_204_NO_CONTENT)


class CollectionShareAPIView(APIView):
    """Включение и отключение доступа по ссылке."""

    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        collection = get_object_or_404(
            Collection,
            pk=pk,
            owner=request.user
        )

        collection.is_shared = True
        collection.save(update_fields=["is_shared", "updated_at"])

        share_path = reverse(
            "shared-collection-page",
            kwargs={"token": collection.share_token}
        )

        share_url = request.build_absolute_uri(share_path)

        return Response({
            "detail": "Доступ к коллекции открыт.",
            "share_url": share_url
        })

    def delete(self, request, pk):
        collection = get_object_or_404(
            Collection,
            pk=pk,
            owner=request.user
        )

        collection.is_shared = False
        collection.save(update_fields=["is_shared", "updated_at"])

        return Response({
            "detail": "Доступ к коллекции закрыт."
        })


class SharedCollectionAPIView(APIView):
    """Просмотр коллекции по публичной ссылке."""

    permission_classes = [AllowAny]

    def get(self, request, token):
        collection = get_object_or_404(
            Collection,
            share_token=token,
            is_shared=True
        )

        serializer = CollectionSerializer(
            collection,
            context={"request": request}
        )

        return Response(serializer.data)

class SharedCollectionLikeAPIView(APIView):
    """Постановка и снятие лайка в расшаренной коллекции."""

    permission_classes = [IsAuthenticated]

    def get_membership(self, request, token, object_id):
        collection = get_object_or_404(
            Collection,
            share_token=token,
            is_shared=True
        )

        membership = get_object_or_404(
            CollectionObject.objects.select_related(
                "saved_object"
            ),
            collection=collection,
            saved_object_id=object_id,
            saved_object__archived_at__isnull=True,
            saved_object__status=SavedObject.Status.WANT_TO_VISIT
        )

        if membership.saved_object.owner_id == request.user.id:
            raise PermissionDenied(
                "Нельзя ставить лайки собственным объектам."
            )

        return membership

    def post(self, request, token, object_id):
        membership = self.get_membership(
            request, token, object_id
        )

        like, created = Like.objects.get_or_create(
            user=request.user,
            saved_object=membership.saved_object,
        )

        if not created:
            return Response({
                "detail": "Вы уже поставили лайк."
            }, status=status.HTTP_200_OK)

        create_like_notification(
            owner=membership.saved_object.owner,
            saved_object=membership.saved_object,
            actor_name=request.user.display_name,
        )

        return Response({
            "detail": "Лайк успешно поставлен."
        }, status=status.HTTP_201_CREATED)

    def delete(self, request, token, object_id):
        membership = self.get_membership(
            request, token, object_id
        )

        Like.objects.filter(
            user=request.user,
            saved_object=membership.saved_object,
        ).delete()

        return Response(status=status.HTTP_204_NO_CONTENT)
