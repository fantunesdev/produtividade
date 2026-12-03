from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import Q
from django.http import FileResponse, Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views import View

from common.views import BaseView
from common.models import Label
from .forms import (
    AttachmentForm, BoardForm, BoardListForm, CardDescriptionForm, CardDueDateForm,
    CardForm, CardLabelForm, CardTitleForm,
    ChecklistForm, ChecklistItemForm, CommentForm, ShareBoardForm,
)
from .models import (
    Board, BoardLabel, BoardList, Card, CardActivity, CardAttachment, CardChecklist,
    CardChecklistItem, CardComment,
)
from .services import (
    BoardService, BoardListService, CardService, create_checklist,
    create_checklist_item, record_card_activity,
)


class BoardListView(BaseView):
    action = 'list'
    model = Board
    service = BoardService
    template_names = {'list': 'boards/board_list.html'}


class BoardCreateView(BaseView):
    action = 'create'
    model = Board
    service = BoardService
    form_class = BoardForm
    template_names = {'create': 'boards/board_form.html'}

    def create(self, request, *args, **kwargs):
        form = self.get_form(data=request.POST) if request.method == 'POST' else self.get_form()
        if request.method == 'POST' and form.is_valid():
            board = self.service.create(form, user=self.get_service_user(request))
            return redirect('board_detail', pk=board.pk)
        return self.render_action(request, 'create', {'form': form})


class BoardDetailView(LoginRequiredMixin, View):
    login_url = '/login/'

    def get(self, request, pk):
        board = self.get_board(request, pk)
        lists = BoardList.objects.filter(board=board).prefetch_related(
            'cards__labels', 'cards__checklists__items', 'cards__comments', 'cards__attachments',
        )
        open_card_pk = request.GET.get('open_card', '')
        auto_open_card = (
            CardService.get_queryset(request.user).filter(board_list__board=board, pk=open_card_pk).first()
            if open_card_pk.isdecimal() else None
        )
        auto_open_card_url = reverse('card_detail', kwargs={'pk': auto_open_card.pk}) if auto_open_card else ''
        board_colors = dict(board.label_links.values_list('label_id', 'color'))
        for board_list in lists:
            for card in board_list.cards.all():
                for label in card.labels.all():
                    label.color = board_colors.get(label.pk, '#61BD4F')
        return render(request, 'boards/board_detail.html', {
            'board': board,
            'lists': lists,
            'list_form': BoardListForm(),
            'share_form': ShareBoardForm(),
            'is_owner': board.user_id == request.user.pk,
            'auto_open_card_url': auto_open_card_url,
        })

    @staticmethod
    def get_board(request, pk):
        try:
            return BoardService.get_by_id(pk, request.user)
        except Board.DoesNotExist as error:
            raise Http404 from error


class BoardUpdateView(LoginRequiredMixin, View):
    def get(self, request, pk):
        board = self.get_owned_board(request, pk)
        return render(request, 'boards/board_form.html', {'form': BoardForm(instance=board), 'board': board})

    def post(self, request, pk):
        board = self.get_owned_board(request, pk)
        form = BoardForm(request.POST, instance=board)
        if form.is_valid():
            BoardService.update(form, board, user=request.user)
            return redirect('board_detail', pk=board.pk)
        return render(request, 'boards/board_form.html', {'form': form, 'board': board})

    @staticmethod
    def get_owned_board(request, pk):
        board = get_object_or_404(BoardService.get_queryset(request.user), pk=pk)
        if board.user_id != request.user.pk:
            raise PermissionDenied
        return board


class BoardDeleteView(LoginRequiredMixin, View):
    def post(self, request, pk):
        board = get_object_or_404(Board.objects.filter(user=request.user), pk=pk)
        board.delete()
        messages.success(request, 'O quadro foi excluído.')
        return redirect('board_list')


class BoardActionView(LoginRequiredMixin, View):
    def post(self, request, pk, action):
        board = get_object_or_404(BoardService.get_queryset(request.user), pk=pk)
        if action == 'add-list':
            form = BoardListForm(request.POST)
            if form.is_valid():
                BoardListService.create_for_board(board, form.cleaned_data['name'])
            else:
                messages.error(request, 'Informe um nome válido para a lista.')
        elif action == 'share':
            if board.user_id != request.user.pk:
                raise PermissionDenied
            form = ShareBoardForm(request.POST)
            if form.is_valid():
                member = form.cleaned_data['username']
                if member.pk == board.user_id:
                    form.add_error('username', 'Você já é o proprietário deste quadro.')
                else:
                    board.members.add(member)
                    messages.success(request, f'Quadro compartilhado com {member.username}.')
            if form.errors:
                messages.error(request, 'Não foi possível compartilhar o quadro. Verifique o usuário informado.')
        return redirect('board_detail', pk=board.pk)


