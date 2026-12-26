"""A conferência do que o modelo respondeu ao bloco AI (ADR 0013): a leitura, a conversão para o tipo de cada variável e a comparação das respostas."""

import json
import re
from decimal import Decimal, localcontext

from clicker_bot.ai import Duvida, MAX_LIDO
from clicker_bot.calculo_da_ai import explicar, INCOGNITA, problema_da_conta, resultado, sem_explicar
from clicker_bot.contas import ErroNaConta
from clicker_bot.multipla_escolha import escolher
from clicker_bot.numeros import EXATO, ler_quantia, LIMITE_COM_FORMATO, separador_decimal
from clicker_bot.regras import casas_de, formato_de, ler_data, ler_hora, LIMITE_DE_VARIAVEL, NUMERICOS

# As datas e horas como aparecem num texto em português ou inglês; as só de números têm o dia antes do mês.
MESES = {m: i for i, nomes in enumerate("jan;fev feb;mar;abr apr;mai may;jun;jul;ago aug;set sep;out oct;nov;dez dec".split(";"), 1) for m in nomes.split()}
DIA_ANTES = re.compile(r"(?P<d>\d{1,2})(?P<s>[/.-])(?P<m>\d{1,2})(?P=s)(?P<a>\d{4}|\d\d)")
ANO_ANTES = re.compile(r"(?P<a>\d{4})-(?P<m>\d\d)-(?P<d>\d\d)")
POR_EXTENSO = re.compile(r"(?P<d>\d{1,2})[º°]?(?: de)? (?P<m>[a-zç]{3,})\.?(?: de|,)? (?P<a>\d{4})")
MES_ANTES = re.compile(r"(?P<m>[a-z]{3,})\.? (?P<d>\d{1,2})(?:st|nd|rd|th)?,? (?P<a>\d{4})")
HORARIO = re.compile(r"(\d{1,2}) ?(?:h|:(?=\d)|(?=[ap]\.?m)) ?(\d\d)?(?::(\d\d))? ?(?:min|m)? ?(?:([ap])\.?m\.?)?")

DATA_E_HORA = re.compile(r"(?P<date>.+?),? (?:[aà]s |at )?(?P<time>\d{1,2} ?(?:h|:|[ap]\.?m).*)")  # copiadas juntas, como num recibo


def conferir_lido(b, lido):
    """Lança Duvida se nem vale perguntar."""
    if not lido.strip():
        raise Duvida("o texto lido está vazio")
    if len(lido) > MAX_LIDO:  # cortar em silêncio poderia tirar justamente a resposta
        raise Duvida(f"o texto lido tem {len(lido)} caracteres, e a AI lê até {MAX_LIDO}")
    if b["modo"] == "calculo" and (m := INCOGNITA.search(lido)):  # o modelo às vezes inventa um valor para ela
        raise Duvida(f"o texto tem uma incógnita, em {comeco_de(lido[max(0, m.start() - 10) : m.end() + 10])}")


def sem_espacos_extras(texto):
    """O texto como se compara: sem diferenciar maiúsculas nem espaços extras."""
    return " ".join(texto.split()).casefold()


def comeco_de(texto):
    """O começo do texto numa linha só, entre aspas, para o histórico."""
    comeco = " ".join(texto[:200].split())
    return f"“{comeco[:120]}{'…' if len(comeco) > 120 else ''}”"


def _numero(v, texto, lido):
    leituras = ler_quantia(texto)
    if not leituras:
        raise Duvida(f"{v['nome']}: {comeco_de(texto)} não é um número")
    valor = leituras[-1]
    if len(leituras) > 1:  # `1.152`: quem diz se o ponto é de milhar são os outros números do texto
        decimal = separador_decimal(lido)
        if not decimal and v["tipo"] != "int":  # num inteiro, sem outro sinal, ele é de milhar
            raise Duvida(f"{v['nome']}: em {comeco_de(texto)} não dá para saber se o separador é de milhar ou decimal")
        valor = leituras[0] if decimal and decimal in texto else leituras[1]
    casas, limite = casas_de(v) if v["tipo"] == "double" else 0, LIMITE_DE_VARIAVEL if formato_de(v) == "numero" else LIMITE_COM_FORMATO
    with localcontext(EXATO):
        if abs(valor) > limite or valor != valor.quantize(Decimal(1).scaleb(-casas)):
            raise Duvida(f"{v['nome']}: {comeco_de(texto)} não cabe na variável")
    return valor if formato_de(v) != "numero" else int(valor) if v["tipo"] == "int" else float(valor)


