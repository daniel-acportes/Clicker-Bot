r"""Salva em capturas/ prints das telas principais, no escuro e no claro, com dados fictícios.
Fora da suíte; rode com: .venv\Scripts\python -m pytest -q -n 4 tests/capturas.py"""

from pathlib import Path

import pytest

PASTA = Path(__file__).parent.parent / "capturas"
GRAVACAO, FLUXOS = "#lista .selecionar", "#botao-fluxos"
PARTICIONADA = "#lista .particao .selecionar"

# Nome do print e os passos que levam até a tela: clique (seletor) ou digitação ((seletor, texto)).
TELAS = {
    "gravacoes": [GRAVACAO],
    "menu": [GRAVACAO, "#lista .engrenagem"],
    "editar": [GRAVACAO, "#lista .engrenagem", "[data-acao=editar]"],
    "editar-busca": [GRAVACAO, "#lista .engrenagem", "[data-acao=editar]", ("#editar input[type=search]", "casa"), "#editar .ic"],
    "editar-fluxo": [FLUXOS, "#lista-fluxos .selecionar", "#lista-fluxos .engrenagem", "[data-acao=editar]"],
    "excluir": [GRAVACAO, "#lista .engrenagem", "[data-acao=excluir]"],
    "executar": [GRAVACAO, "#executar"],
    "temas": ["#abrir-temas"],
    "atalhos": ["#abrir-atalhos"],
    "fluxos": [FLUXOS, "#lista-fluxos .selecionar"],
    "novo-fluxo": [FLUXOS, "#novo-fluxo", ".opcao", ".opcao", "#itens-fluxo .ajustar"],
    "novo-fluxo-busca": [FLUXOS, "#novo-fluxo", ".opcao", ("#fluxo input[type=search][name=busca-salvas]", "rel"), "#fluxo legend:has-text('Gravações do fluxo')"],
    "novo-fluxo-particao-filtro": [FLUXOS, "#novo-fluxo", ".opcao", ("#fluxo select[name=filtro-salvas]", "select", "Trabalho"), "#fluxo legend:has-text('Gravações do fluxo')"],
    "novo-fluxo-particao-sem-resultado": [FLUXOS, "#novo-fluxo", ("#fluxo select[name=filtro-salvas]", "select", "Casa"), ("#fluxo input[type=search][name=busca-salvas]", "zzz"), "#fluxo legend:has-text('Gravações do fluxo')"],
    # com partições (ver `particionar`): uma gravação sem partição, Trabalho, Casa e Estudos vazia
    "particoes": [GRAVACAO],
    "particoes-trilha": ["#aba-gravacoes .trilha button:has-text('Casa')"],
    "particoes-fluxos": [FLUXOS],
    "editar-particao": [PARTICIONADA, "#lista .particao .engrenagem", "[data-acao=editar]"],
    "editar-particao-nova": [PARTICIONADA, "#lista .particao .engrenagem", "[data-acao=editar]", ("#editar select", "select", " nova"), ("#editar .nova-particao", "Estudos 2")],
    "editar-fluxo-particao": [FLUXOS, "#lista-fluxos .particao .selecionar", "#lista-fluxos .particao .engrenagem", "[data-acao=editar]"],
    "renomear-particao": ["#lista .particao:not(.vazia) .renomear-particao"],
    "excluir-particao": ["#lista .particao.vazia .excluir-particao"],
}
COM_PARTICOES = {t for t in TELAS if "particao" in t or "particoes" in t}
ESTREITAS = {"particoes-trilha": {"width": 560, "height": 720}}  # a trilha estoura e ganha as setas


def particionar(app, tela):
    """Gravações: Backup sem partição, duas em Trabalho, uma em Casa e Estudos vazia. Fluxos: um em Rotinas e Mensais vazia."""
    app.renomear("Abrir planilha", "Abrir planilha", None, "Trabalho")
    app.renomear("Relatório", "Relatório", None, "Trabalho")
    app.renomear("Baixar notas", "Baixar notas", None, "Casa")
    app.renomear("Backup", "Backup", None, "Estudos")
    app.renomear("Backup", "Backup", None, None)
    extras = ["Planejamento trimestral", "Contas a pagar", "Revisão semanal"] if tela == "particoes-trilha" else []
    for i, nome in enumerate(extras):
        app.renomear("Backup", "Backup", None, nome)
        app.renomear("Backup", "Backup", None, None)
    app.salvar_fluxo("Fechamento do dia", [{"nome": "Abrir planilha", "velocidade": 1, "ciclos": 1}, {"nome": "Relatório", "velocidade": 1, "ciclos": 1}], "Fechamento do dia", None, "Rotinas")
    app.salvar_fluxo("Abertura", [{"nome": "Abrir planilha", "velocidade": 1, "ciclos": 1}], None, None, None)
    app.salvar_fluxo("Temporário", [{"nome": "Abrir planilha", "velocidade": 1, "ciclos": 1}], None, None, "Mensais")
    app.excluir_fluxo("Temporário")


@pytest.mark.parametrize("modo", ["dark", "light"])
@pytest.mark.parametrize("tela", TELAS)
def test_captura(abrir_parado, criar, criar_fluxo, app, tela, modo):
    for nome in ("Abrir planilha", "Baixar notas", "Relatório", *(["Backup"] if tela in COM_PARTICOES else [])):
        criar(nome)
    criar_fluxo("Fechamento do dia", ["Abrir planilha", "Relatório"])
    if tela in COM_PARTICOES:
        particionar(app, tela)
    pagina = abrir_parado(color_scheme=modo, viewport=ESTREITAS.get(tela, {"width": 1000, "height": 720}))
    for passo in TELAS[tela]:
        if isinstance(passo, tuple) and len(passo) == 3:  # (seletor, "select", valor): escolhe a opção
            pagina.locator(passo[0]).select_option(passo[2])
        elif isinstance(passo, tuple):  # (seletor, texto): digita no campo
            pagina.locator(passo[0]).fill(passo[1])
        else:
            pagina.locator(passo).first.click()
    pagina.wait_for_timeout(200)  # a grade de ícones chega do App um instante depois
    pagina.screenshot(path=PASTA / f"{tela}-{'escuro' if modo == 'dark' else 'claro'}.png", animations="disabled")