class CardCreateView(LoginRequiredMixin, View):
    def post(self, request, list_pk):
        board_list = get_object_or_404(BoardListService.get_queryset(request.user), pk=list_pk)
        form = CardForm(request.POST)
        if form.is_valid():
            card = CardService.create_for_list(
                board_list,
                title=form.cleaned_data['title'],
                description=form.cleaned_data['description'],
                due_date=form.cleaned_data['due_date'],
                user=request.user,
            )
            record_card_activity(card, request.user, CardActivity.ActivityType.CREATED)
        else:
            messages.error(request, 'Informe um título válido para o cartão.')
        return redirect('board_detail', pk=board_list.board_id)


class CardUpdateView(LoginRequiredMixin, View):
    def get(self, request, pk):
        card = self.get_card(request, pk)
        board_url = reverse('board_detail', kwargs={'pk': card.board_list.board_id})
        return redirect(f'{board_url}?open_card={card.pk}')

    def post(self, request, pk):
        card = self.get_card(request, pk)
        form = CardForm(request.POST, instance=card)
        if form.is_valid():
            CardService.update(form, card, user=request.user)
            return redirect('card_detail', pk=card.pk)
        messages.error(request, 'Confira os dados do cartão e tente novamente.')
        return redirect('card_detail', pk=card.pk)

    @staticmethod
    def get_card(request, pk):
        return get_object_or_404(CardService.get_queryset(request.user), pk=pk)


class CardDeleteView(LoginRequiredMixin, View):
    def post(self, request, pk):
        card = get_object_or_404(CardService.get_queryset(request.user), pk=pk)
        board_id = card.board_list.board_id
        card.delete()
        return redirect('board_detail', pk=board_id)


class CardMoveView(LoginRequiredMixin, View):
    @transaction.atomic
    def post(self, request, pk):
        card = get_object_or_404(CardService.get_queryset(request.user), pk=pk)
        destination = get_object_or_404(BoardListService.get_queryset(request.user), pk=request.POST.get('list_id'))
        if destination.board_id != card.board_list.board_id:
            raise PermissionDenied
        cards = list(Card.objects.select_for_update().filter(board_list=destination).exclude(pk=card.pk))
        try:
            position = int(request.POST.get('position', len(cards)))
        except (TypeError, ValueError):
            return JsonResponse({'error': 'Posição inválida.'}, status=400)
        position = max(0, min(position, len(cards)))
        old_list = card.board_list
        cards.insert(position, card)
        for index, item in enumerate(cards):
            if item.position != index or item.board_list_id != destination.pk:
                item.board_list = destination
                item.position = index
                item.save(update_fields=['board_list', 'position', 'updated_at'])
        if old_list.pk != destination.pk:
            record_card_activity(
                card, request.user, CardActivity.ActivityType.MOVED,
                details=f'{old_list.name} → {destination.name}',
                from_list=old_list, to_list=destination,
            )
            for index, item in enumerate(Card.objects.select_for_update().filter(board_list=old_list)):
                if item.position != index:
                    item.position = index
                    item.save(update_fields=['position', 'updated_at'])
        return JsonResponse({'ok': True})


class CardDetailView(LoginRequiredMixin, View):
    def get(self, request, pk):
        card = get_object_or_404(
            CardService.get_queryset(request.user).prefetch_related(
                'labels', 'checklists__items', 'attachments', 'comments__user',
                'activities__user', 'activities__from_list', 'activities__to_list',
            ),
            pk=pk,
        )
        comments = list(card.comments.all())
        history = [
            activity for activity in card.activities.all()
            if activity.activity_type != CardActivity.ActivityType.COMMENTED
        ]
        feed = [
            {'kind': 'comment', 'entry': comment, 'created_at': comment.created_at}
            for comment in comments
        ]
        feed.extend({'kind': 'activity', 'entry': activity, 'created_at': activity.created_at} for activity in history)
        feed.sort(key=lambda entry: (entry['created_at'], entry['entry'].pk), reverse=True)
        board = card.board_list.board
        board_colors = dict(board.label_links.values_list('label_id', 'color'))
        labels = Label.objects.filter(
            Q(owner=request.user) | Q(board_links__board=board),
        ).distinct()
        for label in labels:
            label.color = board_colors.get(label.pk, '#61BD4F')
        for label in card.labels.all():
            label.color = board_colors.get(label.pk, '#61BD4F')
        return render(request, 'boards/card_detail.html', {
            'card': card,
            'board': board,
            'checklists': card.checklists.all(),
            'labels': labels,
            'label_colors': BoardLabel.COLOR_PALETTE,
            'selected_label_ids': {label.pk for label in card.labels.all()},
            'label_form': CardLabelForm(),
            'attachments': card.attachments.all(),
            'feed': feed,
            'comments': comments,
            'history': history,
            'title_form': CardTitleForm(instance=card),
            'description_form': CardDescriptionForm(instance=card),
            'due_date_form': CardDueDateForm(instance=card),
            'checklist_form': ChecklistForm(),
            'comment_form': CommentForm(),
            'attachment_form': AttachmentForm(),
            'checklist_item_form': ChecklistItemForm(),
        })


