
from rest_framework import serializers

from .models import SavedObject, ObjectPhoto


class ObjectPhotoSerializer(serializers.ModelSerializer):
    class Meta:
        model = ObjectPhoto
        fields = ["id", "image", "position"]
        read_only_fields = ["id"]


class SavedObjectSerializer(serializers.ModelSerializer):
    categories = serializers.SerializerMethodField()

    photos = ObjectPhotoSerializer(
        many=True,
        read_only=True
    )

    images = serializers.ListField(
        child=serializers.ImageField(),
        write_only=True,
        required=False
    )

    class Meta:
        model = SavedObject

        fields = [
            "id",
            "owner",
            "object_type",
            "title",
            "description",
            "source_url",
            "address",
            "cost",
            "duration",
            "start_date",
            "end_date",
            "planned_visit_date",
            "visited_at",
            "personal_rating",
            "comment",
            "status",
            "archived_at",
            "created_at",
            "updated_at",
            "categories",
            "photos",
            "images",
        ]

        read_only_fields = [
            "id",
            "owner",
            "archived_at",
            "created_at",
            "updated_at",
            "categories",
            "photos",
        ]

    def get_categories(self, obj):
        links = obj.object_categories.select_related("category")

        return [
            {
                "id": link.category_id,
                "name": link.category.name
            }
            for link in links
        ]

    def validate(self, attrs):
        start_date = attrs.get(
            "start_date",
            getattr(self.instance, "start_date", None)
        )

        end_date = attrs.get(
            "end_date",
            getattr(self.instance, "end_date", None)
        )

        if start_date and end_date and end_date < start_date:
            raise serializers.ValidationError({
                "end_date": "Дата окончания не может быть раньше даты начала."
            })

        new_status = attrs.get("status", getattr(self.instance, "status", None))
        old_status = getattr(self.instance, "status", None)
        rating = attrs.get("personal_rating", getattr(self.instance, "personal_rating", None))
        entering_visited_status = (
            new_status == SavedObject.Status.VISITED
            and (self.instance is None or old_status != SavedObject.Status.VISITED)
        )
        if entering_visited_status and rating is None:
            raise serializers.ValidationError({
                "personal_rating": "Поставь оценку от 1 до 5 звёзд перед сохранением посещения."
            })

        if rating is not None and not 1 <= rating <= 5:
            raise serializers.ValidationError({
                "personal_rating": "Оценка должна быть от 1 до 5."
            })

        return attrs

    def create(self, validated_data):
        images = validated_data.pop("images", [])

        saved_object = SavedObject.objects.create(**validated_data)

        for position, image in enumerate(images):
            ObjectPhoto.objects.create(
                saved_object=saved_object,
                image=image,
                position=position
            )

        return saved_object

    def update(self, instance, validated_data):
        images = validated_data.pop("images", None)

        for attribute, value in validated_data.items():
            setattr(instance, attribute, value)

        instance.save()

        if images is not None:
            for position, image in enumerate(images):
                ObjectPhoto.objects.create(
                    saved_object=instance,
                    image=image,
                    position=position
                )

        return instance
