"""Os agendamentos: as regras puras deles e a `Agenda`, que os guarda e decide quando avisar, rodar ou cancelar. Datas e horas sempre locais e sem fuso."""

import json
import math
import re
import shutil
from contextlib import suppress
from copy import deepcopy
from datetime import date, datetime, time, timedelta
from secrets import token_hex

# shortcut: no horário de verão, a hora pulada só é vista depois de passar da JANELA, e o aviso culpa o PC desligado; tratar o pulo do relógio se o app tiver usuários fora do Brasil
JANELA = timedelta(minutes=10)  # quanto um agendamento atrasado ainda espera para rodar
AVISO_FINAL = timedelta(seconds=30)  # o segundo aviso, e quanto um atrasado espera depois de avisar
TOLERANCIA = timedelta(seconds=5)  # atraso do próprio relógio de 1 s: não é atraso
LIMITE = timedelta(days=365)  # até onde uma data única pode estar à frente
CAMPOS = {"id", "hora", "dias", "data", "tipo", "nome", "repeticoes", "antecedencia", "ligado", "pular", "feito_ate", "tempo"}
MOTIVO_DO_TEMPO = "O tempo vai de 00:00:01 a 23:59:59."
FORMATO_HORA = re.compile(r"([01]\d|2[0-3]):[0-5]\d")
FORMATO_DATA = re.compile(r"\d{4}-\d\d-\d\d")


def inteiro(valor, minimo, maximo):
    return type(valor) is int and minimo <= valor <= maximo


def tempo_valido(tempo):
    """Tempo de execução: nulo (não usa) ou de 1 s a 23:59:59, em segundos."""
    return tempo is None or inteiro(tempo, 1, 86399)


def instante(texto):
    return datetime.fromisoformat(texto)


def ocorrencia(agendamento, dia):
    return datetime.combine(dia, time.fromisoformat(agendamento["hora"]))


def motivo(dados, agora=None):
    """Por que os dados de um agendamento não servem, ou None. Sem `agora`, uma data passada serve (é a de um arquivo)."""
    if not isinstance(dados, dict):
        return "Agendamento fora do formato esperado."
    hora, dias, data = dados.get("hora"), dados.get("dias"), dados.get("data")
    if not (isinstance(hora, str) and FORMATO_HORA.fullmatch(hora)):
        return "Informe o horário no formato HH:MM."
    if (dias is None) == (data is None):
        return "Escolha os dias da semana ou uma data, nunca os dois."
    if dias is not None and not (type(dias) is list and dias and all(inteiro(d, 0, 6) for d in dias)):
        return "Escolha ao menos um dia da semana."
    if data is not None:
        try:
            if not (isinstance(data, str) and FORMATO_DATA.fullmatch(data)):
                raise ValueError
            quando = ocorrencia(dados, date.fromisoformat(data))
        except ValueError:
            return "Informe a data no formato AAAA-MM-DD."
        if agora and quando <= agora:
            return "Essa data e esse horário já passaram."
        if agora and quando.date() > agora.date() + LIMITE:
            return "A data pode estar a até um ano de hoje."
    tempo = dados.get("tempo")
    if not tempo_valido(tempo):
        return MOTIVO_DO_TEMPO
    if tempo is not None:
        if dados.get("repeticoes") is not None:
            return "Escolha as repetições ou o tempo, nunca os dois."
    elif not inteiro(dados.get("repeticoes"), 1, 99):
        return "As repetições vão de 1 a 99."
    if not inteiro(dados.get("antecedencia"), 0, 60):
        return "A antecedência vai de 0 a 60 minutos."
    if dados.get("tipo") not in ("gravacao", "fluxo"):
        return "Escolha uma gravação ou um fluxo."
    if not isinstance(dados.get("nome"), str) or not dados["nome"]:
        return "Escolha o que executar."


def limpo(dados):
    """Só os campos que a página escolhe, com os dias em ordem e sem repetir."""
    return {c: dados[c] for c in ("hora", "data", "tipo", "nome", "repeticoes", "antecedencia")} | {
        "dias": sorted(set(dados["dias"])) if dados["dias"] is not None else None
    } | ({} if dados.get("tempo") is None else {"tempo": dados["tempo"]})


def proxima(agendamento, depois):
    """A primeira ocorrência depois de `depois`, ou None."""
    if agendamento["data"]:
        quando = ocorrencia(agendamento, date.fromisoformat(agendamento["data"]))
        return quando if quando > depois else None
    for n in range(8):
        quando = ocorrencia(agendamento, depois.date() + timedelta(n))
        if quando > depois and quando.weekday() in agendamento["dias"]:
            return quando