class CardDueDateView(LoginRequiredMixin, View):
    def post(self, request, pk):
        card = get_object_or_404(CardService.get_queryset(request.user), pk=pk)
        old_date = card.due_date
        if request.POST.get('remove'):
            card.due_date = None
            card.save(update_fields=['due_date', 'updated_at'])
        else:
            form = CardDueDateForm(request.POST, instance=card)
            if not form.is_valid():
                messages.error(request, 'Informe uma data de entrega válida.')
                return redirect('card_detail', pk=card.pk)
            form.save()
        if old_date != card.due_date:
            record_card_activity(
                card, request.user, CardActivity.ActivityType.DUE_DATE_SET,
                details=f'Data de entrega: {card.due_date:%d/%m/%Y}' if card.due_date else 'Data de entrega removida',
            )
        return redirect('card_detail', pk=card.pk)


class CardContentUpdateView(LoginRequiredMixin, View):
    form_classes = {
        'title': (CardTitleForm, 'título'),
        'description': (CardDescriptionForm, 'descrição'),
    }

    def post(self, request, pk, field):
        card = get_object_or_404(CardService.get_queryset(request.user), pk=pk)
        form_config = self.form_classes.get(field)
        if form_config is None:
            raise Http404
        form_class, field_label = form_config
        form = form_class(request.POST, instance=card)
        if form.is_valid():
            form.save()
            record_card_activity(
                card, request.user, CardActivity.ActivityType.UPDATED,
                details=f'Atualizou o {field_label} do cartão',
            )
        else:
            messages.error(request, f'Não foi possível atualizar o {field_label} do cartão.')
        return redirect('card_detail', pk=card.pk)


class CardLabelToggleView(LoginRequiredMixin, View):
    def post(self, request, card_pk):
        card = get_object_or_404(CardService.get_queryset(request.user), pk=card_pk)
        board = card.board_list.board
        label = get_object_or_404(
            Label.objects.filter(Q(owner=request.user) | Q(board_links__board=board)).distinct(),
            pk=request.POST.get('label_id'),
        )
        if card.labels.filter(pk=label.pk).exists():
            card.labels.remove(label)
        else:
            BoardLabel.objects.get_or_create(board=board, label=label)
            card.labels.add(label)
        return redirect('card_detail', pk=card.pk)


class CardLabelCreateView(LoginRequiredMixin, View):
    def post(self, request, card_pk):
        card = get_object_or_404(CardService.get_queryset(request.user), pk=card_pk)
        form = CardLabelForm(request.POST)
        if form.is_valid():
            name = form.cleaned_data['name'].strip()
            board = card.board_list.board
            label = Label.objects.filter(
                Q(owner=request.user) | Q(board_links__board=board),
                name__iexact=name,
            ).distinct().first()
            if label is None:
                label = Label.objects.create(owner=request.user, name=name)
            BoardLabel.objects.update_or_create(
                board=board, label=label, defaults={'color': form.cleaned_data['color']},
            )
            card.labels.add(label)
        else:
            messages.error(request, 'Confira o nome e a cor da etiqueta.')
        return redirect('card_detail', pk=card.pk)


class CardLabelUpdateView(LoginRequiredMixin, View):
    def post(self, request, card_pk, label_pk):
        card = get_object_or_404(CardService.get_queryset(request.user), pk=card_pk)
        board = card.board_list.board
        link = get_object_or_404(BoardLabel.objects.select_related('label'), board=board, label_id=label_pk)
        label = link.label
        form = CardLabelForm(request.POST)
        if form.is_valid():
            new_name = form.cleaned_data['name'].strip()
            if label.owner_id == request.user.pk:
                label.name = new_name
                label.save(update_fields=['name'])
            elif new_name != label.name:
                messages.error(request, 'Somente a pessoa proprietária pode alterar o nome compartilhado da etiqueta.')
                return redirect('card_detail', pk=card.pk)
            link.color = form.cleaned_data['color']
            link.save(update_fields=['color'])
        else:
            messages.error(request, 'Confira o nome e a cor da etiqueta.')
        return redirect('card_detail', pk=card.pk)


