from django.contrib import admin
from .models import Collection, CollectionObject, Like


class CollectionObjectInline(admin.TabularInline):
    model = CollectionObject
    extra = 0


@admin.register(Collection)
class CollectionAdmin(admin.ModelAdmin):
    list_display = ("title", "owner", "is_shared", "created_at")
    list_filter = ("is_shared",)
    search_fields = ("title", "owner__email")
    inlines = [CollectionObjectInline]


@admin.register(Like)
class LikeAdmin(admin.ModelAdmin):
    list_display = ("user", "saved_object", "created_at")
    search_fields = ("user__email", "saved_object__title")