def ultima(agendamento, ate):
    """A última ocorrência até `ate`, ou None."""
    if agendamento["data"]:
        quando = ocorrencia(agendamento, date.fromisoformat(agendamento["data"]))
        return quando if quando <= ate else None
    for n in range(8):
        quando = ocorrencia(agendamento, ate.date() - timedelta(n))
        if quando <= ate and quando.weekday() in agendamento["dias"]:
            return quando


def ler(arquivo):
    """Os agendamentos do arquivo; levanta OSError, ValueError, KeyError ou TypeError se faltar ou estiver danificado."""
    lista = json.loads(arquivo.read_text(encoding="utf-8"))
    if not (
        type(lista) is list
        and all(isinstance(a, dict) and a.keys() | {"tempo"} == CAMPOS and not motivo(a) for a in lista)
        and all(type(a["id"]) is str and type(a["ligado"]) is bool for a in lista)
        and len({a["id"] for a in lista}) == len(lista)
    ):
        raise ValueError("agendamentos inválidos")
    for a in lista:
        instante(a["feito_ate"])
        if a["pular"] is not None:
            instante(a["pular"])
    return lista


def rotulo(a):
    return f'O agendamento das {int(a["hora"][:2])}:{a["hora"][3:]} de "{a["nome"]}"'