class CardLabelDeleteView(LoginRequiredMixin, View):
    def post(self, request, card_pk, label_pk):
        card = get_object_or_404(CardService.get_queryset(request.user), pk=card_pk)
        board = card.board_list.board
        get_object_or_404(BoardLabel, board=board, label_id=label_pk).delete()
        cards_in_board = Card.objects.filter(board_list__board=board)
        through = Card.labels.through
        through.objects.filter(card_id__in=cards_in_board, label_id=label_pk).delete()
        return redirect('card_detail', pk=card.pk)


class ChecklistCreateView(LoginRequiredMixin, View):
    def post(self, request, card_pk):
        card = get_object_or_404(CardService.get_queryset(request.user), pk=card_pk)
        form = ChecklistForm(request.POST)
        if form.is_valid():
            checklist = create_checklist(card, form.cleaned_data['title'])
            record_card_activity(card, request.user, CardActivity.ActivityType.CHECKLIST_ADDED, checklist.title)
        return redirect('card_detail', pk=card.pk)


class ChecklistUpdateView(LoginRequiredMixin, View):
    def post(self, request, card_pk, checklist_pk):
        card = get_object_or_404(CardService.get_queryset(request.user), pk=card_pk)
        checklist = get_object_or_404(CardChecklist, pk=checklist_pk, card=card)
        form = ChecklistForm(request.POST)
        if form.is_valid():
            checklist.title = form.cleaned_data['title']
            checklist.save(update_fields=['title'])
        return redirect('card_detail', pk=card.pk)


class ChecklistDeleteView(LoginRequiredMixin, View):
    def post(self, request, card_pk, checklist_pk):
        card = get_object_or_404(CardService.get_queryset(request.user), pk=card_pk)
        get_object_or_404(CardChecklist, pk=checklist_pk, card=card).delete()
        return redirect('card_detail', pk=card.pk)


class ChecklistItemCreateView(LoginRequiredMixin, View):
    def post(self, request, card_pk, checklist_pk):
        card = get_object_or_404(CardService.get_queryset(request.user), pk=card_pk)
        checklist = get_object_or_404(CardChecklist, pk=checklist_pk, card=card)
        form = ChecklistItemForm(request.POST)
        if form.is_valid():
            create_checklist_item(
                checklist, form.cleaned_data['text'], form.cleaned_data['due_date'],
            )
        return redirect('card_detail', pk=card.pk)


class ChecklistItemUpdateView(LoginRequiredMixin, View):
    def post(self, request, card_pk, item_pk):
        card = get_object_or_404(CardService.get_queryset(request.user), pk=card_pk)
        item = get_object_or_404(CardChecklistItem, pk=item_pk, checklist__card=card)
        form = ChecklistItemForm(request.POST)
        if form.is_valid():
            item.text = form.cleaned_data['text']
            item.due_date = form.cleaned_data['due_date']
            item.save(update_fields=['text', 'due_date', 'updated_at'])
        return redirect('card_detail', pk=card.pk)


class ChecklistItemToggleView(LoginRequiredMixin, View):
    def post(self, request, card_pk, item_pk):
        card = get_object_or_404(CardService.get_queryset(request.user), pk=card_pk)
        item = get_object_or_404(CardChecklistItem, pk=item_pk, checklist__card=card)
        item.is_completed = not item.is_completed
        item.save(update_fields=['is_completed', 'updated_at'])
        return redirect('card_detail', pk=card.pk)


class ChecklistItemDeleteView(LoginRequiredMixin, View):
    def post(self, request, card_pk, item_pk):
        card = get_object_or_404(CardService.get_queryset(request.user), pk=card_pk)
        item = get_object_or_404(CardChecklistItem, pk=item_pk, checklist__card=card)
        item.delete()
        return redirect('card_detail', pk=card.pk)


