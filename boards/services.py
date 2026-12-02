from django.db.models import Max

from common.services import BaseService
from .models import Board, BoardList, Card, CardActivity, CardChecklist, CardChecklistItem


class BoardService(BaseService):
    model = Board
    members_field = 'members'

    @classmethod
    def get_queryset(cls, user=None):
        return super().get_queryset(user).select_related('user').prefetch_related('members')


class BoardListService(BaseService):
    model = BoardList
    user_field = None

    @classmethod
    def get_queryset(cls, user=None):
        if user is None or not getattr(user, 'is_authenticated', False):
            return BoardList.objects.none()
        visible_boards = BoardService.get_queryset(user).values('pk')
        return BoardList.objects.filter(board_id__in=visible_boards).select_related('board')

    @classmethod
    def create_for_board(cls, board, name):
        current = board.lists.aggregate(max_position=Max('position'))['max_position']
        position = (current if current is not None else -1) + 1
        return BoardList.objects.create(board=board, name=name, position=position)


class CardService(BaseService):
    model = Card
    user_field = None

    @classmethod
    def get_queryset(cls, user=None):
        if user is None or not getattr(user, 'is_authenticated', False):
            return Card.objects.none()
        visible_boards = BoardService.get_queryset(user).values('pk')
        return Card.objects.filter(board_list__board_id__in=visible_boards).select_related(
            'board_list', 'board_list__board', 'user'
        )

    @classmethod
    def create_for_list(cls, board_list, title, description='', due_date=None, user=None):
        current = board_list.cards.aggregate(max_position=Max('position'))['max_position']
        position = (current if current is not None else -1) + 1
        return Card.objects.create(
            board_list=board_list,
            title=title,
            description=description,
            due_date=due_date or None,
            user=user,
            position=position,
        )


def record_card_activity(card, user, activity_type, details='', from_list=None, to_list=None):
    return CardActivity.objects.create(
        card=card,
        user=user,
        activity_type=activity_type,
        details=details,
        from_list=from_list,
        to_list=to_list,
    )


def create_checklist(card, title):
    current = card.checklists.aggregate(max_position=Max('position'))['max_position']
    return CardChecklist.objects.create(
        card=card,
        title=title,
        position=(current if current is not None else -1) + 1,
    )


def create_checklist_item(checklist, text, due_date=None):
    current = checklist.items.aggregate(max_position=Max('position'))['max_position']
    return CardChecklistItem.objects.create(
        checklist=checklist,
        text=text,
        due_date=due_date,
        position=(current if current is not None else -1) + 1,
    )
