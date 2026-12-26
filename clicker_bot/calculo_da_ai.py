"""O modo Texto em cálculo do bloco AI: as abreviações explicadas ao modelo, e a conferência da conta que ele escreve."""

import re
from decimal import localcontext

from clicker_bot.contas import calcular
from clicker_bot.numeros import EXATO, ler_numero, ler_quantia, LETRAS, LIMITE_COM_FORMATO, separador_decimal

CONTA = r"^[-0-9.+*/() ]{1,300}$"  # sem esta trava, o modelo escrevia até `faltam_dados = True`
PALAVRAS = {"mil": 3, "mi": 6, "bi": 9, "tri": 12}  # valem com espaço; as letras, só coladas e com a maiúscula certa
QUANTIA = re.compile(rf"(?<![\w.,])((?>\d[\d.,]*\d|\d))(?:({'|'.join(LETRAS)}|k)|\s?((?i:{'|'.join(PALAVRAS)})))?(?!\w|[-/.,]\d)")
# `2x + 4`, `3 * y`, `x = 10`. O `2 x 4` é uma multiplicação, e o `3x sem juros` não é uma conta. O hífen de `X-burger` e de `raio-X` não é um sinal.
INCOGNITA = re.compile(r"(?<![^\W\d_])[xyz]\s*(?:[+*/=^²³]|-(?![^\W\d_]{2}))|(?:[+*/=]|(?<![^\W\d_]{2})-)\s*\d*[xyz](?!\w|\s*[\d(])", re.I)


def _quantias(texto):
    """(onde acaba, como está escrito, o valor por extenso) dos números abreviados ou com separador de milhar que só se leem de um jeito."""
    decimal = separador_decimal(texto)
    for m in QUANTIA.finditer(texto):
        numero, letras, palavra = m.groups()
        valores = ler_quantia(numero + (letras or ""))
        if len(valores) == 2:  # `1.152`: quem diz se o ponto é de milhar são os outros números do texto
            valores = [valores[decimal not in numero]] if decimal else []
        if valores and (letras or palavra or ler_numero(numero) != valores[0]):
            with localcontext(EXATO):
                yield m.end(), m[0], f"{valores[0].scaleb(PALAVRAS[palavra.lower()] if palavra else 0).normalize():f}"


def explicar(texto):
    """O `texto` com o valor ao lado de cada abreviação: `1.33M (= 1330000)`."""
    partes, inicio = [], 0
    for fim, _, valor in _quantias(texto):
        partes.append(f"{texto[inicio:fim]} (= {valor})")
        inicio = fim
    return "".join(partes) + texto[inicio:]


def sem_explicar(resposta, texto):
    """A `resposta` do modelo sem as explicações que `explicar` pôs no `texto`: o que ele copiou volta a ser o que foi lido."""
    for _, escrito, valor in _quantias(texto):
        resposta = resposta.replace(f"{escrito} (= {valor})", escrito)
    return resposta


def resultado(conta):
    """O resultado da `conta`, para comparar as respostas, ou lança ErroNaConta."""
    return calcular(conta, {}, 10, False, LIMITE_COM_FORMATO, True)


def problema_da_conta(conta, lido):
    """Por que a `conta`, que se calcula, ainda não é segura, ou None."""
    numeros = re.findall(r"\d[\d.]*", conta)
    if len(numeros) == 1 and numeros[0] not in lido:  # o modelo fez a conta de cabeça
        return "veio só um número, e não uma conta"
    if separador_decimal(lido) != "." and (n := next((n for n in numeros if len(ler_quantia(n)) == 2 and n in lido), None)):
        return f"em “{n}” não dá para saber se o ponto é de milhar ou decimal"
