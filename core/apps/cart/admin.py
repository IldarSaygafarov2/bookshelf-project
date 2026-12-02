from django.contrib import admin, messages

from . import models
from .services import cancel_order, OrderError


class CartItemInline(admin.TabularInline):
    model = models.CartItem
    extra = 0


@admin.register(models.Cart)
class CartAdmin(admin.ModelAdmin):
    inlines = [CartItemInline]


class OrderItemInline(admin.TabularInline):
    model = models.OrderItem
    extra = 0


class OrderDeliveryInline(admin.StackedInline):
    model = models.OrderDelivery
    can_delete = False


@admin.register(models.Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ["id", "user", "status", "total", "created_at"]
    list_filter = ["status",]
    inlines = [OrderItemInline, OrderDeliveryInline]
    actions = ["cancel_selected"]

    def get_readonly_fields(self, request, obj=None):
        fields = ["total"]
        if obj and obj.status == models.Order.Status.CANCELLED:
            fields.append("status")
        return fields

    def save_model(self, request, obj, form, change):
        if change and "status" in form.changed_data and obj.status == models.Order.Status.CANCELLED:
            obj.status = models.Order.objects.get(pk=obj.pk).status
            super().save_model(request, obj, form, change)
            cancel_order(obj)
            return
        super().save_model(request, obj, form, change)

    @admin.action(description="Отменить выбранные заказы")
    def cancel_selected(self, request, queryset):
        for order in queryset:
            try:
                cancel_order(order)
            except OrderError as e:
                self.message_user(request, f"№{order.pk}: {e}", messages.WARNING)
