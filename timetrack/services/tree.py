from common.services import BaseService
from timetrack.models import LabelTree


class LabelTreeService(BaseService):
    model = LabelTree
    user_field = 'owner'

