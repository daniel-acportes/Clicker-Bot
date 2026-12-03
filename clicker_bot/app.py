import json
import math

CAMPOS = {
    "botao": {"botao": str, "pressionar": bool, "x": int, "y": int},
    "rolagem": {"dx": int, "dy": int, "x": int, "y": int},
    "tecla": {"vk": int, "scan": int, "estendida": bool, "pressionar": bool},
}
BOTOES = {"left", "right", "middle", "x1", "x2"}
ERROS_DE_LEITURA = (OSError, ValueError, KeyError, TypeError)


def ler(arquivo):
    """Devolve o conteúdo da gravação ou lança um dos ERROS_DE_LEITURA."""
    dados = json.loads(arquivo.read_text(encoding="utf-8"))
    largura, altura = dados["resolucao"]
    velocidade, ciclos = dados["ajustes"]["velocidade"], dados["ajustes"]["ciclos"]
    valida = (
        type(largura) is type(altura) is int
        and 0 <= dados["duracao"] < math.inf
        and 0.2 <= velocidade <= 4
        and (ciclos is None or type(ciclos) is int and 1 <= ciclos <= 99)
        and all(
            0 <= etapa["tempo"] <= dados["duracao"]
            and all(type(etapa[campo]) is tipo for campo, tipo in CAMPOS[etapa["tipo"]].items())
            and etapa.get("botao", "left") in BOTOES
            for etapa in dados["etapas"]
        )
    )
    if not valida:
        raise ValueError(f"gravação inválida: {arquivo.name}")
    return dados


class App:
    """Tudo que a interface pode pedir. O pywebview expõe os métodos públicos à página."""

    def __init__(self, dispositivo, pasta):
        self._dispositivo = dispositivo
        self._gravacoes = pasta / "gravacoes"
        self._selecionada = None

    def listar(self):
        gravacoes, danificadas = [], []
        for arquivo in sorted(self._gravacoes.glob("*.json"), key=lambda a: a.stem.casefold()):
            try:
                dados = ler(arquivo)
            except ERROS_DE_LEITURA:
                danificadas.append(arquivo.stem)
            else:
                gravacoes.append(
                    {"nome": arquivo.stem, "duracao": dados["duracao"], "etapas": len(dados["etapas"])}
                )
        return {"gravacoes": gravacoes, "danificadas": danificadas, "selecionada": self._selecionada}

    def selecionar(self, nome):
        self._selecionada = nome