class ChecklistItemMoveView(LoginRequiredMixin, View):
    @transaction.atomic
    def post(self, request, card_pk, item_pk):
        card = get_object_or_404(CardService.get_queryset(request.user), pk=card_pk)
        item = get_object_or_404(CardChecklistItem.objects.select_for_update(), pk=item_pk, checklist__card=card)
        destination = get_object_or_404(CardChecklist, pk=request.POST.get('checklist_id'), card=card)
        source = item.checklist
        items = list(CardChecklistItem.objects.select_for_update().filter(checklist=destination).exclude(pk=item.pk))
        try:
            position = int(request.POST.get('position', len(items)))
        except (TypeError, ValueError):
            return JsonResponse({'error': 'Posição inválida.'}, status=400)
        items.insert(max(0, min(position, len(items))), item)
        for index, checklist_item in enumerate(items):
            if checklist_item.position != index or checklist_item.checklist_id != destination.pk:
                checklist_item.checklist = destination
                checklist_item.position = index
                checklist_item.save(update_fields=['checklist', 'position', 'updated_at'])
        if source.pk != destination.pk:
            for index, checklist_item in enumerate(CardChecklistItem.objects.select_for_update().filter(checklist=source)):
                if checklist_item.position != index:
                    checklist_item.position = index
                    checklist_item.save(update_fields=['position', 'updated_at'])
        return JsonResponse({'ok': True})


class CardCommentCreateView(LoginRequiredMixin, View):
    def post(self, request, card_pk):
        card = get_object_or_404(CardService.get_queryset(request.user), pk=card_pk)
        form = CommentForm(request.POST)
        if form.is_valid():
            comment = CardComment.objects.create(card=card, user=request.user, text=form.cleaned_data['text'])
            record_card_activity(card, request.user, CardActivity.ActivityType.COMMENTED, str(comment.pk))
        return redirect('card_detail', pk=card.pk)


class CardCommentUpdateView(LoginRequiredMixin, View):
    def post(self, request, card_pk, comment_pk):
        card = get_object_or_404(CardService.get_queryset(request.user), pk=card_pk)
        comment = get_object_or_404(CardComment, pk=comment_pk, card=card)
        if comment.user_id != request.user.pk:
            raise PermissionDenied
        form = CommentForm(request.POST)
        if form.is_valid():
            comment.text = form.cleaned_data['text']
            comment.save(update_fields=['text', 'updated_at'])
        else:
            messages.error(request, 'O comentário não pode ficar vazio.')
        return redirect('card_detail', pk=card.pk)


class CardCommentDeleteView(LoginRequiredMixin, View):
    def post(self, request, card_pk, comment_pk):
        card = get_object_or_404(CardService.get_queryset(request.user), pk=card_pk)
        comment = get_object_or_404(CardComment, pk=comment_pk, card=card)
        if comment.user_id != request.user.pk and card.board_list.board.user_id != request.user.pk:
            raise PermissionDenied
        comment.delete()
        return redirect('card_detail', pk=card.pk)


class CardAttachmentUploadView(LoginRequiredMixin, View):
    def post(self, request, card_pk):
        card = get_object_or_404(CardService.get_queryset(request.user), pk=card_pk)
        form = AttachmentForm(request.POST, request.FILES)
        if form.is_valid():
            uploaded_file = form.cleaned_data['file']
            attachment = CardAttachment.objects.create(
                card=card,
                user=request.user,
                file=uploaded_file,
                original_name=uploaded_file.name.replace('\\', '/').rsplit('/', 1)[-1][:255],
            )
            record_card_activity(card, request.user, CardActivity.ActivityType.ATTACHMENT_ADDED, attachment.original_name)
        else:
            messages.error(request, 'Não foi possível anexar o arquivo. O limite é 25 MB.')
        return redirect('card_detail', pk=card.pk)


class CardAttachmentDownloadView(LoginRequiredMixin, View):
    def get(self, request, card_pk, attachment_pk):
        card = get_object_or_404(CardService.get_queryset(request.user), pk=card_pk)
        attachment = get_object_or_404(CardAttachment, pk=attachment_pk, card=card)
        response = FileResponse(attachment.file.open('rb'), as_attachment=True, filename=attachment.original_name)
        response['X-Content-Type-Options'] = 'nosniff'
        return response


class CardAttachmentDeleteView(LoginRequiredMixin, View):
    def post(self, request, card_pk, attachment_pk):
        card = get_object_or_404(CardService.get_queryset(request.user), pk=card_pk)
        attachment = get_object_or_404(CardAttachment, pk=attachment_pk, card=card)
        if card.board_list.board.user_id != request.user.pk and attachment.user_id != request.user.pk:
            raise PermissionDenied
        attachment.file.delete(save=False)
        attachment.delete()
        return redirect('card_detail', pk=card.pk)


