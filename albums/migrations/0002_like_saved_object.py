from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


def copy_likes_to_saved_objects(apps, schema_editor):
    Like = apps.get_model("albums", "Like")
    seen = set()
    duplicate_ids = []
    likes = Like.objects.select_related("collection_object").order_by("id")
    for like in likes.iterator():
        saved_object_id = like.collection_object.saved_object_id
        key = (like.user_id, saved_object_id)
        if key in seen:
            # The old schema allowed one like per collection. A user may have
            # liked the same object from several collections; the new schema
            # intentionally keeps only one like per user and saved object.
            duplicate_ids.append(like.pk)
            continue
        like.saved_object_id = saved_object_id
        like.save(update_fields=["saved_object"])
        seen.add(key)
    if duplicate_ids:
        Like.objects.filter(pk__in=duplicate_ids).delete()


def reverse_copy_likes(apps, schema_editor):
    # Reverse migration cannot reliably recreate the original membership
    # when an object belongs to several collections; leave the relation empty.
    pass


class Migration(migrations.Migration):
    dependencies = [
        ("albums", "0001_initial"),
        ("catalog", "0001_initial"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.RemoveConstraint(
            model_name="like",
            name="unique_user_like_per_collection_object",
        ),
        migrations.AddField(
            model_name="like",
            name="saved_object",
            field=models.ForeignKey(
                to="catalog.savedobject",
                on_delete=django.db.models.deletion.CASCADE,
                related_name="likes",
                verbose_name="Объект",
                null=True,
            ),
        ),
        migrations.RunPython(copy_likes_to_saved_objects, reverse_copy_likes),
        migrations.RemoveField(
            model_name="like",
            name="collection_object",
        ),
        migrations.AlterField(
            model_name="like",
            name="saved_object",
            field=models.ForeignKey(
                to="catalog.savedobject",
                on_delete=django.db.models.deletion.CASCADE,
                related_name="likes",
                verbose_name="Объект",
            ),
        ),
        migrations.AddConstraint(
            model_name="like",
            constraint=models.UniqueConstraint(
                fields=("user", "saved_object"),
                name="unique_user_like_per_saved_object",
            ),
        ),
    ]
