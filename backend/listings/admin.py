from django.contrib import admin

from app.admin import PostAdmin

from .models import Auction, Bid, Condition, Listing, ListingType, Location, Offer


@admin.register(Listing)
class ListingAdmin(PostAdmin):
    raw_id_fields = ('op', 'buyer')
    list_display = ('title', 'price', 'op', 'created', 'sold', 'hidden')
    list_filter = ('hidden', 'sold', 'category')
    search_fields = ('title', 'description', 'op__user__email', 'op__user__name')



@admin.register(Offer)
class OfferAdmin(admin.ModelAdmin):
    list_display = ('listing', 'by', 'amount', 'created')
    list_select_related = ('listing', 'by__user')
    raw_id_fields = ('listing', 'by')
    search_fields = ('listing__title', 'by__user__email', 'by__user__name')


@admin.register(Auction)
class AuctionAdmin(admin.ModelAdmin):
    list_display = ('listing', 'increment', 'buyout', 'ends', 'closed')
    list_select_related = ('listing',)
    raw_id_fields = ('listing',)
    search_fields = ('listing__title',)


@admin.register(Bid)
class BidAdmin(admin.ModelAdmin):
    list_display = ('auction', 'by', 'amount', 'created')
    list_select_related = ('auction__listing', 'by__user')
    raw_id_fields = ('auction', 'by')
    search_fields = ('auction__listing__title', 'by__user__email', 'by__user__name')


admin.site.register([Condition, ListingType, Location])
