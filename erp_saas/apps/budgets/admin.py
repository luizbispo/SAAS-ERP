from django.contrib import admin

from .models import Budget, BudgetItem


class BudgetItemInline(admin.TabularInline):
    model = BudgetItem
    extra = 1
    readonly_fields = ["subtotal"]


@admin.register(Budget)
class BudgetAdmin(admin.ModelAdmin):
    list_display = ["id", "project", "title", "status", "total_amount", "currency", "created_at"]
    list_filter = ["status", "currency"]
    search_fields = ["title"]
    inlines = [BudgetItemInline]
    readonly_fields = ["total_amount"]


@admin.register(BudgetItem)
class BudgetItemAdmin(admin.ModelAdmin):
    list_display = ["description", "budget", "quantity", "unit_price", "subtotal"]
