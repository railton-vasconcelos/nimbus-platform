"""Testes unitários para format_person_name."""

from django.test import TestCase
from accounts.services import format_person_name


class FormatPersonNameTest(TestCase):
    """Testa sanitização e padronização de nomes."""

    def test_trim_e_title_case_com_acentos(self):
        self.assertEqual(
            format_person_name('  joÃO DA siLva  '),
            'João da Silva'
        )

    def test_conectivos_minusculos(self):
        self.assertEqual(
            format_person_name('MARIA DE LOURDES'),
            'Maria de Lourdes'
        )

    def test_conjuncao_e_minuscula(self):
        self.assertEqual(
            format_person_name('ana clara e souza'),
            'Ana Clara e Souza'
        )

    def test_espacos_multiplos_colapsados(self):
        self.assertEqual(
            format_person_name('carlos    eduardo'),
            'Carlos Eduardo'
        )

    def test_string_vazia(self):
        self.assertEqual(format_person_name(''), '')

    def test_primeira_palavra_nunca_e_conectivo(self):
        # Mesmo "de" como primeira palavra deve ficar Title Case
        self.assertEqual(
            format_person_name('de souza'),
            'De Souza'
        )

    def test_todos_conectivos(self):
        self.assertEqual(
            format_person_name('JOSE DAS DORES DOS SANTOS'),
            'José das Dores dos Santos'
        )
