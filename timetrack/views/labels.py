from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import Http404, JsonResponse
from django.views import View

from timetrack.forms import LabelForm
from common.models import Label
from timetrack.services import LabelService

from .base import TimeTrackModelFormView


class QuickLabelCreateView(LoginRequiredMixin, View):
    login_url = '/login/'

    def post(self, request):
        form = LabelForm(request.POST, user=request.user)
        if not form.is_valid():
            return JsonResponse({'errors': form.errors.get_json_data()}, status=400)
        label = LabelService.create(form, user=request.user)
        return JsonResponse({'id': label.pk, 'name': label.name}, status=201)


class LabelView(TimeTrackModelFormView):
    form_uses_user = True
    model = Label
    service = LabelService
    form_class = LabelForm
    success_url = 'timetrack:label_list'
    template_names = {
        'list': 'timetrack/labels/list.html', 'create': 'timetrack/labels/form.html',
        'update': 'timetrack/labels/form.html', 'delete': 'timetrack/labels/confirm_delete.html',
    }
    page_titles = {'create': 'Nova etiqueta', 'update': 'Editar etiqueta'}
    form_cancel_urls = {'create': 'timetrack:label_list', 'update': 'timetrack:label_list'}
    form_submit_labels = {'create': 'Salvar etiqueta', 'update': 'Salvar etiqueta'}
    object_context_name = 'label'

    def get_object(self, request, url_kwargs):
        label = super().get_object(request, url_kwargs)
        if self.action in {'update', 'delete'} and label.owner_id != request.user.pk:
            raise Http404
        return label
