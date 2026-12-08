from django.contrib import admin

from app.admin import PostAdmin

from .models import Condition, Listing, ListingType, Location


@admin.register(Listing)
class ListingAdmin(PostAdmin):
    list_display = ('title', 'price', 'op', 'created', 'sold', 'hidden')
    list_filter = ('hidden', 'sold', 'category')
    search_fields = ('title', 'description', 'op__user__email', 'op__user__name')


admin.site.register([Condition, ListingType, Location])
