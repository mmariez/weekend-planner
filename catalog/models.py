from django.conf import settings
from django.db import models
from django.core.validators import MaxValueValidator, MinValueValidator


class SavedObject(models.Model):
    """Объект, сохранённый пользователем в Weekend Planner."""

    class ObjectType(models.TextChoices):
        PLACE = "place", "Место"
        EVENT = "event", "Событие"
        ACTIVITY = "activity", "Активность"

    class Status(models.TextChoices):
        WANT_TO_VISIT = "want_to_visit", "Хочу посетить"
        VISITED = "visited", "Посещено"

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="saved_objects",
        verbose_name="Владелец",
    )

    object_type = models.CharField(
        max_length=20,
        choices=ObjectType.choices,
        verbose_name="Тип объекта",
    )

    title = models.CharField(
        max_length=200,
        verbose_name="Название",
    )

    description = models.TextField(
        blank=True,
        verbose_name="Описание",
    )

    source_url = models.URLField(
        blank=True,
        verbose_name="Источник информации",
    )

    address = models.CharField(
        max_length=500,
        blank=True,
        verbose_name="Адрес",
    )

    cost = models.CharField(
        max_length=255,
        blank=True,
        verbose_name="Стоимость",
    )

    duration = models.CharField(
        max_length=100,
        blank=True,
        verbose_name="Продолжительность",
    )

    start_date = models.DateField(
        null=True,
        blank=True,
        verbose_name="Дата начала",
    )

    end_date = models.DateField(
        null=True,
        blank=True,
        verbose_name="Дата окончания",
    )

    planned_visit_date = models.DateField(
        null=True,
        blank=True,
        verbose_name="Планируемая дата посещения",
    )

    visited_at = models.DateField(
        null=True,
        blank=True,
        verbose_name="Дата посещения",
    )

    personal_rating = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(1), MaxValueValidator(5)],
        verbose_name="Личная оценка",
    )

    comment = models.TextField(
        blank=True,
        verbose_name="Комментарий",
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.WANT_TO_VISIT,
        verbose_name="Статус",
    )

    archived_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="Дата архивирования",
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
        db_table = "objects"
        ordering = ["-created_at"]
        verbose_name = "Объект"
        verbose_name_plural = "Объекты"

    def __str__(self):
        return self.title

class Category(models.Model):
    """Общая или пользовательская тематическая категория."""

    name = models.CharField(
        max_length=100,
        verbose_name="Название",
    )

    is_system = models.BooleanField(
        default=False,
        verbose_name="Системная категория",
    )

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="custom_categories",
        verbose_name="Создатель",
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Дата создания",
    )

    class Meta:
        db_table = "categories"
        verbose_name = "Категория"
        verbose_name_plural = "Категории"

    def __str__(self):
        return self.name


class ObjectCategory(models.Model):
    """Связь объектов с тематическими категориями."""

    saved_object = models.ForeignKey(
        SavedObject,
        on_delete=models.CASCADE,
        related_name="object_categories",
    )

    category = models.ForeignKey(
        Category,
        on_delete=models.CASCADE,
        related_name="object_categories",
    )

    class Meta:
        db_table = "object_categories"
        constraints = [
            models.UniqueConstraint(
                fields=["saved_object", "category"],
                name="unique_object_category",
            )
        ]

class ObjectPhoto(models.Model):
    """Фотография сохранённого объекта."""

    saved_object = models.ForeignKey(
        SavedObject,
        on_delete=models.CASCADE,
        related_name="photos",
    )

    image = models.ImageField(
        upload_to="objects/%Y/%m/",
        verbose_name="Фотография",
    )

    position = models.PositiveIntegerField(
        default=0,
        verbose_name="Порядок отображения",
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Дата добавления",
    )

    class Meta:
        db_table = "object_photos"
        ordering = ["position"]
        verbose_name = "Фотография объекта"
        verbose_name_plural = "Фотографии объектов"
