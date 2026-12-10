from django.contrib import admin

from .models import Comment, CommentReport, CourseOpens, Item, ItemReport, Itr, LeaderboardRound


@admin.register(Itr)
class ItrAdmin(admin.ModelAdmin):
    list_display = ('__str__', 'inst', 'op', 'appr')
    list_editable = ('appr',)
    list_filter = ('appr', 'course__school', 'year')
    list_select_related = ('course', 'op')
    search_fields = ('course__code', 'course__name', 'inst')
    raw_id_fields = ('course', 'op')


@admin.register(Item)
class ItemAdmin(admin.ModelAdmin):
    list_display = ('name', 'itr', 'op', 'anonymous', 'time')
    list_filter = ('anonymous', 'itr__course__school')
    list_select_related = ('itr__course', 'op')
    search_fields = ('name', 'itr__course__code', 'op__email')
    raw_id_fields = ('itr', 'op')
    date_hierarchy = 'time'


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ('text', 'user', 'itr', 'posted', 'vis')
    list_editable = ('vis',)
    list_select_related = ('itr__course', 'user')
    raw_id_fields = ('itr', 'user')


@admin.register(ItemReport)
class ItemReportAdmin(admin.ModelAdmin):
    list_display = ('item', 'typ', 'desc', 'user', 'time')
    raw_id_fields = ('item', 'user')


@admin.register(CommentReport)
class CommentReportAdmin(admin.ModelAdmin):
    list_display = ('comment', 'typ', 'desc', 'user', 'time')
    raw_id_fields = ('comment', 'user')


@admin.register(LeaderboardRound)
class LeaderboardRoundAdmin(admin.ModelAdmin):
    """Adding a round starts the leaderboard again from zero. Past rounds stay on the leaderboard page."""

    list_display = ('name', 'start')


@admin.register(CourseOpens)
class CourseOpensAdmin(admin.ModelAdmin):
    """What "Popular with your batch" is worked out from."""

    list_display = ('course', 'week', 'batch', 'school', 'count')
    list_filter = ('week', 'school')
    list_select_related = ('course', 'batch', 'school')
    search_fields = ('course__code',)
