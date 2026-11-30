from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views import View

from common.views import BaseView
from .forms import BoardForm, BoardListForm, CardForm, ShareBoardForm
from .models import Board, BoardList, Card
from .services import BoardService, BoardListService, CardService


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
        lists = BoardList.objects.filter(board=board).prefetch_related('cards')
        return render(request, 'boards/board_detail.html', {
            'board': board,
            'lists': lists,
            'list_form': BoardListForm(),
            'share_form': ShareBoardForm(),
            'is_owner': board.user_id == request.user.pk,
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
            CardService.create_for_list(
                board_list,
                title=form.cleaned_data['title'],
                description=form.cleaned_data['description'],
                due_date=form.cleaned_data['due_date'],
                user=request.user,
            )
        else:
            messages.error(request, 'Informe um título válido para o cartão.')
        return redirect('board_detail', pk=board_list.board_id)


class CardUpdateView(LoginRequiredMixin, View):
    def get(self, request, pk):
        card = self.get_card(request, pk)
        return render(request, 'boards/card_form.html', {'form': CardForm(instance=card), 'card': card})

    def post(self, request, pk):
        card = self.get_card(request, pk)
        form = CardForm(request.POST, instance=card)
        if form.is_valid():
            CardService.update(form, card, user=request.user)
            return redirect('board_detail', pk=card.board_list.board_id)
        return render(request, 'boards/card_form.html', {'form': form, 'card': card})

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
            for index, item in enumerate(Card.objects.select_for_update().filter(board_list=old_list)):
                if item.position != index:
                    item.position = index
                    item.save(update_fields=['position', 'updated_at'])
        return JsonResponse({'ok': True})


