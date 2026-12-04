import json
from types import SimpleNamespace

from clicker_bot import dispositivo as modulo
from conftest import CTRL


def mover(dispositivo, x):
    dispositivo.passar(0.1)
    dispositivo.ao_capturar({"tipo": "movimento", "x": x, "y": 0})


def gravar_clique(app, dispositivo):
    app.gravar()
    mover(dispositivo, 1)
    mover(dispositivo, 2)
    dispositivo.botao("left", True)
    dispositivo.botao("left", False)
    mover(dispositivo, 3)


def etapas_salvas(app, tmp_path):
    assert app.salvar("a") is None
    return json.loads((tmp_path / "gravacoes" / "a.json").read_text(encoding="utf-8"))["etapas"]


def test_grava_o_trajeto_ate_o_clique_e_o_reproduz(app, dispositivo, tmp_path, notificacoes):
    gravar_clique(app, dispositivo)
    dispositivo.tecla(CTRL, True)  # o Ctrl do atalho, com o mouse ainda se mexendo
    mover(dispositivo, 4)
    app.gravar()
    etapas = etapas_salvas(app, tmp_path)
    assert [e["tipo"] for e in etapas] == ["movimento", "movimento", "botao", "botao"]
    assert app.listar()["gravacoes"][0]["etapas"] == 2
    app.salvar_ajustes(1, 1)
    app.executar()
    while notificacoes.get(timeout=2) != ["fim", {}]:
        pass
    assert [e for _, e in dispositivo.enviadas] == etapas


def test_clique_que_abriu_o_app_sai_mesmo_com_movimento_depois(app, dispositivo, tmp_path):
    gravar_clique(app, dispositivo)
    dispositivo.botao("left", True, 900, 900)
    dispositivo.botao("left", False, 900, 900)
    mover(dispositivo, 5)
    app.janela_voltou()
    assert [e["tipo"] for e in etapas_salvas(app, tmp_path)] == ["movimento", "movimento", "botao", "botao"]


def test_so_mexer_o_mouse_nao_e_gravacao(app, dispositivo, notificadas):
    app.gravar()
    mover(dispositivo, 1)
    app.gravar()
    assert notificadas()[-1] == ["fim", {"aviso": "Nada foi gravado."}]


def test_captura_um_ponto_por_quadro(monkeypatch):
    monkeypatch.setattr(modulo.keyboard, "Listener", lambda **_: SimpleNamespace(start=lambda: None))
    aparelho, pontos = modulo.Dispositivo(), []
    aparelho._ao_capturar = pontos.append
    for ms in range(1000, 1031):
        monkeypatch.setattr(aparelho, "agora", lambda ms=ms: ms / 1000)
        dados = SimpleNamespace(pt=SimpleNamespace(x=ms, y=0), mouseData=0, dwExtraInfo=None)
        aparelho._evento_do_mouse(0x0200, dados)
    assert 2 <= len(pontos) <= 3
    assert pontos[0] == {"tipo": "movimento", "x": 1000, "y": 0}
