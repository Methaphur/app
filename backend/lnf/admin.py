from django.contrib import admin

from app.admin import PostAdmin

from .models import Item


@admin.register(Item)
class ItemAdmin(PostAdmin):
    list_display = ('__str__', 'op', 'created', 'claimed', 'hidden')
    list_filter = ('hidden', 'claimed', 'kind')
    search_fields = ('category', 'desc', 'location', 'op__user__email', 'op__user__name')
