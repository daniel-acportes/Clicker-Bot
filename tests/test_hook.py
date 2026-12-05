import runpy
from pathlib import Path

import pytest

escolher = runpy.run_path(str(Path(__file__).parent.parent / ".githooks" / "testes.py"))["escolher"]


def nomes(*arquivos):
    return {t.name for t in escolher(arquivos)}


def test_documentos_nao_rodam_nada():
    assert nomes("CLAUDE.md", ".scratch/v3/spec.md") == set()


def test_logica_roda_os_testes_sem_navegador():
    assert "test_executar.py" in nomes("clicker_bot/app.py")
    assert not any(n.startswith("test_tela") for n in nomes("clicker_bot/app.py"))


def test_a_aba_roda_os_testes_de_tela_dela():
    telas = {n for n in nomes("clicker_bot/ui/agendamentos.js") if n.startswith("test_tela")}
    assert telas == {"test_tela_agendamentos.py", "test_tela_agendamentos_aviso.py"}


@pytest.mark.parametrize("arquivo", ["comum.js", "style.css", "index.html"])
def test_o_resto_da_tela_roda_os_testes_gerais(arquivo):
    assert "test_tela.py" in nomes(f"clicker_bot/ui/{arquivo}")


def test_teste_mudado_roda_e_o_apagado_nao():
    assert nomes("tests/test_listar.py", "tests/test_apagado.py") == {"test_listar.py"}


@pytest.mark.parametrize("arquivo", ["tests/conftest.py", "requirements.txt", ".githooks/pre-commit"])
def test_o_que_afeta_tudo_roda_a_suite_inteira(arquivo):
    assert nomes("CLAUDE.md", arquivo) == {"tests"}
