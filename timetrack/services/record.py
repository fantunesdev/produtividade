from common.services import BaseService
from timetrack.models import Record


class RecordService(BaseService):
    model = Record
