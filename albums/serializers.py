from rest_framework import serializers

from .models import Collection, CollectionObject, Like
from catalog.models import SavedObject
from catalog.serializers import SavedObjectSerializer, ObjectPhotoSerializer


class LikeSerializer(serializers.ModelSerializer):
    """Информация о пользователе, поставившем лайк."""

    user_name = serializers.CharField(
        source="user.display_name",
        read_only=True
    )

    class Meta:
        model = Like
        fields = [
            "id",
            "user_name",
            "created_at",
        ]


class PublicSavedObjectSerializer(serializers.ModelSerializer):
    """Публичные поля объекта: личные заметки и оценки не раскрываются."""

    categories = serializers.SerializerMethodField()
    photos = ObjectPhotoSerializer(many=True, read_only=True)

    class Meta:
        model = SavedObject
        fields = [
            "id", "object_type", "title", "description", "source_url",
            "address", "cost", "duration", "start_date", "end_date",
            "categories", "photos",
        ]

    def get_categories(self, obj):
        return [
            {"id": link.category_id, "name": link.category.name}
            for link in obj.object_categories.select_related("category")
        ]


class CollectionObjectSerializer(serializers.ModelSerializer):
    """Объект внутри коллекции с учётом прав владельца."""

    saved_object = serializers.SerializerMethodField()
    likes = serializers.SerializerMethodField()
    likes_count = serializers.IntegerField(source="saved_object.likes.count", read_only=True)
    liked_by_me = serializers.SerializerMethodField()

    def get_saved_object(self, obj):
        request = self.context.get("request")
        serializer_class = SavedObjectSerializer
        if not (
            request
            and request.user.is_authenticated
            and request.user.id == obj.saved_object.owner_id
        ):
            serializer_class = PublicSavedObjectSerializer
        return serializer_class(
            obj.saved_object,
            context=self.context,
        ).data

    def get_likes(self, obj):
        request = self.context.get("request")
        is_owner = (
            request
            and request.user.is_authenticated
            and request.user.id == obj.saved_object.owner_id
        )
        if not is_owner:
            return []
        likes = obj.saved_object.likes.select_related("user").all()
        return LikeSerializer(likes, many=True, context=self.context).data

    def get_liked_by_me(self, obj):
        request = self.context.get("request")
        return bool(
            request
            and request.user.is_authenticated
            and obj.saved_object.likes.filter(user=request.user).exists()
        )

    class Meta:
        model = CollectionObject
        fields = [
            "id",
            "saved_object",
            "position",
            "added_at",
            "likes",
            "likes_count",
            "liked_by_me",
        ]


class CollectionSerializer(serializers.ModelSerializer):
    """Сериализатор пользовательской коллекции."""

    objects = serializers.SerializerMethodField()

    owner_name = serializers.CharField(
        source="owner.display_name",
        read_only=True
    )
    owner_id = serializers.IntegerField(read_only=True)

    class Meta:
        model = Collection
        fields = [
            "id",
            "title",
            "description",
            "cover_image",
            "is_shared",
            "share_token",
            "owner_name",
            "owner_id",
            "objects",
            "created_at",
            "updated_at",
        ]

        read_only_fields = [
            "id",
            "is_shared",
            "share_token",
            "owner_name",
            "owner_id",
            "objects",
            "created_at",
            "updated_at",
        ]

    def get_objects(self, obj):
        memberships = obj.collection_objects.filter(
            saved_object__archived_at__isnull=True,
            saved_object__status=SavedObject.Status.WANT_TO_VISIT
        ).select_related("saved_object").prefetch_related("saved_object__likes__user")

        return CollectionObjectSerializer(
            memberships,
            many=True,
            context=self.context
        ).data