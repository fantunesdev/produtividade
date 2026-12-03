from django.db.models import Q

from common.models import Label
from common.services import BaseService
from boards.models import Board


class LabelService(BaseService):
    model = Label
    user_field = 'owner'

    @classmethod
    def get_queryset(cls, user=None):
        if user is None or not getattr(user, 'is_authenticated', False):
            return Label.objects.none()
        visible_boards = Board.objects.filter(Q(user=user) | Q(members=user)).values('pk')
        return Label.objects.filter(
            Q(owner=user) | Q(board_links__board_id__in=visible_boards),
        ).distinct()
