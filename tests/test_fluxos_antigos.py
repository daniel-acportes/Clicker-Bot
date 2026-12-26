"""Um fluxo gravado por uma versão já publicada continua abrindo. Cada arquivo de `fluxos_antigos/` tem o que a versão do nome dele sabia gravar e
foi conferido com o código dela: um arquivo desses nunca muda para o teste passar."""

import json
import shutil
from pathlib import Path

import pytest

ANTIGOS = sorted((Path(__file__).parent / "fluxos_antigos").glob("*.json"))


@pytest.mark.parametrize("arquivo", ANTIGOS, ids=lambda a: a.stem)
def test_o_fluxo_de_uma_versao_publicada_abre_no_editor_com_os_mesmos_blocos(app, arquivo):
    app._fluxos.mkdir(exist_ok=True)
    shutil.copy(arquivo, app._fluxos / "antigo.json")
    antigo = json.loads(arquivo.read_text(encoding="utf-8"))
    assert app.listar_fluxos()["danificados"] == []
    assert app.abrir_editor("antigo") is None
    aberto = app.dados_do_editor()
    assert aberto["blocos"] == antigo.get("blocos", [{"tipo": "gravacao"} | g for g in antigo.get("gravacoes", [])])
    assert aberto["variaveis"] == antigo.get("variaveis", [])
