from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import JsonResponse
from django.shortcuts import render
from django.urls import reverse
from django.utils import timezone
from django.views import View

from timetrack.forms import RecordForm
from timetrack.models import Record
from timetrack.services import RecordService

from .base import TimeTrackModelFormView


class RecordView(TimeTrackModelFormView):
    model = Record
    service = RecordService
    form_class = RecordForm
    success_url = 'timetrack:record_list'
    template_names = {
        'list': 'timetrack/records/list.html', 'create': 'timetrack/records/form.html',
        'update': 'timetrack/records/form.html', 'delete': 'timetrack/records/confirm_delete.html',
    }
    page_titles = {'create': 'Novo registro', 'update': 'Editar registro'}
    form_descriptions = {'create': 'Este registro não precisa representar tempo investido.'}
    form_cancel_urls = {'create': 'timetrack:record_list', 'update': 'timetrack:record_list'}
    form_submit_labels = {'create': 'Salvar registro', 'update': 'Salvar registro'}


class RecordModalCreateView(LoginRequiredMixin, View):
    login_url = '/login/'
    template_name = 'timetrack/components/modal_form.html'

    def get_form(self, request):
        return RecordForm(
            request.POST if request.method == 'POST' else None,
            initial={'occurred_on': timezone.localdate()},
        )

    def get_context(self, form):
        return {
            'form': form,
            'form_action': reverse('timetrack:record_modal_create'),
            'card_title': 'Novo registro',
            'submit_label': 'Salvar registro',
        }

    def get(self, request):
        return render(request, self.template_name, self.get_context(self.get_form(request)))

    def post(self, request):
        form = self.get_form(request)
        if form.is_valid():
            record = RecordService.create(form, user=request.user)
            return JsonResponse({'saved': True, 'id': record.pk}, status=201)
        return render(request, self.template_name, self.get_context(form))


