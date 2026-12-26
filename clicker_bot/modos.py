"""Os modos salvos: a configuração de um bloco AI com um nome, para usar em outros blocos e fluxos. O bloco guarda uma cópia: mudar aqui não o altera."""

import json

from clicker_bot import ai
from clicker_bot.regras import escrever_json, motivo_das_variaveis_da_ai, TIPOS_DE_VARIAVEL

DO_APP = ("Livre", "Múltipla escolha", "Texto em cálculo", "Que tela é esta?")
TAMANHO_DO_NOME = 40
FORA_DO_MODO = {"tipo", "ler", *ai.RAMOS}  # é do bloco e do fluxo, não do modo


def _valido(m):
    """Se `m` é um modo: {"nome", os campos do bloco AI}, com o "tipo" da variável em cada resposta."""
    try:
        bloco = {k: v for k, v in m.items() if k != "nome"} | {"tipo": "ai", "ler": "\n", "respondeu": [], "duvida": []}
        tipos = [r["tipo"] for r in m["resposta"]]
        bloco["resposta"] = [{k: v for k, v in r.items() if k != "tipo"} for r in m["resposta"]]
        if not m.keys().isdisjoint(FORA_DO_MODO) or motivo_do_nome(m["nome"]) or not ai.forma_valida(bloco) or ai.motivo_da_ai(bloco) or any(t not in TIPOS_DE_VARIAVEL for t in tipos):
            return False
        por_nome = {r["variavel"].casefold(): {"nome": r["variavel"], "tipo": t, "regra": "fixo"} for r, t in zip(bloco["resposta"], tipos)}
        return not motivo_das_variaveis_da_ai(bloco, por_nome)
    except (AttributeError, KeyError, TypeError):
        return False


def motivo_do_nome(nome):
    if type(nome) is not str or not 1 <= len(nome.strip()) <= TAMANHO_DO_NOME:
        return f"Dê ao modo um nome de até {TAMANHO_DO_NOME} caracteres."
    if nome.strip().casefold() in {n.casefold() for n in DO_APP}:
        return f"{nome.strip()} é um modo do app. Escolha outro nome."


class Modos:
    """O arquivo dos modos, lido a cada uso. As falhas de leitura e de gravação sobem como OSError; o arquivo que não deu para ler nunca é trocado."""

    def __init__(self, arquivo):
        self._arquivo = arquivo

    def ler(self):
        """(os modos, se o arquivo estava danificado). Do danificado fica uma cópia ao lado, e os modos que servem continuam."""
        try:
            texto = self._arquivo.read_bytes()
        except FileNotFoundError:
            return [], False
        try:
            lista = json.loads(texto)
        except ValueError:
            lista = None
        modos, nomes = [], set()
        for m in lista if type(lista) is list else ():
            if _valido(m) and m["nome"].casefold() not in nomes:
                modos.append(m)
                nomes.add(m["nome"].casefold())
        if type(lista) is list and len(modos) == len(lista):
            return modos, False
        self._arquivo.with_name(self._arquivo.name + ".danificado").write_bytes(texto)
        self._gravar(modos)
        return modos, True

    def _gravar(self, modos):
        escrever_json(self._arquivo, sorted(modos, key=lambda m: m["nome"].casefold()))

    def _achar(self, nome):
        return next((m for m in self.ler()[0] if m["nome"].casefold() == str(nome).strip().casefold()), None)

    def salvar(self, nome, bloco, variaveis, substituir=False):
        """Guarda o `bloco` (já conferido) como o modo `nome`. Devolve o motivo, se for recusado, ou {"existe": nome} se é preciso confirmar a troca."""
        if motivo := motivo_do_nome(nome):
            return motivo
        if (antigo := self._achar(nome)) and not substituir:
            return {"existe": antigo["nome"]}
        tipos = {v["nome"].casefold(): v["tipo"] for v in variaveis}
        modo = {"nome": nome.strip()} | {k: v for k, v in bloco.items() if k not in FORA_DO_MODO}
        modo["resposta"] = [r | {"tipo": tipos[r["variavel"].casefold()]} for r in bloco["resposta"]]
        self._gravar([m for m in self.ler()[0] if m != antigo] + [modo])

    def renomear(self, nome, novo):
        if motivo := motivo_do_nome(novo):
            return motivo
        if not (modo := self._achar(nome)):
            return "Esse modo não existe mais."
        if (outro := self._achar(novo)) and outro != modo:
            return f"Já existe um modo chamado {outro['nome']}."
        self._gravar([m | {"nome": novo.strip()} if m == modo else m for m in self.ler()[0]])

    def apagar(self, nome):
        modo = self._achar(nome)
        self._gravar([m for m in self.ler()[0] if m != modo])

    def usar(self, nome, variaveis, ler):
        """O que o modo põe num bloco que lê `ler`, num fluxo com as `variaveis`: {"campos", "novas", "trocadas"} (os dois últimos de `ai.encaixar`), ou o motivo."""
        if not (modo := self._achar(nome)):
            return "Esse modo não existe mais."
        nomes, novas, trocadas = ai.encaixar([(r["variavel"], r["tipo"]) for r in modo["resposta"]], variaveis, ler)
        campos = {k: v for k, v in modo.items() if k != "nome"}
        campos["resposta"] = [{k: v for k, v in r.items() if k != "tipo"} | {"variavel": n} for r, n in zip(modo["resposta"], nomes)]
        return {"campos": campos, "novas": novas, "trocadas": trocadas}
