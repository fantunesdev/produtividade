from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect
from django.views import View

from timetrack.models import TimeEntry
from timetrack.services import ActiveTimerExists, InvalidTimerState, TimeEntryService


class TimerActionView(LoginRequiredMixin, View):
    login_url = '/login/'
    actions = {'pausar': 'pause', 'retomar': 'resume', 'finalizar': 'finish'}

    def post(self, request, pk, action):
        service_action = self.actions.get(action)
        if service_action is None:
            raise Http404
        entry = get_object_or_404(TimeEntryService.get_queryset(request.user), pk=pk)
        try:
            entry = TimeEntryService.change_timer_state(entry.pk, request.user, service_action)
        except ActiveTimerExists:
            messages.error(request, 'Já existe outro cronômetro em andamento.')
        except InvalidTimerState:
            messages.info(request, 'O cronômetro já foi atualizado.')
        return redirect('timetrack:week', year=entry.occurred_on.isocalendar().year,
                         week=entry.occurred_on.isocalendar().week)
