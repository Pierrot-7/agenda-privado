from datetime import date, time

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import Evento, Turma

User = get_user_model()

MSG_SALVO = "Alterações salvas com sucesso!"
MSG_SEM_MUDANCA = "Nenhuma alteração foi feita."
MSG_SEM_TURMA = "Selecione uma turma para cadastrar uma avaliação."
MSG_HORARIO = "O horário de término deve ser posterior ao início."
MSG_DUPLICADO = (
    "Já existe um compromisso ou avaliação cadastrado com essas mesmas informações."
)


class BaseEdicaoTestCase(TestCase):
    """Dados e utilitários compartilhados pelos testes de edição de eventos."""

    @classmethod
    def setUpTestData(cls):
        cls.usuario = User.objects.create_user(
            username="professor@ifrn.edu.br",
            email="professor@ifrn.edu.br",
            password="senha-segura-123",
        )
        cls.turma = Turma.objects.create(
            nome="INFO 4V",
            disciplina="Projeto de Desenvolvimento de Software",
            periodo="2026.1",
        )
        cls.outra_turma = Turma.objects.create(
            nome="INFO 2M",
            disciplina="Banco de Dados",
            periodo="2026.1",
        )

    def setUp(self):
        self.client.force_login(self.usuario)
        self.compromisso = Evento.objects.create(
            titulo="Reunião pedagógica",
            tipo="compromisso",
            data=date(2026, 12, 17),
            horario_inicio=time(8, 0),
            horario_fim=time(9, 30),
        )
        self.prova = Evento.objects.create(
            titulo="Prova de Banco de Dados",
            tipo="prova",
            data=date(2026, 12, 18),
            horario_inicio=time(10, 0),
            horario_fim=time(12, 0),
            turma=self.turma,
            local="Laboratório 3",
        )

    def url_editar(self, evento):
        return reverse("agenda:editar_evento", args=[evento.pk])

    def dados(self, evento, **alteracoes):
        """O que o formulário enviaria para o evento, já com as alterações."""
        dados = {
            "titulo": evento.titulo,
            "tipo": evento.tipo,
            "data": evento.data.isoformat(),
            "horario_inicio": evento.horario_inicio.strftime("%H:%M"),
            "horario_fim": evento.horario_fim.strftime("%H:%M"),
            "turma": evento.turma_id or "",
            "local": evento.local,
            "descricao": evento.descricao,
        }
        dados.update(alteracoes)
        return dados


class AcessoEdicaoTests(BaseEdicaoTestCase):
    def test_visitante_anonimo_e_enviado_para_o_login(self):
        self.client.logout()
        url = self.url_editar(self.compromisso)

        resposta = self.client.get(url)

        self.assertRedirects(
            resposta,
            f"{reverse('login')}?next={url}",
            fetch_redirect_response=False,
        )

    def test_visitante_anonimo_nao_consegue_alterar_dados(self):
        self.client.logout()

        self.client.post(
            self.url_editar(self.compromisso),
            self.dados(self.compromisso, titulo="Alterado sem login"),
        )

        self.compromisso.refresh_from_db()
        self.assertEqual(self.compromisso.titulo, "Reunião pedagógica")

    def test_evento_inexistente_retorna_404(self):
        resposta = self.client.get(reverse("agenda:editar_evento", args=[99999]))

        self.assertEqual(resposta.status_code, 404)


