from django.contrib import admin
from django.utils.html import format_html

from .models import Club, Period, Venue


@admin.register(Club)
class ClubAdmin(admin.ModelAdmin):
    list_display = ('name', 'created', 'hidden')
    list_editable = ('hidden',)
    search_fields = ('name', 'about')
    autocomplete_fields = ('managers',)
    # Managers upload it in the app, which checks the photo.
    readonly_fields = ('logo', 'preview', 'created')

    @admin.display(description='')
    def preview(self, club):
        return format_html('<img src="{}" style="max-width: 160px">', club.logo.url) if club.logo else ''


@admin.register(Venue)
class VenueAdmin(admin.ModelAdmin):
    list_display = ('name', 'active')
    list_editable = ('active',)
    search_fields = ('name',)


@admin.register(Period)
class PeriodAdmin(admin.ModelAdmin):
    list_display = ('name', 'kind', 'first_day', 'last_day')
    list_filter = ('kind',)
    date_hierarchy = 'first_day'
