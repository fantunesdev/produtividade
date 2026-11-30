from django.contrib import admin

from .models import Board, BoardList, Card


class BoardListInline(admin.TabularInline):
    model = BoardList
    extra = 0


@admin.register(Board)
class BoardAdmin(admin.ModelAdmin):
    list_display = ('name', 'user', 'created_at')
    search_fields = ('name', 'user__username')
    filter_horizontal = ('members',)
    inlines = [BoardListInline]


@admin.register(Card)
class CardAdmin(admin.ModelAdmin):
    list_display = ('title', 'board_list', 'user', 'due_date')
    search_fields = ('title', 'description')
