from django.contrib import admin
from .models import DayPlan, DayPlanItem


class DayPlanItemInline(admin.TabularInline):
    model = DayPlanItem
    extra = 0


@admin.register(DayPlan)
class DayPlanAdmin(admin.ModelAdmin):
    list_display = ("title", "owner", "plan_date", "updated_at")
    list_filter = ("plan_date",)
    search_fields = ("title", "owner__email")
    inlines = [DayPlanItemInline]
