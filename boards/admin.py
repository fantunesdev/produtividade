from django.contrib import admin

from .models import (
    Board, BoardLabel, BoardList, Card, CardActivity, CardAttachment, CardChecklist,
    CardChecklistItem, CardComment,
)


class BoardListInline(admin.TabularInline):
    model = BoardList
    extra = 0


class CardChecklistItemInline(admin.TabularInline):
    model = CardChecklistItem
    extra = 0


class CardChecklistInline(admin.TabularInline):
    model = CardChecklist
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
    inlines = [CardChecklistInline]
    filter_horizontal = ('labels',)


@admin.register(BoardLabel)
class BoardLabelAdmin(admin.ModelAdmin):
    list_display = ('label', 'color', 'board')
    list_filter = ('board', 'color')
    search_fields = ('label__name',)


@admin.register(CardChecklist)
class CardChecklistAdmin(admin.ModelAdmin):
    list_display = ('title', 'card', 'position')
    inlines = [CardChecklistItemInline]


@admin.register(CardComment)
class CardCommentAdmin(admin.ModelAdmin):
    list_display = ('card', 'user', 'created_at')


@admin.register(CardAttachment)
class CardAttachmentAdmin(admin.ModelAdmin):
    list_display = ('original_name', 'card', 'user', 'uploaded_at')


@admin.register(CardActivity)
class CardActivityAdmin(admin.ModelAdmin):
    list_display = ('card', 'user', 'activity_type', 'created_at')