class Agenda:
    """Os agendamentos salvos e a máquina que os avisa, roda, adia (até 10 minutos) ou cancela. Quem chama segura a trava da App.
    `hora()`: o relógio do dispositivo; `escrever(arquivo, dados)`: grava o arquivo de uma vez, ou lança OSError; `notificar(evento, dados)`: o da App;
    `impedimento(a)`: o que impede de executar agora, ou None; `preparar(a)`: (motivo, comecar), o que impede de rodar o agendamento `a`
    ou a função que começa a execução dele, que recebe o rótulo; `motivo_do_alvo(tipo, nome)`: por que não dá para agendar o que ele executa, ou None."""

    def __init__(self, arquivo, hora, escrever, notificar, impedimento, preparar, motivo_do_alvo):
        self._arquivo, self._hora, self._escrever, self._notificar = arquivo, hora, escrever, notificar
        self._impedimento, self._preparar, self._motivo_do_alvo = impedimento, preparar, motivo_do_alvo
        self._motivos = {}  # id do agendamento -> o que impediu a ocorrência que espera para rodar
        self._esperas = {}  # id -> (ocorrência, desde quando) de um atrasado que avisou e espera 30 s para começar
        self._avisados = set()  # (id, ocorrência, "antes" | "final"): cada aviso sai uma vez por ocorrência
        self._aviso_inicial = None
        try:
            self._lista = ler(arquivo)
        except FileNotFoundError:
            self._lista = []
        except (OSError, ValueError, KeyError, TypeError):  # a cópia fica: a próxima escrita troca o arquivo
            self._lista = []
            with suppress(OSError):
                shutil.copy2(arquivo, arquivo.with_name("agendamentos.json.danificado"))
            self._aviso_inicial = "Os agendamentos estavam danificados e foram ignorados. Uma cópia do arquivo foi guardada."

    def _guardar(self, novos, manter=False):
        """Grava os agendamentos e passa a usá-los. Com `manter`, passa a usá-los mesmo se a gravação falhar."""
        try:
            self._escrever(self._arquivo, novos)
        except OSError:
            if manter:
                self._lista = novos
            return False
        self._lista = novos
        return True

    def _achar(self, id):
        return next((a for a in self._lista if a["id"] == id), None)

    def _mudar(self, id, campos):
        """Troca `campos` do agendamento (None: exclui). Devolve o motivo, se falhar."""
        if not self._achar(id):
            return "Esse agendamento não existe mais."
        novos = [a | campos if campos is not None and a["id"] == id else a for a in self._lista if campos is not None or a["id"] != id]
        if not self._guardar(novos):
            return "Não foi possível salvar os agendamentos."

    def _visto(self, agendamento, agora):
        """O agendamento com a "proxima" ocorrência que vai mesmo rodar e a "seguinte", que ignora o `pular`."""
        seguinte = vai = None
        if agendamento["ligado"]:
            seguinte = vai = proxima(agendamento, max(instante(agendamento["feito_ate"]), agora))
        if seguinte and agendamento["pular"] and instante(agendamento["pular"]) == seguinte:
            vai = proxima(agendamento, seguinte)
        return deepcopy(agendamento) | {
            "proxima": vai and vai.isoformat(),
            "seguinte": seguinte and seguinte.isoformat(),
        }

    def listar(self):
        """Os agendamentos, cada um com "proxima" e "seguinte" (ISO local, ou None)."""
        agora = self._hora()
        return [self._visto(a, agora) for a in self._lista]

    def salvar(self, dados, id=None):
        """Cria o agendamento ou, com `id`, edita esse. `dados`: hora ("08:00"), dias (0 = segunda) ou data ("2026-12-10"),
        tipo, nome, repeticoes, antecedencia e, se quiser, ligado. Vale a partir de agora. Devolve o motivo, se for recusado."""
        agora = self._hora()
        if recusa := motivo(dados, agora):
            return recusa
        antigo = self._achar(id)
        if id is not None and not antigo:
            return "Esse agendamento não existe mais."
        if recusa := self._motivo_do_alvo(dados["tipo"], dados["nome"]):
            return recusa
        ligado = dados["ligado"] if type(dados.get("ligado")) is bool else antigo["ligado"] if antigo else True
        novo = limpo(dados) | {
            "id": id or token_hex(4),
            "ligado": ligado,
            "pular": None,
            "feito_ate": agora.isoformat(),
        }
        while not antigo and self._achar(novo["id"]):  # id curto: confere antes de usar
            novo["id"] = token_hex(4)
        novos = [novo if a["id"] == id else a for a in self._lista] + ([] if antigo else [novo])
        self._esquecer(novo["id"])
        self._avisados = {a for a in self._avisados if a[0] != novo["id"]}
        if not self._guardar(novos):
            return "Não foi possível salvar os agendamentos."

    def excluir(self, id):
        """Devolve o motivo, se for recusado."""
        return self._mudar(id, None)

    def ligar(self, id, ligado):
        """Liga ou desliga. Ligar vale a partir de agora. Devolve o motivo, se for recusado."""
        agendamento, agora = self._achar(id), self._hora()
        if not agendamento:
            return "Esse agendamento não existe mais."
        self._esquecer(id)
        if not ligado:
            return self._mudar(id, {"ligado": False})
        if agendamento["data"] and proxima(agendamento, agora) is None:
            return "Essa data já passou. Edite o agendamento para escolher outra."
        return self._mudar(id, {"ligado": True, "pular": None, "feito_ate": agora.isoformat()})

    def pular(self, id, pular=True):
        """Não roda só a próxima ocorrência (`pular=False` desfaz); as seguintes rodam normalmente. Devolve o motivo, se for recusado."""
        agendamento = self._achar(id)
        if not agendamento:
            return "Esse agendamento não existe mais."
        seguinte = self._visto(agendamento, self._hora())["seguinte"]
        if pular and not seguinte:
            return "Não há próxima ocorrência para pular."
        return self._mudar(id, {"pular": seguinte if pular else None})

    def nao_rodar(self, id, ocorrencia):
        """Não roda a ocorrência (ISO local) de um aviso: a que ainda vem é pulada; a que chegou e espera é dada por tratada.
        Devolve o motivo, se já começou, já passou ou deixou de valer."""
        agendamento, agora = self._achar(id), self._hora()
        if not agendamento:
            return "Esse agendamento não existe mais."
        try:
            quando = instante(ocorrencia)
        except (TypeError, ValueError):
            return "Essa ocorrência não existe mais."
        if quando > agora:
            if self._visto(agendamento, agora)["seguinte"] != quando.isoformat():
                return "Essa ocorrência não vai mais rodar."
            return self.pular(id)
        if not (agendamento["ligado"] and ultima(agendamento, agora) == quando > instante(agendamento["feito_ate"])):
            return "Essa ocorrência já começou ou já passou."
        self._tratar(id, quando)

    def renomear(self, tipo, nome, novo):
        """Troca `nome` por `novo` (None: exclui) nos agendamentos do `tipo`."""
        achou = lambda a: a["tipo"] == tipo and a["nome"].casefold() == nome.casefold()  # noqa: E731
        novos = [a | {"nome": novo} if achou(a) else a for a in self._lista if novo or not achou(a)]
        if novos != self._lista and not self._guardar(novos):
            self._notificar("aviso", "Não foi possível atualizar os agendamentos.")

    def conferir(self):
        """Avisa, roda, adia (até 10 minutos) ou cancela os agendamentos. A App o chama a cada segundo, menos quando está fechando."""
        if self._aviso_inicial:
            aviso, self._aviso_inicial = self._aviso_inicial, None
            self._notificar("aviso", aviso)
        agora = self._hora()
        self._avisar_antes(agora)
        pendentes = []  # só a ocorrência mais recente de cada um: as outras se perderam
        for a in self._lista:
            quando = a["ligado"] and ultima(a, agora)
            if quando and quando > instante(a["feito_ate"]):
                pendentes.append((quando, a))
        for quando, a in sorted(pendentes, key=lambda p: p[0]):
            if a["pular"] and instante(a["pular"]) == quando:
                self._tratar(a["id"], quando)
                continue
            esperando = self._esperas.get(a["id"], (None, None))
            razao = None
            if esperando[0] == quando:  # já avisou: o limite de 10 minutos valeu para quando ficou livre
                if impedimento := self._impedimento(a):
                    self._esquecer(a["id"], impedimento)
                    continue
                if agora - esperando[1] < AVISO_FINAL:
                    continue
                if agora - esperando[1] > 2 * AVISO_FINAL:  # o aviso ficou velho: volta a valer o limite, e avisa de novo
                    self._esquecer(a["id"], "o PC estava suspenso")
                    continue
            elif agora - quando > JANELA:
                razao = self._motivos.get(a["id"], "o PC ou o app estava desligado")
            elif impedimento := self._impedimento(a):
                self._motivos[a["id"]] = impedimento
                continue
            elif a["antecedencia"] and (a["id"] in self._motivos or agora - quando > TOLERANCIA):
                self._esperas[a["id"]] = quando, agora
                self._avisar(a, quando, AVISO_FINAL, maiusculas=True)
                continue
            if not razao:
                razao, comecar = self._preparar(a)
            if not self._tratar(a["id"], quando) and not razao:  # gravar antes de rodar: é o que impede rodar em dobro
                razao = "não foi possível gravar os agendamentos"
            if razao:
                self._notificar("notificacao", {"texto": f"{rotulo(a)} não rodou: {razao}."})
            else:
                comecar(rotulo(a))

    def _avisar(self, a, quando, falta, maiusculas=False):
        """O balão "vai rodar em ..." com o que falta de verdade; o Windows leva o clique ao "Não rodar desta vez"."""
        segundos = math.ceil(falta.total_seconds())
        n, unidade = (math.ceil(segundos / 60), "minuto") if segundos >= 60 else (segundos, "segundo")
        texto = f"{rotulo(a)} vai rodar em {n} {unidade}{'s' * (n > 1)}."
        dados = {"texto": texto.upper() if maiusculas else texto, "agendamento": a["id"], "ocorrencia": quando.isoformat()}
        self._notificar("notificacao", dados)

    def _avisar_antes(self, agora):
        """Avisa na antecedência escolhida e de novo a 30 segundos, nunca de um desligado ou pulado (`_visto`)."""
        self._avisados = {k for k in self._avisados if k[1] > agora}
        for a in self._lista:
            vai = a["antecedencia"] and self._visto(a, agora)["proxima"]
            if not vai:
                continue
            quando = instante(vai)
            falta = quando - agora
            qual = "final" if falta <= AVISO_FINAL else "antes" if falta <= timedelta(minutes=a["antecedencia"]) else None
            if qual and (a["id"], quando, qual) not in self._avisados:
                self._avisados.add((a["id"], quando, qual))
                self._avisar(a, quando, falta, maiusculas=qual == "final")

    def _esquecer(self, id, razao=None):
        """Esquece a espera de 30 s do agendamento e o que o impediu; com `razao`, é ela que passa a valer."""
        self._esperas.pop(id, None)
        self._motivos.pop(id, None)
        if razao:
            self._motivos[id] = razao

    def _tratar(self, id, quando):
        """Dá a ocorrência por tratada (rodou, cancelou ou pulou) e grava. Na memória vale mesmo se a gravação falhar,
        para não repetir; um de data única fica desligado."""
        a = self._achar(id)
        pular = a["pular"] if a["pular"] and instante(a["pular"]) > quando else None
        self._esquecer(id)
        return self._guardar(
            [a | {"feito_ate": quando.isoformat(), "pular": pular, "ligado": a["ligado"] and bool(a["dias"])} if b is a else b for b in self._lista],
            manter=True,
        )