def _data(texto):
    m = next(filter(None, (forma.fullmatch(texto) for forma in (DIA_ANTES, ANO_ANTES, POR_EXTENSO, MES_ANTES))), None)
    if m and (len(m["a"]) == 2 or m["a"][:2] == "20"):
        mes = int(m["m"]) if m["m"].isdigit() else MESES.get(m["m"][:3], 0)
        return ler_data(f"{int(m['d']):02}/{mes:02}/{m['a'][-2:]}")


def _hora(texto):
    if m := HORARIO.fullmatch(texto):
        h = int(m[1])
        if m[4]:
            if not 1 <= h <= 12:
                return None
            h = h % 12 + (12 if m[4] == "p" else 0)
        return ler_hora(f"{h:02}:{m[2] or '00'}:{m[3] or '00'}")


def converter(v, texto, lido):
    """O valor de trabalho da variável `v` escrito em `texto`, a resposta do modelo ao texto `lido`, ou lança Duvida."""
    if v["tipo"] == "string":
        return texto
    if v["tipo"] in NUMERICOS:
        return _numero(v, texto, lido)
    # A data e a hora têm de estar inteiras no texto lido: o modelo as troca ao reescrever.
    limpo, o_que = sem_espacos_extras(texto), "data" if v["tipo"] == "date" else "hora"
    if not re.search(rf"(?<!\d)(?<!\d[:/.-]){re.escape(limpo)}(?!\d|[:/.-]\d| ?[ap]\.?m\b)", sem_espacos_extras(lido)):
        raise Duvida(f"{v['nome']}: a {o_que} {comeco_de(texto)} não está no texto lido")
    if (juntas := DATA_E_HORA.fullmatch(limpo)) and _data(juntas["date"]) is not None and _hora(juntas["time"]) is not None:
        limpo = juntas[v["tipo"]]
    if (valor := (_data if v["tipo"] == "date" else _hora)(limpo)) is None:
        raise Duvida(f"{v['nome']}: {comeco_de(texto)} não é uma {o_que} que o app entende")
    return valor


def ler_respostas(b, respostas, variaveis, lido):
    """O que o modelo respondeu, cada resposta como ({variável: (valor de trabalho, como foi escrito)}, motivo, se faltam dados) ou a Duvida dela."""

    def tentar(ler, *args):
        try:
            return ler(*args)
        except Duvida as duvida:
            return duvida

    if b["abreviacoes"]:
        respostas = [sem_explicar(r, lido) for r in respostas]
    if b["modo"] != "escolha":
        return [tentar(_ler_resposta, b, r, variaveis, lido) for r in respostas]
    copias = [tentar(_ler_copia, r) for r in respostas]
    boas = [c for c in copias if not isinstance(c, Duvida)]
    com_posicao = any(r["recebe"] == "posicao" for r in b["resposta"])
    # as opções saem das listas de todas as respostas juntas
    escolhas = iter(escolher(lido, [c["opcoes"] for c in boas], [c["resposta"] for c in boas], b["opcoes"], com_posicao) if boas else ())
    return [c if isinstance(c, Duvida) else tentar(_da_escolha, b, c, next(escolhas), variaveis, lido) for c in copias]


def _ler_copia(resposta):
    """O que o modelo copiou na Múltipla escolha."""
    try:
        dados = json.loads(resposta)
        textos = [dados["motivo"], dados["resposta"], *dados["opcoes"]]
        if type(dados["opcoes"]) is not list or type(dados["faltam_dados"]) is not bool or any(type(t) is not str for t in textos):
            raise ValueError
    except (ValueError, KeyError, TypeError):
        raise Duvida("a resposta veio fora da forma pedida") from None
    return dados


