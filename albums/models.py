import uuid

from django.conf import settings
from django.db import models

from catalog.models import SavedObject


class Collection(models.Model):
    """Пользовательская коллекция объектов."""

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="collections",
        verbose_name="Владелец",
    )

    title = models.CharField(
        max_length=200,
        verbose_name="Название",
    )

    description = models.TextField(
        blank=True,
        verbose_name="Описание",
    )

    cover_image = models.ImageField(
        upload_to="collections/covers/",
        blank=True,
        null=True,
        verbose_name="Обложка",
    )

    is_shared = models.BooleanField(
        default=False,
        verbose_name="Открыт доступ по ссылке",
    )

    share_token = models.UUIDField(
        default=uuid.uuid4,
        unique=True,
        editable=False,
        verbose_name="Токен ссылки",
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Дата создания",
    )

    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="Дата изменения",
    )

    class Meta:
        db_table = "collections"
        ordering = ["-created_at"]
        verbose_name = "Коллекция"
        verbose_name_plural = "Коллекции"

    def __str__(self):
        return self.title

class CollectionObject(models.Model):
    """Связь сохранённого объекта с коллекцией."""

    collection = models.ForeignKey(
        Collection,
        on_delete=models.CASCADE,
        related_name="collection_objects",
        verbose_name="Коллекция",
    )

    saved_object = models.ForeignKey(
        SavedObject,
        on_delete=models.CASCADE,
        related_name="collection_objects",
        verbose_name="Объект",
    )

    position = models.PositiveIntegerField(
        default=0,
        verbose_name="Порядок отображения",
    )

    added_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Дата добавления",
    )

    class Meta:
        db_table = "collection_objects"
        ordering = ["position", "added_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["collection", "saved_object"],
                name="unique_object_in_collection",
            )
        ]
        verbose_name = "Объект коллекции"
        verbose_name_plural = "Объекты коллекций"

    def __str__(self):
        return f"{self.saved_object} — {self.collection}"

class Like(models.Model):
    """Лайк пользователя на отдельный сохранённый объект."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="likes",
        verbose_name="Пользователь",
    )

    saved_object = models.ForeignKey(
        SavedObject,
        on_delete=models.CASCADE,
        related_name="likes",
        verbose_name="Объект",
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Дата добавления",
    )

    class Meta:
        db_table = "likes"
        constraints = [
            models.UniqueConstraint(
                fields=["user", "saved_object"],
                name="unique_user_like_per_saved_object",
            )
        ]
        verbose_name = "Лайк"
        verbose_name_plural = "Лайки"

    def __str__(self):
        return (
            f"{self.user} — "
            f"{self.saved_object}"
        )
