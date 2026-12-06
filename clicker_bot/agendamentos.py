"""Regras puras dos agendamentos. Datas e horas sempre locais e sem fuso."""

import json
import re
from datetime import date, datetime, time, timedelta

JANELA = timedelta(minutes=10)  # quanto um agendamento atrasado ainda espera para rodar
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