def _da_escolha(b, copia, escolha, variaveis, lido):
    motivo, faltam = copia["motivo"], copia["faltam_dados"]
    if isinstance(escolha, Duvida):
        raise Duvida("faltam dados no texto" if faltam else str(escolha), motivo)
    if not escolha["rotulo"] and any(r["recebe"] == "rotulo" for r in b["resposta"]):
        raise Duvida(f"a opção {comeco_de(escolha['texto'])} não tem letra nem número no texto", motivo)
    textos = {r["variavel"]: str(escolha[r["recebe"]]) for r in b["resposta"]}
    return {nome: (converter(variaveis[nome], t, lido), t) for nome, t in textos.items()}, motivo, faltam


def _conferir_conta(conta, lido):
    try:
        resultado(conta)
    except ErroNaConta as erro:
        raise Duvida(f"a conta {comeco_de(conta)} não se calcula: {erro}") from None
    if problema := problema_da_conta(conta, lido):
        raise Duvida(problema)


def _ler_resposta(b, resposta, variaveis, lido):
    try:
        dados = json.loads(resposta)
        escritas = {b["resposta"][0]["variavel"]: dados["resposta"]} if b["modo"] == "calculo" else dados["resposta"]
        motivo, textos, faltam = dados["motivo"], {r["variavel"]: escritas[r["variavel"]] for r in b["resposta"]}, dados["faltam_dados"]
        if type(motivo) is not str or type(faltam) is not bool or any(type(t) is not str for t in textos.values()):
            raise ValueError
        textos = {nome: t.strip() for nome, t in textos.items()}
        if any("valores" in r and textos[r["variavel"]] not in ("", *r["valores"]) for r in b["resposta"]):
            raise ValueError
    except (ValueError, KeyError, TypeError):
        raise Duvida("a resposta veio fora da forma pedida") from None
    try:
        if vazia := next((nome for nome, t in textos.items() if not t), None):
            raise Duvida(f"{vazia} ficou sem resposta")
        if b["modo"] == "calculo":
            _conferir_conta(*textos.values(), explicar(lido) if b["abreviacoes"] else lido)
        return {nome: (converter(variaveis[nome], t, lido), t) for nome, t in textos.items()}, motivo, faltam
    except Duvida as duvida:
        raise Duvida("faltam dados no texto" if faltam else str(duvida), motivo) from None


def decidir(b, respostas, variaveis, lido):
    """({variável: (valor, como foi escrito)}, motivo, quantas respostas deram esses valores) do que o modelo respondeu às VEZES perguntas sobre o
    texto `lido`, ou lança Duvida. `variaveis`: as da resposta, pelo nome que está no bloco. Vale a escrita da primeira resposta igual."""
    vieram = ler_respostas(b, respostas, variaveis, lido)
    lidas, problema = [r for r in vieram if not isinstance(r, Duvida)], next((r for r in vieram if isinstance(r, Duvida)), None)
    votada = b["conferir"] and b["na_duvida"] == "mais_votada"
    if not votada:
        if problema:
            raise problema
        for _, motivo, faltam in lidas:
            if faltam:
                raise Duvida("faltam dados no texto", motivo)
    comparavel = resultado if b["modo"] == "calculo" else lambda valor: sem_espacos_extras(valor) if type(valor) is str else valor
    iguais = {}
    for valores, motivo, _ in lidas:
        iguais.setdefault(tuple(comparavel(valor) for valor, _ in valores.values()), []).append((valores, motivo))
    grupo = max(iguais.values(), key=len, default=[])
    if len(grupo) >= (2 if votada else len(respostas)):
        return *grupo[0], len(grupo)
    if len(lidas) < 2:
        raise problema
    nome = next(n for n in lidas[0][0] if len({comparavel(valores[n][0]) for valores, _, _ in lidas}) > 1)
    raise Duvida(f"as respostas não bateram, {nome} = {' / '.join(comeco_de(valores[nome][1]) for valores, _, _ in lidas)}", lidas[0][1])
