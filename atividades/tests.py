from datetime import date

from django.contrib.auth.models import User
from django.test import TestCase
from django.utils import timezone
from django.urls import reverse

from atividades.models import Area, Atividade, Pessoa, Plataforma, SubArea


class AtividadeSemelhanteTests(TestCase):
    def setUp(self):
        self.usuario = User.objects.create_user(username='usuario')
        self.outro_usuario = User.objects.create_user(username='outro')
        self.client.force_login(self.usuario)
        self.original = Atividade.objects.create(
            usuario=self.usuario,
            data=date(2024, 1, 15),
            area=Area.objects.create(nome='Estudo', usuario=self.usuario),
            subarea=SubArea.objects.create(nome='Python', usuario=self.usuario),
            plataforma=Plataforma.objects.create(nome='Livro', usuario=self.usuario),
            pessoa=Pessoa.objects.create(nome='Eu', usuario=self.usuario),
            descricao='Estudar Django',
            detalhamento='<p>Continuar o curso</p>',
            tempo=45,
        )
        self.url = reverse('cadastrar_atividade_semelhante', args=[self.original.pk])
        self.dados = {
            'data': '2024-01-15',
            'area': self.original.area_id,
            'subarea': self.original.subarea_id,
            'plataforma': self.original.plataforma_id,
            'pessoa': self.original.pessoa_id,
            'descricao': self.original.descricao,
            'detalhamento': self.original.detalhamento,
            'tempo': 20,
        }

    def test_abre_formulario_preenchido_com_tempo_vazio(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers['X-Frame-Options'], 'DENY')
        form = response.context['form_atividade']
        for campo in ('area', 'subarea', 'plataforma', 'pessoa', 'descricao', 'detalhamento'):
            self.assertEqual(form.initial[campo], getattr(self.original, campo))
        self.assertEqual(form.initial['data'], timezone.localdate())
        self.assertIsNone(form['tempo'].value())
        self.assertContains(response, f'value="{timezone.localdate().isoformat()}"')
        self.assertNotContains(response, 'id="cronometro"')
        self.assertNotContains(response, '<iframe')
        self.assertContains(response, 'id="form-atividade-semelhante"')
        self.assertEqual(Atividade.objects.count(), 1)

    def test_salva_nova_atividade_sem_alterar_original(self):
        response = self.client.post(self.url, self.dados)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {'salva': True})
        self.assertEqual(response.headers['X-Frame-Options'], 'DENY')
        self.assertEqual(Atividade.objects.count(), 2)
        nova = Atividade.objects.exclude(pk=self.original.pk).get()
        self.assertEqual(nova.usuario, self.usuario)
        self.assertEqual(nova.tempo, 20)
        self.assertEqual(nova.detalhamento, self.original.detalhamento)
        self.original.refresh_from_db()
        self.assertEqual(self.original.tempo, 45)

    def test_tempo_obrigatorio_mantem_formulario_no_modal(self):
        self.dados['tempo'] = ''
        response = self.client.post(self.url, self.dados)
        self.assertIn('tempo', response.context['form_atividade'].errors)
        self.assertEqual(response.headers['X-Frame-Options'], 'DENY')
        self.assertEqual(response.context['form_atividade']['descricao'].value(), self.original.descricao)
        self.assertEqual(Atividade.objects.count(), 1)

    def test_nao_permite_copiar_atividade_de_outro_usuario(self):
        self.client.force_login(self.outro_usuario)
        self.assertEqual(self.client.get(self.url).status_code, 404)
        self.assertEqual(self.client.post(self.url, self.dados).status_code, 404)
        self.assertEqual(Atividade.objects.count(), 1)

    def test_exige_login(self):
        self.client.logout()
        self.assertEqual(self.client.get(self.url).status_code, 302)
