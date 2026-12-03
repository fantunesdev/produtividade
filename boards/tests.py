from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from common.models import Label
from timetrack.models import TimeEntry

from .models import Board, BoardLabel, BoardList, Card


User = get_user_model()


class SharedLabelTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username='board-owner', password='pass')
        self.member = User.objects.create_user(username='board-member', password='pass')
        self.board = Board.objects.create(name='Shared board', user=self.owner)
        self.board.members.add(self.member)
        self.board_list = BoardList.objects.create(board=self.board, name='To do')
        self.card = Card.objects.create(board_list=self.board_list, title='Card')
        self.label = Label.objects.create(owner=self.owner, name='Música')
        self.link = BoardLabel.objects.create(board=self.board, label=self.label, color='#0079BF')
        self.client.force_login(self.member)

    def test_existing_shared_label_can_be_added_to_card(self):
        response = self.client.post(
            reverse('card_label_toggle', args=[self.card.pk]), {'label_id': self.label.pk},
        )

        self.assertEqual(response.status_code, 302)
        self.assertIn(self.label, self.card.labels.all())
        self.assertEqual(BoardLabel.objects.get(board=self.board, label=self.label).color, '#0079BF')

    def test_member_can_change_board_color_but_not_shared_label_name(self):
        response = self.client.post(
            reverse('card_label_update', args=[self.card.pk, self.label.pk]),
            {'name': 'Música', 'color': '#EB5A46'},
        )

        self.assertEqual(response.status_code, 302)
        self.label.refresh_from_db()
        self.link.refresh_from_db()
        self.assertEqual(self.label.name, 'Música')
        self.assertEqual(self.link.color, '#EB5A46')

    def test_removing_label_from_board_preserves_time_entry_usage(self):
        self.card.labels.add(self.label)
        entry = TimeEntry.objects.create(
            user=self.member, description='Practice', occurred_on='2026-12-03', duration_seconds=900,
        )
        entry.labels.add(self.label)

        response = self.client.post(
            reverse('card_label_delete', args=[self.card.pk, self.label.pk]),
        )

        self.assertEqual(response.status_code, 302)
        self.assertFalse(BoardLabel.objects.filter(board=self.board, label=self.label).exists())
        self.assertFalse(self.card.labels.filter(pk=self.label.pk).exists())
        self.assertTrue(entry.labels.filter(pk=self.label.pk).exists())
        self.assertTrue(Label.objects.filter(pk=self.label.pk).exists())
