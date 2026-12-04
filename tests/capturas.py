r"""Salva em capturas/ prints das telas principais, no escuro e no claro, com dados fictícios.
Fora da suíte; rode com: .venv\Scripts\python -m pytest -q -n 4 tests/capturas.py"""

from pathlib import Path

import pytest

PASTA = Path(__file__).parent.parent / "capturas"
GRAVACAO, FLUXOS = "#lista .selecionar", "#botao-fluxos"

# Nome do print e os cliques que levam até a tela.
TELAS = {
    "gravacoes": [GRAVACAO],
    "menu": [GRAVACAO, "#lista .engrenagem"],
    "renomear": [GRAVACAO, "#lista .engrenagem", "[data-acao=renomear]"],
    "excluir": [GRAVACAO, "#lista .engrenagem", "[data-acao=excluir]"],
    "executar": [GRAVACAO, "#executar"],
    "temas": ["#abrir-temas"],
    "atalhos": ["#abrir-atalhos"],
    "fluxos": [FLUXOS, "#lista-fluxos .selecionar"],
    "novo-fluxo": [FLUXOS, "#novo-fluxo", ".opcao", ".opcao", "#itens-fluxo .ajustar"],
}


@pytest.mark.parametrize("modo", ["dark", "light"])
@pytest.mark.parametrize("tela", TELAS)
def test_captura(abrir_parado, criar, criar_fluxo, tela, modo):
    for nome in ("Abrir planilha", "Baixar notas", "Relatório"):
        criar(nome)
    criar_fluxo("Fechamento do dia", ["Abrir planilha", "Relatório"])
    pagina = abrir_parado(color_scheme=modo, viewport={"width": 1000, "height": 720})
    for seletor in TELAS[tela]:
        pagina.locator(seletor).first.click()
    pagina.screenshot(path=PASTA / f"{tela}-{'escuro' if modo == 'dark' else 'claro'}.png", animations="disabled")
