from django.contrib import admin
from .models import SavedObject, Category, ObjectPhoto, ObjectCategory


@admin.register(SavedObject)
class SavedObjectAdmin(admin.ModelAdmin):
    list_display = (
        "id", "title", "object_type", "owner",
        "status", "archived_at", "created_at"
    )
    list_filter = ("object_type", "status")
    search_fields = ("title", "description", "owner__email")


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "is_system", "owner")
    list_filter = ("is_system",)
    search_fields = ("name",)


admin.site.register(ObjectPhoto)
admin.site.register(ObjectCategory)
