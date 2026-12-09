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
def test_o_que_toda_a_janela_principal_usa_roda_todas_as_telas_dela(arquivo):
    telas = {n for n in nomes(f"clicker_bot/ui/{arquivo}") if n.startswith("test_tela")}
    assert {"test_tela.py", "test_tela_particoes.py", "test_tela_historico.py"} <= telas
    assert not any(n.startswith(("test_tela_editor", "test_tela_marcar")) for n in telas)


@pytest.mark.parametrize("arquivo", ["editor_quadro.js", "editor_variaveis.js"])
def test_um_pedaco_do_editor_roda_todas_as_telas_do_editor(arquivo):
    telas = {n for n in nomes(f"clicker_bot/ui/{arquivo}") if n.startswith("test_tela")}
    assert {"test_tela_editor.py", "test_tela_editor_variaveis.py", "test_tela_editor_selecao.py"} <= telas
    assert all(n.startswith("test_tela_editor") for n in telas)


@pytest.mark.parametrize("arquivo", ["base.js", "aparencia.js", "tokens.css"])
def test_o_que_as_tres_janelas_usam_roda_todas_as_telas(arquivo):
    telas = {n for n in nomes(f"clicker_bot/ui/{arquivo}") if n.startswith("test_tela")}
    assert {"test_tela.py", "test_tela_editor.py", "test_tela_marcar.py"} <= telas


def test_teste_mudado_roda_e_o_apagado_nao():
    assert nomes("tests/test_listar.py", "tests/test_apagado.py") == {"test_listar.py"}


@pytest.mark.parametrize("arquivo", ["tests/conftest.py", "requirements.txt", ".githooks/pre-commit"])
def test_o_que_afeta_tudo_roda_a_suite_inteira(arquivo):
    assert nomes("CLAUDE.md", arquivo) == {"tests"}
