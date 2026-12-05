from common.services import BaseService
from timetrack.models import Concept


class ConceptService(BaseService):
    model = Concept
    user_field = 'owner'

