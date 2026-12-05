from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, render
from django.urls import reverse
from django.utils import timezone
from django.views import View

from timetrack.formatting import format_duration
from timetrack.forms import TimeEntryForm
from timetrack.models import ConceptLabel, LabelTreeRelation, TimeEntry
from timetrack.services import TimeEntryService
from timetrack.services import ClassificationService

from .base import TimeTrackModelFormView


def classification_context(user):
    return {
        'label_tree_edges': list(LabelTreeRelation.objects.filter(
            tree__owner=user,
        ).values(
            'tree_id', 'source_label_id', 'related_label_id',
            'source_label__name', 'related_label__name',
        )),
        'label_concepts': list(ConceptLabel.objects.filter(
            concept__owner=user,
        ).values('label_id', 'concept_id', 'concept__name')),
    }


class SessionModalDetailView(LoginRequiredMixin, View):
    login_url = '/login/'

    def get(self, request, pk):
        entry = get_object_or_404(
            TimeEntryService.get_queryset(request.user).prefetch_related('labels'), pk=pk,
        )
        return render(request, 'timetrack/sessions/modal_detail.html', {
            'entry': entry,
            'duration_label': format_duration(entry.current_duration_seconds()),
            'effective_labels': ClassificationService.effective_labels(entry),
            'effective_concepts': ClassificationService.effective_concepts(entry),
        })


class SessionDuplicateView(LoginRequiredMixin, View):
    login_url = '/login/'
    template_name = 'timetrack/components/modal_form.html'

    def get_source(self, request, pk):
        return get_object_or_404(TimeEntryService.get_queryset(request.user), pk=pk)

    def get_initial(self, source):
        return {
            'description': source.description,
            'notes': source.notes,
            'occurred_on': timezone.localdate(),
            'labels': list(source.labels.values_list('pk', flat=True)),
            'concepts': list(source.concepts.values_list('pk', flat=True)),
        }

    def get(self, request, pk):
        source = self.get_source(request, pk)
        form = TimeEntryForm(user=request.user, initial=self.get_initial(source))
        return render(request, self.template_name, {
            'form': form,
            'source': source,
            'form_action': reverse('timetrack:session_duplicate', args=[source.pk]),
            'card_title': 'Dados da sessão',
            'submit_label': 'Criar sessão',
            'show_quick_label_button': True,
            **classification_context(request.user),
        })

    def post(self, request, pk):
        source = self.get_source(request, pk)
        form = TimeEntryForm(request.POST, user=request.user)
        if form.is_valid():
            entry = TimeEntryService.create(form, user=request.user)
            return JsonResponse({'saved': True, 'id': entry.pk}, status=201)
        return render(request, self.template_name, {
            'form': form,
            'source': source,
            'form_action': reverse('timetrack:session_duplicate', args=[source.pk]),
            'card_title': 'Dados da sessão',
            'submit_label': 'Criar sessão',
            'show_quick_label_button': True,
            **classification_context(request.user),
        })


class SessionQuickCreateView(LoginRequiredMixin, View):
    login_url = '/login/'
    template_name = 'timetrack/components/modal_form.html'

    def get(self, request):
        form = TimeEntryForm(user=request.user, initial={'occurred_on': timezone.localdate()})
        return render(request, self.template_name, {
            'form': form,
            'form_action': reverse('timetrack:session_quick_create'),
            'submit_label': 'Criar sessão',
            'card_title': 'Dados da sessão',
            'show_quick_label_button': True,
            **classification_context(request.user),
        })

    def post(self, request):
        form = TimeEntryForm(request.POST, user=request.user)
        if form.is_valid():
            entry = TimeEntryService.create(form, user=request.user)
            return JsonResponse({'saved': True, 'id': entry.pk}, status=201)
        return render(request, self.template_name, {
            'form': form,
            'form_action': reverse('timetrack:session_quick_create'),
            'submit_label': 'Criar sessão',
            'card_title': 'Dados da sessão',
            'show_quick_label_button': True,
            **classification_context(request.user),
        })


class SessionEditModalView(LoginRequiredMixin, View):
    login_url = '/login/'
    template_name = 'timetrack/components/modal_form.html'

    def get_entry(self, request, pk):
        return get_object_or_404(TimeEntryService.get_queryset(request.user), pk=pk)

    def get_form(self, request, entry):
        return TimeEntryForm(
            request.POST if request.method == 'POST' else None,
            user=request.user,
            instance=entry,
            include_duration=entry.status != TimeEntry.Status.RUNNING,
        )

    def get_context(self, form, entry):
        return {
            'form': form,
            'form_action': reverse('timetrack:session_edit_modal', args=[entry.pk]),
            'submit_label': 'Salvar alterações',
            'card_title': 'Dados da sessão',
            'show_quick_label_button': True,
            'delete_url': reverse('timetrack:session_delete_modal', args=[entry.pk]),
            **classification_context(self.request.user),
        }

    def get(self, request, pk):
        entry = self.get_entry(request, pk)
        return render(request, self.template_name, self.get_context(self.get_form(request, entry), entry))

    def post(self, request, pk):
        entry = self.get_entry(request, pk)
        form = self.get_form(request, entry)
        if form.is_valid():
            TimeEntryService.update(form, entry, user=request.user)
            return JsonResponse({'saved': True, 'id': entry.pk})
        return render(request, self.template_name, self.get_context(form, entry))


class SessionDeleteModalView(LoginRequiredMixin, View):
    login_url = '/login/'

    def post(self, request, pk):
        entry = get_object_or_404(TimeEntryService.get_queryset(request.user), pk=pk)
        TimeEntryService.delete(entry)
        return JsonResponse({'deleted': True, 'id': pk})


class TimeEntryView(TimeTrackModelFormView):
    form_uses_user = True
    model = TimeEntry
    service = TimeEntryService
    form_class = TimeEntryForm
    success_url = 'timetrack:week_current'
    template_names = {'create': 'timetrack/sessions/form.html', 'update': 'timetrack/sessions/form.html'}
    page_titles = {'create': 'Nova sessão', 'update': 'Editar sessão'}
    object_context_name = 'entry'
    form_descriptions = {'create': 'O tempo investido é separado do intervalo entre abrir e salvar este formulário.'}
    form_cancel_urls = {'create': 'timetrack:week_current', 'update': 'timetrack:week_current'}
    form_submit_labels = {'create': 'Salvar sessão manual', 'update': 'Salvar alterações'}

    def get_form_kwargs(self, data=None, files=None, instance=None):
        kwargs = super().get_form_kwargs(data=data, files=files, instance=instance)
        kwargs['timer_mode'] = self.action == 'create' and data is not None and data.get('action') == 'start_timer'
        kwargs['include_duration'] = instance is None or instance.status != TimeEntry.Status.RUNNING
        return kwargs

    def get_object(self, request, url_kwargs):
        self.object = super().get_object(request, url_kwargs)
        return self.object

    def get_success_url(self):
        if self.action == 'update' and hasattr(self, 'object'):
            iso = self.object.occurred_on.isocalendar()
            return reverse('timetrack:week', kwargs={'year': iso.year, 'week': iso.week})
        return super().get_success_url()
