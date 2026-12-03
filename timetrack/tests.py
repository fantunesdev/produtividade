from datetime import timedelta
from decimal import Decimal
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from boards.models import Board, BoardLabel, BoardList, Card
from common.models import Label
from .models import Record, TimeEntry
from .services import ActiveTimerExists, TimeEntryService


User = get_user_model()


class TimeTrackTestCase(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='timetrack-user', password='pass')
        self.other_user = User.objects.create_user(username='other-user', password='pass')
        self.client.force_login(self.user)


class AccessAndTagTests(TimeTrackTestCase):
    def test_views_require_login(self):
        self.client.logout()
        response = self.client.get(reverse('timetrack:week_current'))
        self.assertEqual(response.status_code, 302)
        self.assertIn('/login/', response['Location'])

    def test_user_only_sees_and_edits_own_records(self):
        label = Label.objects.create(owner=self.other_user, name='Private')
        entry = TimeEntry.objects.create(
            user=self.other_user, description='Private session', occurred_on=timezone.localdate(), duration_seconds=60,
        )
        record = Record.objects.create(user=self.other_user, content='Private note', occurred_on=timezone.localdate())

        response = self.client.get(reverse('timetrack:week_current'))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, 'Private session')
        self.assertNotContains(response, 'Private')
        self.assertEqual(self.client.get(reverse('timetrack:session_update', args=[entry.pk])).status_code, 404)
        self.assertEqual(self.client.get(reverse('timetrack:session_duplicate', args=[entry.pk])).status_code, 404)
        self.assertEqual(self.client.get(reverse('timetrack:session_edit_modal', args=[entry.pk])).status_code, 404)
        self.assertEqual(self.client.get(reverse('timetrack:label_update', args=[label.pk])).status_code, 404)
        self.assertEqual(self.client.get(reverse('timetrack:record_update', args=[record.pk])).status_code, 404)

    def test_label_crud_and_duplicates_are_scoped_to_user(self):
        response = self.client.post(reverse('timetrack:label_create'), {'name': 'Health'})
        self.assertRedirects(response, reverse('timetrack:label_list'))
        label = Label.objects.get(owner=self.user, name='Health')
        self.assertEqual(self.client.post(reverse('timetrack:label_create'), {'name': 'health'}).status_code, 200)
        self.assertEqual(Label.objects.filter(owner=self.user).count(), 1)

        response = self.client.post(reverse('timetrack:label_update', args=[label.pk]), {'name': 'Wellbeing'})
        self.assertRedirects(response, reverse('timetrack:label_list'))
        label.refresh_from_db()
        self.assertEqual(label.name, 'Wellbeing')

        response = self.client.post(reverse('timetrack:label_delete', args=[label.pk]))
        self.assertRedirects(response, reverse('timetrack:label_list'))
        self.assertFalse(Label.objects.filter(pk=label.pk).exists())

    def test_quick_label_creation_returns_json_for_session_modal(self):
        response = self.client.post(reverse('timetrack:label_quick_create'), {'name': 'Música'})
        self.assertEqual(response.status_code, 201)
        label = Label.objects.get(owner=self.user, name='Música')
        self.assertTrue(label.is_active)
        self.assertEqual(response.json(), {'id': label.pk, 'name': 'Música'})

    def test_quick_label_creation_returns_validation_errors(self):
        Label.objects.create(owner=self.user, name='Música')
        response = self.client.post(reverse('timetrack:label_quick_create'), {'name': 'música'})
        self.assertEqual(response.status_code, 400)
        self.assertIn('name', response.json()['errors'])

    def test_label_cannot_be_assigned_to_another_users_session(self):
        other_label = Label.objects.create(owner=self.other_user, name='Other')
        response = self.client.post(reverse('timetrack:session_create'), {
            'description': 'A session', 'occurred_on': timezone.localdate().isoformat(),
            'duration_minutes': '30', 'labels': [str(other_label.pk)], 'action': 'save_manual',
        })
        self.assertEqual(response.status_code, 200)
        self.assertIn('labels', response.context['form'].errors)
        self.assertFalse(TimeEntry.objects.filter(user=self.user).exists())