class FormularioDeEdicaoTests(BaseEdicaoTestCase):
    def test_formulario_vem_preenchido_com_os_dados_do_evento(self):
        resposta = self.client.get(self.url_editar(self.prova))

        self.assertEqual(resposta.status_code, 200)
        self.assertTemplateUsed(resposta, "agenda/evento_form.html")
        self.assertContains(resposta, 'value="Prova de Banco de Dados"')
        self.assertContains(resposta, 'value="Laboratório 3"')

    def test_data_e_horarios_usam_o_formato_aceito_pelos_campos_html(self):
        # <input type="date"> só mostra o valor em AAAA-MM-DD e type="time" em HH:MM.
        # Com o formato padrão do pt-br (dd/mm/aaaa) o campo apareceria vazio.
        resposta = self.client.get(self.url_editar(self.compromisso))

        self.assertContains(resposta, 'value="2026-12-17"')
        self.assertContains(resposta, 'value="08:00"')
        self.assertContains(resposta, 'value="09:30"')
        self.assertNotContains(resposta, 'value="17/12/2026"')

    def test_pagina_indica_que_e_uma_edicao(self):
        resposta = self.client.get(self.url_editar(self.compromisso))

        self.assertContains(resposta, "Editar evento")
        self.assertContains(resposta, "Salvar alterações")
        self.assertNotContains(resposta, "Novo Compromisso")

    def test_cancelar_volta_para_a_lista_do_tipo_do_evento(self):
        resposta = self.client.get(self.url_editar(self.compromisso))
        self.assertContains(
            resposta, f'href="{reverse("agenda:meus_compromissos")}"'
        )

        resposta = self.client.get(self.url_editar(self.prova))
        self.assertContains(resposta, f'href="{reverse("agenda:avaliacoes")}"')

    def test_pagina_de_cadastro_continua_igual(self):
        resposta = self.client.get(reverse("agenda:criar_evento"))

        self.assertContains(resposta, "Novo Compromisso")
        self.assertContains(resposta, "Salvar evento")
        self.assertNotContains(resposta, "Salvar alterações")


class AtualizacaoDeEventosTests(BaseEdicaoTestCase):
    def test_atualiza_compromisso_sem_criar_novo_registro(self):
        total = Evento.objects.count()

        resposta = self.client.post(
            self.url_editar(self.compromisso),
            self.dados(
                self.compromisso,
                titulo="Reunião de planejamento",
                horario_fim="10:00",
                local="Auditório",
                descricao="Pauta do fechamento do semestre.",
            ),
            follow=True,
        )

        self.assertRedirects(resposta, reverse("agenda:meus_compromissos"))
        self.assertContains(resposta, MSG_SALVO)
        self.assertEqual(Evento.objects.count(), total)
        self.compromisso.refresh_from_db()
        self.assertEqual(self.compromisso.titulo, "Reunião de planejamento")
        self.assertEqual(self.compromisso.horario_fim, time(10, 0))
        self.assertEqual(self.compromisso.local, "Auditório")
        self.assertEqual(
            self.compromisso.descricao, "Pauta do fechamento do semestre."
        )

    def test_atualiza_avaliacao_e_volta_para_a_lista_de_avaliacoes(self):
        resposta = self.client.post(
            self.url_editar(self.prova),
            self.dados(
                self.prova,
                data="2026-12-21",
                turma=self.outra_turma.pk,
            ),
            follow=True,
        )

        self.assertRedirects(resposta, reverse("agenda:avaliacoes"))
        self.assertContains(resposta, MSG_SALVO)
        self.prova.refresh_from_db()
        self.assertEqual(self.prova.data, date(2026, 12, 21))
        self.assertEqual(self.prova.turma, self.outra_turma)

    def test_trocar_compromisso_por_avaliacao_move_o_evento_de_lista(self):
        resposta = self.client.post(
            self.url_editar(self.compromisso),
            self.dados(self.compromisso, tipo="prova", turma=self.turma.pk),
            follow=True,
        )

        self.assertRedirects(resposta, reverse("agenda:avaliacoes"))
        self.assertContains(resposta, "Reunião pedagógica")
        resposta = self.client.get(reverse("agenda:meus_compromissos"))
        self.assertNotContains(resposta, "Reunião pedagógica")

    def test_trocar_avaliacao_por_compromisso_move_o_evento_de_lista(self):
        resposta = self.client.post(
            self.url_editar(self.prova),
            self.dados(self.prova, tipo="compromisso", turma=""),
            follow=True,
        )

        self.assertRedirects(resposta, reverse("agenda:meus_compromissos"))
        self.assertContains(resposta, "Prova de Banco de Dados")
        resposta = self.client.get(reverse("agenda:avaliacoes"))
        self.assertNotContains(resposta, "Prova de Banco de Dados")

    def test_salvar_sem_alterar_nada_avisa_e_nao_mexe_no_registro(self):
        resposta = self.client.post(
            self.url_editar(self.compromisso),
            self.dados(self.compromisso),
            follow=True,
        )

        self.assertRedirects(resposta, reverse("agenda:meus_compromissos"))
        self.assertContains(resposta, MSG_SEM_MUDANCA)
        self.assertNotContains(resposta, MSG_SALVO)

    def test_evento_nao_conta_como_duplicata_de_si_mesmo(self):
        # Só a descrição muda; título, tipo, data, início, turma e local ficam
        # iguais, e a checagem de duplicidade precisa ignorar o próprio evento.
        resposta = self.client.post(
            self.url_editar(self.prova),
            self.dados(self.prova, descricao="Conteúdo: modelagem relacional."),
            follow=True,
        )

        self.assertRedirects(resposta, reverse("agenda:avaliacoes"))
        self.assertContains(resposta, MSG_SALVO)


