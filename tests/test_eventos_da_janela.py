"""Quais eventos do App mexem na janela principal. Importar o __main__ abriria o app: só a função `mostrar` é tirada dele."""

import ast
from pathlib import Path
from unittest.mock import MagicMock

import pytest

import clicker_bot

FONTE = Path(clicker_bot.__file__).parent / "__main__.py"
MOSTRAR = next(n for n in ast.parse(FONTE.read_text(encoding="utf-8")).body if isinstance(n, ast.FunctionDef) and n.name == "mostrar")


def mostrar(evento, dados, visivel=True):
    """Roda o `mostrar` e devolve o que ele usou: abrir, bipe, notificar, user32 e janela."""
    usados = MagicMock()
    usados.user32.IsWindowVisible.return_value = visivel
    nomes = {n: getattr(usados, n) for n in ("abrir", "bipe", "notificar", "user32", "janela", "alca", "json")}
    nomes |= {"editor": None, "SW_MINIMIZE": 6, "SW_SHOWMINNOACTIVE": 7}
    exec(compile(ast.Module([MOSTRAR], []), str(FONTE), "exec"), nomes)
    nomes["mostrar"](evento, dados)
    return usados


@pytest.mark.parametrize("visivel", [True, False])
@pytest.mark.parametrize("dados", [None, {"x": 1}, "texto"])
@pytest.mark.parametrize("evento", ["modelos", "evento_que_ainda_nao_existe"])
def test_evento_que_nao_e_da_janela_so_vai_para_a_pagina(evento, dados, visivel):
    usados = mostrar(evento, dados, visivel)
    usados.janela.run_js.assert_called_once()
    for nome in ("abrir", "bipe", "notificar"):
        getattr(usados, nome).assert_not_called()
    usados.user32.ShowWindow.assert_not_called()


@pytest.mark.parametrize("evento, dados", [("fim", {"nomear": True}), ("fim", {}), ("aviso", "Algo deu errado."), ("ponto", {"nome": "f", "gravacao": 1, "total": 2})])
def test_fim_aviso_e_ponto_trazem_a_janela_visivel(evento, dados):
    usados = mostrar(evento, dados)
    usados.abrir.assert_called_once()
    usados.janela.run_js.assert_called_once()


def test_com_a_janela_escondida_o_aviso_vira_notificacao_e_a_gravacao_a_nomear_a_traz():
    usados = mostrar("aviso", "Algo deu errado.", visivel=False)
    usados.notificar.assert_called_once_with("Algo deu errado.")
    usados.abrir.assert_not_called()
    mostrar("fim", {"nomear": True}, visivel=False).abrir.assert_called_once()