class SessionTests(TimeTrackTestCase):
    def test_same_common_label_can_be_assigned_to_a_card_and_time_entry(self):
        board = Board.objects.create(name='Music project', user=self.other_user)
        board.members.add(self.user)
        board_list = BoardList.objects.create(board=board, name='Songs')
        label = Label.objects.create(owner=self.other_user, name='Guitarra')
        BoardLabel.objects.create(board=board, label=label, color='#0079BF')
        card = Card.objects.create(board_list=board_list, title='Learning to Live')
        card.labels.add(label)

        response = self.client.get(reverse('timetrack:session_create'))
        self.assertContains(response, 'Guitarra')
        response = self.client.post(reverse('timetrack:session_create'), {
            'description': 'Prática de guitarra', 'notes': '',
            'occurred_on': timezone.localdate().isoformat(), 'duration_minutes': '45',
            'labels': [str(label.pk)], 'action': 'save_manual',
        })

        self.assertEqual(response.status_code, 302)
        entry = TimeEntry.objects.get(user=self.user)
        self.assertIn(label, card.labels.all())
        self.assertIn(label, entry.labels.all())

    def test_date_inputs_render_html_date_format(self):
        expected_date = timezone.localdate().isoformat()
        session_response = self.client.get(reverse('timetrack:session_create'))
        record_response = self.client.get(reverse('timetrack:record_create'))
        self.assertContains(session_response, f'value="{expected_date}"')
        self.assertContains(record_response, f'value="{expected_date}"')

    def test_new_session_renders_quick_label_modal_and_script(self):
        response = self.client.get(reverse('timetrack:session_create'))
        self.assertContains(response, 'data-open-label-dialog')
        self.assertContains(response, 'id="id_labels"')
        self.assertContains(response, 'timetrack/session-labels.js')

    def test_manual_session_saves_duration_and_reusable_labels(self):
        first_label = Label.objects.create(owner=self.user, name='Health')
        second_label = Label.objects.create(owner=self.user, name='Walking')
        occurred_on = timezone.localdate() - timedelta(days=2)
        response = self.client.post(reverse('timetrack:session_create'), {
            'description': 'Morning walk', 'notes': 'A short route', 'occurred_on': occurred_on.isoformat(),
            'duration_minutes': '45.500', 'labels': [str(first_label.pk), str(second_label.pk)], 'action': 'save_manual',
        })
        self.assertRedirects(response, reverse('timetrack:week_current'))
        entry = TimeEntry.objects.get(user=self.user)
        self.assertEqual(entry.duration_seconds, 2730)
        self.assertEqual(entry.status, TimeEntry.Status.COMPLETED)
        self.assertEqual(entry.occurred_on, occurred_on)
        self.assertEqual(set(entry.labels.all()), {first_label, second_label})

    def test_manual_duration_is_required_and_positive(self):
        response = self.client.post(reverse('timetrack:session_create'), {
            'description': 'No time', 'occurred_on': timezone.localdate().isoformat(), 'action': 'save_manual',
        })
        self.assertEqual(response.status_code, 200)
        self.assertIn('duration_minutes', response.context['form'].errors)
        self.assertFalse(TimeEntry.objects.exists())

    def test_edit_previous_session_updates_description_date_duration_notes_and_labels(self):
        old_label = Label.objects.create(owner=self.user, name='Old')
        new_label = Label.objects.create(owner=self.user, name='New')
        entry = TimeEntry.objects.create(
            user=self.user, description='Before', notes='', occurred_on=timezone.localdate(), duration_seconds=120,
        )
        entry.labels.add(old_label)
        new_date = timezone.localdate() - timedelta(days=1)
        response = self.client.post(reverse('timetrack:session_update', args=[entry.pk]), {
            'description': 'After', 'notes': 'Updated notes', 'occurred_on': new_date.isoformat(),
            'duration_minutes': '12.250', 'labels': [str(new_label.pk)],
        })
        self.assertRedirects(response, reverse('timetrack:week', args=[new_date.isocalendar().year, new_date.isocalendar().week]))
        entry.refresh_from_db()
        self.assertEqual(entry.description, 'After')
        self.assertEqual(entry.notes, 'Updated notes')
        self.assertEqual(entry.occurred_on, new_date)
        self.assertEqual(entry.duration_seconds, 735)
        self.assertEqual(list(entry.labels.all()), [new_label])

    def test_duplicate_session_modal_prefills_details_but_not_duration(self):
        label = Label.objects.create(owner=self.user, name='Baixo')
        source = TimeEntry.objects.create(
            user=self.user, description='Estudo técnico', notes='Exercícios',
            occurred_on=timezone.localdate() - timedelta(days=2), duration_seconds=5400,
        )
        source.labels.add(label)

        response = self.client.get(reverse('timetrack:session_duplicate', args=[source.pk]))

        self.assertEqual(response.status_code, 200)
        form = response.context['form']
        self.assertEqual(form['description'].value(), source.description)
        self.assertEqual(form['notes'].value(), source.notes)
        self.assertEqual(form['occurred_on'].value(), timezone.localdate())
        self.assertEqual(form['labels'].value(), [label.pk])
        self.assertIsNone(form['duration_minutes'].value())

    def test_duplicate_session_post_creates_a_new_owned_session(self):
        label = Label.objects.create(owner=self.user, name='Baixo')
        source = TimeEntry.objects.create(
            user=self.user, description='Estudo técnico', notes='Exercícios',
            occurred_on=timezone.localdate() - timedelta(days=2), duration_seconds=5400,
        )
        source.labels.add(label)

        response = self.client.post(reverse('timetrack:session_duplicate', args=[source.pk]), {
            'description': source.description, 'notes': source.notes,
            'occurred_on': timezone.localdate().isoformat(), 'duration_minutes': '30',
            'labels': [str(label.pk)],
        })

        self.assertEqual(response.status_code, 201)
        duplicate = TimeEntry.objects.get(pk=response.json()['id'])
        self.assertNotEqual(duplicate.pk, source.pk)
        self.assertEqual(duplicate.description, source.description)
        self.assertEqual(duplicate.duration_seconds, 1800)
        self.assertEqual(list(duplicate.labels.all()), [label])

    def test_edit_session_modal_updates_existing_session(self):
        entry = TimeEntry.objects.create(
            user=self.user, description='Prática inicial', notes='',
            occurred_on=timezone.localdate(), duration_seconds=600,
        )

        get_response = self.client.get(reverse('timetrack:session_edit_modal', args=[entry.pk]))
        self.assertEqual(get_response.status_code, 200)
        self.assertEqual(get_response.context['form']['description'].value(), 'Prática inicial')
        self.assertContains(get_response, 'Excluir sessão')
        self.assertContains(get_response, reverse('timetrack:session_delete_modal', args=[entry.pk]))

        response = self.client.post(reverse('timetrack:session_edit_modal', args=[entry.pk]), {
            'description': 'Prática revisada', 'notes': '',
            'occurred_on': timezone.localdate().isoformat(), 'duration_minutes': '25',
        })

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()['saved'])
        entry.refresh_from_db()
        self.assertEqual(entry.description, 'Prática revisada')
        self.assertEqual(entry.duration_seconds, 1500)

    def test_session_edit_modal_delete_removes_only_owned_session(self):
        entry = TimeEntry.objects.create(
            user=self.user, description='Remove this session', occurred_on=timezone.localdate(), duration_seconds=60,
        )
        private_entry = TimeEntry.objects.create(
            user=self.other_user, description='Keep this session', occurred_on=timezone.localdate(), duration_seconds=60,
        )

        response = self.client.post(reverse('timetrack:session_delete_modal', args=[entry.pk]))
        private_response = self.client.post(reverse('timetrack:session_delete_modal', args=[private_entry.pk]))

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()['deleted'])
        self.assertFalse(TimeEntry.objects.filter(pk=entry.pk).exists())
        self.assertEqual(private_response.status_code, 404)
        self.assertTrue(TimeEntry.objects.filter(pk=private_entry.pk).exists())

    def test_quick_create_modal_creates_session_without_leaving_week(self):
        modal_url = reverse('timetrack:session_quick_create')
        get_response = self.client.get(modal_url)
        self.assertEqual(get_response.status_code, 200)
        self.assertEqual(get_response.context['form']['occurred_on'].value(), timezone.localdate())

        response = self.client.post(modal_url, {
            'description': 'Prática de baixo', 'notes': '',
            'occurred_on': timezone.localdate().isoformat(), 'duration_minutes': '90',
        })

        self.assertEqual(response.status_code, 201)
        entry = TimeEntry.objects.get(pk=response.json()['id'], user=self.user)
        self.assertEqual(entry.description, 'Prática de baixo')
        self.assertEqual(entry.duration_seconds, 5400)

    def test_week_add_session_control_is_an_icon_button_for_the_modal(self):
        response = self.client.get(reverse('timetrack:week_current'))
        self.assertContains(response, 'fa-plus')
        self.assertContains(response, 'data-session-modal-url="/tempo/sessoes/rapida/"')

    def test_running_session_can_be_edited_without_changing_timer_duration(self):
        entry = TimeEntry.objects.create(
            user=self.user, description='Running work', occurred_on=timezone.localdate(),
            duration_seconds=45, status=TimeEntry.Status.RUNNING, timer_started_at=timezone.now(),
        )
        response = self.client.get(reverse('timetrack:session_update', args=[entry.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, 'duration_minutes')

        response = self.client.post(reverse('timetrack:session_update', args=[entry.pk]), {
            'description': 'Renamed work', 'notes': 'Still counting', 'occurred_on': timezone.localdate().isoformat(),
        })
        self.assertRedirects(response, reverse('timetrack:week', args=[entry.occurred_on.isocalendar().year, entry.occurred_on.isocalendar().week]))
        entry.refresh_from_db()
        self.assertEqual(entry.description, 'Renamed work')
        self.assertEqual(entry.duration_seconds, 45)
        self.assertEqual(entry.status, TimeEntry.Status.RUNNING)

    def test_week_navigation_shows_only_the_requested_iso_week_in_reverse_chronology(self):
        today = timezone.localdate()
        this_monday = today - timedelta(days=today.isoweekday() - 1)
        older = TimeEntry.objects.create(
            user=self.user, description='Earlier in the week', occurred_on=this_monday, duration_seconds=60,
        )
        newer = TimeEntry.objects.create(
            user=self.user, description='Later in the week', occurred_on=this_monday + timedelta(days=1), duration_seconds=60,
        )
        other_week = TimeEntry.objects.create(
            user=self.user, description='Outside the week', occurred_on=this_monday - timedelta(days=1), duration_seconds=60,
        )
        iso = this_monday.isocalendar()
        response = self.client.get(reverse('timetrack:week', args=[iso.year, iso.week]))
        self.assertEqual(response.status_code, 200)
        rows = response.context['entries']
        self.assertEqual([row['entry'] for row in rows], [newer, older])
        self.assertNotContains(response, 'Outside the week')

    def test_week_records_section_shows_records_from_the_selected_week(self):
        today = timezone.localdate()
        current_record = Record.objects.create(user=self.user, content='This week discovery', occurred_on=today)
        old_record = Record.objects.create(
            user=self.user, content='Earlier discovery', occurred_on=today - timedelta(days=14),
        )

        response = self.client.get(reverse('timetrack:week_current'))

        self.assertContains(response, 'This week discovery')
        self.assertNotContains(response, 'Earlier discovery')
        self.assertContains(response, reverse('timetrack:record_modal_create'))
        self.assertEqual(list(response.context['records']), [current_record])

    def test_week_session_actions_use_edit_and_duplicate_icons(self):
        entry = TimeEntry.objects.create(
            user=self.user, description='Prática', occurred_on=timezone.localdate(), duration_seconds=60,
        )

        response = self.client.get(reverse('timetrack:week_current'))

        self.assertContains(response, 'fa-pen-to-square')
        self.assertContains(response, 'fa-copy')
        self.assertContains(response, 'fa-file-lines action-icon')
        self.assertContains(response, timezone.localdate().strftime('%d/%m'))
        self.assertContains(response, reverse('timetrack:session_modal_detail', args=[entry.pk]))
        self.assertContains(response, reverse('timetrack:session_edit_modal', args=[entry.pk]))
        self.assertContains(response, 'data-session-modal-title="Duplicar sessão"')
        self.assertContains(response, reverse('timetrack:session_duplicate', args=[entry.pk]))

    def test_session_detail_modal_shows_details_and_is_user_scoped(self):
        entry = TimeEntry.objects.create(
            user=self.user, description='Focused practice', notes='Warm-up notes',
            occurred_on=timezone.localdate(), duration_seconds=3660,
        )
        private_entry = TimeEntry.objects.create(
            user=self.other_user, description='Private practice', occurred_on=timezone.localdate(), duration_seconds=60,
        )

        response = self.client.get(reverse('timetrack:session_modal_detail', args=[entry.pk]))
        private_response = self.client.get(reverse('timetrack:session_modal_detail', args=[private_entry.pk]))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Focused practice')
        self.assertContains(response, 'Warm-up notes')
        self.assertContains(response, '1h 01m')
        self.assertEqual(private_response.status_code, 404)

    def test_week_navigation_and_label_management_use_accessible_icons(self):
        response = self.client.get(reverse('timetrack:week_current'))
        self.assertContains(response, 'fa-chevron-left')
        self.assertContains(response, 'fa-calendar')
        self.assertContains(response, 'fa-chevron-right')
        self.assertContains(response, 'fa-tags')
        self.assertContains(response, 'aria-label="Gerenciar etiquetas"')

    def test_label_summaries_can_overlap_but_week_total_counts_session_once(self):
        first_label = Label.objects.create(owner=self.user, name='A')
        second_label = Label.objects.create(owner=self.user, name='B')
        entry = TimeEntry.objects.create(
            user=self.user, description='Overlapping labels', occurred_on=timezone.localdate(), duration_seconds=3600,
        )
        entry.labels.add(first_label, second_label)

        response = self.client.get(reverse('timetrack:week_current'))
        self.assertEqual(response.context['total_seconds'], 3600)
        self.assertEqual(sum(item['seconds'] for item in response.context['label_totals']), 7200)

    def test_label_summary_displays_decimal_hours_as_hours_and_minutes(self):
        label = Label.objects.create(owner=self.user, name='Baixo')
        entry = TimeEntry.objects.create(
            user=self.user, description='Estudo musical', occurred_on=timezone.localdate(), duration_seconds=5400,
        )
        entry.labels.add(label)

        response = self.client.get(reverse('timetrack:week_current'))

        self.assertEqual(response.context['label_totals'][0]['duration_label'], '1h 30m')
        self.assertContains(response, '1h 30m')

    def test_start_pause_resume_finish_excludes_paused_time(self):
        started = timezone.now()
        entry = TimeEntry(user=self.user, description='Timer session', occurred_on=timezone.localdate())
        with patch('timetrack.services.timezone.now', return_value=started):
            TimeEntryService.start_timer(entry, self.user)
        self.assertEqual(entry.status, TimeEntry.Status.RUNNING)

        with patch('timetrack.services.timezone.now', return_value=started + timedelta(seconds=75)):
            entry = TimeEntryService.change_timer_state(entry.pk, self.user, 'pause')
        self.assertEqual(entry.duration_seconds, 75)
        self.assertEqual(entry.status, TimeEntry.Status.PAUSED)

        resumed = started + timedelta(hours=2)
        with patch('timetrack.services.timezone.now', return_value=resumed):
            entry = TimeEntryService.change_timer_state(entry.pk, self.user, 'resume')
        with patch('timetrack.services.timezone.now', return_value=resumed + timedelta(seconds=30)):
            entry = TimeEntryService.change_timer_state(entry.pk, self.user, 'finish')
        self.assertEqual(entry.duration_seconds, 105)
        self.assertEqual(entry.status, TimeEntry.Status.COMPLETED)
        self.assertIsNone(entry.timer_started_at)

    def test_only_one_timer_can_run_for_a_user(self):
        now = timezone.now()
        first = TimeEntry(user=self.user, description='First', occurred_on=timezone.localdate())
        second = TimeEntry(user=self.user, description='Second', occurred_on=timezone.localdate())
        with patch('timetrack.services.timezone.now', return_value=now):
            TimeEntryService.start_timer(first, self.user)
            with self.assertRaises(ActiveTimerExists):
                TimeEntryService.start_timer(second, self.user)
        self.assertEqual(TimeEntry.objects.filter(user=self.user, status=TimeEntry.Status.RUNNING).count(), 1)

    def test_timer_form_starts_and_timer_endpoints_pause_resume_and_finish(self):
        response = self.client.post(reverse('timetrack:session_create'), {
            'description': 'HTTP timer', 'notes': '', 'occurred_on': timezone.localdate().isoformat(),
            'action': 'start_timer',
        })
        self.assertRedirects(response, reverse('timetrack:week_current'))
        entry = TimeEntry.objects.get(user=self.user)
        self.assertEqual(entry.status, TimeEntry.Status.RUNNING)

        response = self.client.post(reverse('timetrack:timer_action', args=[entry.pk, 'pausar']))
        self.assertEqual(response.status_code, 302)
        entry.refresh_from_db()
        self.assertEqual(entry.status, TimeEntry.Status.PAUSED)

        response = self.client.post(reverse('timetrack:timer_action', args=[entry.pk, 'retomar']))
        self.assertEqual(response.status_code, 302)
        entry.refresh_from_db()
        self.assertEqual(entry.status, TimeEntry.Status.RUNNING)

        response = self.client.post(reverse('timetrack:timer_action', args=[entry.pk, 'finalizar']))
        self.assertEqual(response.status_code, 302)
        entry.refresh_from_db()
        self.assertEqual(entry.status, TimeEntry.Status.COMPLETED)
        self.assertIsNone(entry.timer_started_at)

    def test_timer_actions_are_post_only_and_user_scoped(self):
        other_entry = TimeEntry.objects.create(
            user=self.other_user, description='Other timer', occurred_on=timezone.localdate(),
            status=TimeEntry.Status.RUNNING, timer_started_at=timezone.now(),
        )
        self.assertEqual(self.client.get(reverse('timetrack:timer_action', args=[other_entry.pk, 'pausar'])).status_code, 405)
        self.assertEqual(self.client.post(reverse('timetrack:timer_action', args=[other_entry.pk, 'pausar'])).status_code, 404)


class RecordTests(TimeTrackTestCase):
    def test_record_modal_create_saves_without_leaving_week(self):
        occurred_on = timezone.localdate() - timedelta(days=1)
        response = self.client.post(reverse('timetrack:record_modal_create'), {
            'content': 'Quick modal reflection.', 'occurred_on': occurred_on.isoformat(),
        })

        self.assertEqual(response.status_code, 201)
        record = Record.objects.get(pk=response.json()['id'], user=self.user)
        self.assertEqual(record.content, 'Quick modal reflection.')
        self.assertEqual(record.occurred_on, occurred_on)

    def test_record_crud_has_event_date_and_automatic_creation_time(self):
        occurred_on = timezone.localdate() - timedelta(days=10)
        before = timezone.now()
        response = self.client.post(reverse('timetrack:record_create'), {
            'content': 'A discovery worth remembering.', 'occurred_on': occurred_on.isoformat(),
        })
        self.assertRedirects(response, reverse('timetrack:record_list'))
        record = Record.objects.get(user=self.user)
        self.assertEqual(record.occurred_on, occurred_on)
        self.assertGreaterEqual(record.created_at, before)
        self.assertContains(self.client.get(reverse('timetrack:record_list')), 'A discovery worth remembering.')

        response = self.client.post(reverse('timetrack:record_update', args=[record.pk]), {
            'content': 'Updated reflection.', 'occurred_on': timezone.localdate().isoformat(),
        })
        self.assertRedirects(response, reverse('timetrack:record_list'))
        record.refresh_from_db()
        self.assertEqual(record.content, 'Updated reflection.')

        response = self.client.post(reverse('timetrack:record_delete', args=[record.pk]))
        self.assertRedirects(response, reverse('timetrack:record_list'))
        self.assertFalse(Record.objects.filter(pk=record.pk).exists())