class ValidacaoNaEdicaoTests(BaseEdicaoTestCase):
    def test_avaliacao_exige_turma(self):
        resposta = self.client.post(
            self.url_editar(self.compromisso),
            self.dados(self.compromisso, tipo="prova", turma=""),
        )

        self.assertEqual(resposta.status_code, 200)
        self.assertContains(resposta, MSG_SEM_TURMA)
        self.compromisso.refresh_from_db()
        self.assertEqual(self.compromisso.tipo, "compromisso")

    def test_termino_deve_ser_posterior_ao_inicio(self):
        resposta = self.client.post(
            self.url_editar(self.compromisso),
            self.dados(self.compromisso, horario_fim="08:00"),
        )

        self.assertEqual(resposta.status_code, 200)
        self.assertContains(resposta, MSG_HORARIO)
        self.compromisso.refresh_from_db()
        self.assertEqual(self.compromisso.horario_fim, time(9, 30))

    def test_nao_permite_ficar_igual_a_outro_evento(self):
        Evento.objects.create(
            titulo="Atendimento aos pais",
            tipo="compromisso",
            data=date(2026, 12, 19),
            horario_inicio=time(14, 0),
            horario_fim=time(15, 0),
        )

        resposta = self.client.post(
            self.url_editar(self.compromisso),
            self.dados(
                self.compromisso,
                titulo="atendimento aos pais",
                data="2026-12-19",
                horario_inicio="14:00",
                horario_fim="15:00",
            ),
        )

        self.assertEqual(resposta.status_code, 200)
        self.assertContains(resposta, MSG_DUPLICADO)
        self.compromisso.refresh_from_db()
        self.assertEqual(self.compromisso.titulo, "Reunião pedagógica")

    def test_campos_obrigatorios_continuam_valendo(self):
        resposta = self.client.post(
            self.url_editar(self.compromisso),
            self.dados(self.compromisso, titulo="", data=""),
        )

        self.assertEqual(resposta.status_code, 200)
        self.assertFormError(resposta.context["form"], "titulo", "Este campo é obrigatório.")
        self.assertFormError(resposta.context["form"], "data", "Este campo é obrigatório.")

    def test_cancelar_continua_apontando_para_a_lista_original_apos_erro(self):
        # O formulário já aplicou tipo="prova" na instância em memória quando a
        # validação falha; o "Cancelar" não pode seguir esse valor não salvo.
        resposta = self.client.post(
            self.url_editar(self.compromisso),
            self.dados(self.compromisso, tipo="prova", turma=""),
        )

        self.assertContains(
            resposta, f'href="{reverse("agenda:meus_compromissos")}"'
        )
        self.assertNotContains(resposta, f'href="{reverse("agenda:avaliacoes")}"')


class BotoesDeEdicaoNasListasTests(BaseEdicaoTestCase):
    def test_lista_de_compromissos_tem_link_de_edicao(self):
        resposta = self.client.get(reverse("agenda:meus_compromissos"))

        self.assertContains(resposta, self.url_editar(self.compromisso))
        self.assertContains(resposta, "Editar compromisso")

    def test_lista_de_avaliacoes_tem_link_de_edicao(self):
        resposta = self.client.get(reverse("agenda:avaliacoes"))

        self.assertContains(resposta, self.url_editar(self.prova))
        self.assertContains(resposta, "Editar avaliação")
