from django.contrib import admin

from .models import Notification


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ('title', 'user', 'kind', 'alert', 'read', 'created')
    list_filter = ('kind',)
    list_select_related = ('user',)
    raw_id_fields = ('user', 'listing', 'item', 'opportunity')

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
