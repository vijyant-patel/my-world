from django.contrib import admin
from .models import CompoundingPlan, CompoundingDayLog


class CompoundingDayLogInline(admin.TabularInline):
    model = CompoundingDayLog
    extra = 0
    readonly_fields = ('day_number', 'date', 'opening_balance', 'target_profit', 'expected_closing_balance', 'checked_at')


@admin.register(CompoundingPlan)
class CompoundingPlanAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'name', 'principal_amount', 'rate_value', 'rate_type', 'total_steps', 'projected_final_balance', 'created_at')
    list_filter = ('rate_type', 'include_all_days', 'is_active')
    search_fields = ('name', 'user__phone', 'user__name')
    inlines = [CompoundingDayLogInline]


@admin.register(CompoundingDayLog)
class CompoundingDayLogAdmin(admin.ModelAdmin):
    list_display = ('id', 'plan', 'day_number', 'date', 'target_profit', 'status', 'actual_profit', 'checked_at')
    list_filter = ('status', 'date')
