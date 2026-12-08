from django.contrib import admin

from app.admin import PostAdmin

from .models import Opportunity


@admin.register(Opportunity)
class OpportunityAdmin(PostAdmin):
    list_display = ('title', 'category', 'op', 'deadline', 'created', 'closed', 'hidden')
    list_filter = ('hidden', 'closed', 'category')
    search_fields = ('title', 'organisation', 'description', 'op__user__email', 'op__user__name')
    # Its owner can change the deadline, which tells everyone who saved it.
    readonly_fields = PostAdmin.readonly_fields + ('deadline', 'remind_on')
