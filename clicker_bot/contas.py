"""As contas do Calcular: o leitor próprio (sem `eval`) e o cálculo em decimal exato. Aceita a escrita visual (5², ×, ÷) e a de Python (5**2, *, /)."""

import re
from decimal import Decimal, DivisionByZero, InvalidOperation, localcontext, Overflow, ROUND_HALF_UP

from clicker_bot.numeros import formato_do_texto, ler_numero, motivo_do_milhao

TAMANHO_DA_CONTA = 300
PROFUNDIDADE = 50  # parênteses e sinais um dentro do outro: o leitor é recursivo
MAIOR_EXPOENTE = 1000
SOBRESCRITOS = "⁰¹²³⁴⁵⁶⁷⁸⁹"
PARTES = re.compile(rf"(?P<numero>\d+(?:[.,]\d+)?(?:[eE][-+]?\d{{1,3}}|[A-Za-z]+)?)|\{{(?P<variavel>[^\W\d_]\w*)\}}|(?P<sobre>[{SOBRESCRITOS}]+)|(?P<op>\*\*|//|[-+−*×/÷^()%])|(?P<espaco>\s+)")
MESMA_OPERACAO = {"−": "-", "×": "*", "÷": "/", "**": "^"}


class ErroNaConta(ValueError):
    """A conta não se lê ou não tem resultado; o texto diz por quê."""


def _partes(texto):
    """[(tipo, valor, posição)], com os operadores numa escrita só, e um ("fim", None, posição) no final."""
    partes, i = [], 0
    while i < len(texto):
        m = PARTES.match(texto, i)
        if not m:
            raise ErroNaConta(f"“{texto[i]}” não faz parte de uma conta (posição {i + 1}).")
        tipo, valor = m.lastgroup, m[m.lastgroup]
        if valor in ("//", "%"):
            raise ErroNaConta(f"“{valor}” não é aceito numa conta (posição {i + 1}).")
        if tipo == "numero" and ler_numero(valor) is None:
            raise ErroNaConta(f"{motivo_do_milhao(valor) or f'“{valor}” não é um número.'} (posição {i + 1}).")
        if tipo != "espaco":
            partes.append((tipo, MESMA_OPERACAO.get(valor, valor) if tipo == "op" else valor, i))
        i = m.end()
    return [*partes, ("fim", None, len(texto))]


def ler_conta(texto):
    """A árvore da conta: ("n", Decimal), ("v", nome), ("neg", a) ou (operador, a, b). Potência antes do sinal (-5² é -25) e da direita para a esquerda."""
    if type(texto) is not str or not texto.strip():
        raise ErroNaConta("Escreva a conta.")
    if len(texto) > TAMANHO_DA_CONTA:
        raise ErroNaConta(f"A conta tem até {TAMANHO_DA_CONTA} caracteres.")
    partes = _partes(texto)
    i, fundo = 0, 0

    def atual():
        return partes[i][1] if partes[i][0] == "op" else None

    def comer():
        nonlocal i
        i += 1
        return partes[i - 1]

    def falhar(motivo):
        raise ErroNaConta(f"{motivo} (posição {partes[i][2] + 1}).")

    def soma():
        a = produto()
        while atual() in ("+", "-"):
            a = (comer()[1], a, produto())
        return a

    def produto():
        a = sinal()
        while atual() in ("*", "/"):
            a = (comer()[1], a, sinal())
        return a

    def sinal():
        nonlocal fundo
        fundo += 1
        if fundo > PROFUNDIDADE:
            falhar("A conta tem parênteses ou sinais demais")
        if atual() in ("+", "-"):
            op = comer()[1]
            a = sinal()
            a = ("neg", a) if op == "-" else a
        else:
            a = potencia()
        fundo -= 1
        return a

    def potencia():
        a = atomo()
        expoente = None
        if partes[i][0] == "sobre":
            expoente = ("n", Decimal("".join(str(SOBRESCRITOS.index(c)) for c in comer()[1])))
        if atual() == "^":
            comer()
            resto = sinal()
            expoente = resto if expoente is None else ("^", expoente, resto)
        return a if expoente is None else ("^", a, expoente)

    def atomo():
        tipo, valor, _ = partes[i]
        if tipo == "numero":
            comer()
            return "n", ler_numero(valor)
        if tipo == "variavel":
            comer()
            return "v", valor
        if valor == "(":
            comer()
            a = soma()
            if atual() != ")":
                falhar("Falta fechar o parêntese")
            comer()
            return a
        falhar("Falta um número, uma variável ou um parêntese")

    arvore = soma()
    if partes[i][0] != "fim":
        falhar("Falta um operador antes disto" if atual() != ")" else "Há um parêntese a mais")
    return arvore


def formatos_dos_numeros(texto):
    """Os formatos dos números escritos na conta (lida sem erro), para o Auto: `2 × 10^6` é notação científica."""
    formatos = {formato_do_texto(valor) for tipo, valor, _ in _partes(texto) if tipo == "numero"}
    return formatos | ({"cientifica"} if re.search(r"\d\s*[×*x]\s*10\s*(?:\^|\*\*|[⁰¹²³⁴⁵⁶⁷⁸⁹⁻])", texto) else set())


def motivo_da_conta(texto):
    """Por que a conta não se lê, ou None."""
    try:
        ler_conta(texto)
    except ErroNaConta as erro:
        return str(erro)


def _valor(no, valores):
    op = no[0]
    if op == "n":
        return no[1]
    if op == "v":
        return valores[no[1].casefold()]
    if op == "neg":
        return -_valor(no[1], valores)
    a, b = _valor(no[1], valores), _valor(no[2], valores)
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    if op == "*":
        return a * b
    if op == "/":
        if not b:
            raise ErroNaConta("divisão por zero")
        return a / b
    if abs(b) > MAIOR_EXPOENTE:
        raise ErroNaConta(f"o expoente vai até {MAIOR_EXPOENTE}")
    if not a and b < 0:
        raise ErroNaConta("divisão por zero")
    return a ** b


def calcular(texto, valores, casas, inteiro, limite, exato=False):
    """O resultado da conta com os `valores` ({nome sem maiúsculas: Decimal}), arredondado só no fim (metade para longe do zero): int se
    `inteiro`, senão float com `casas` casas; com `exato`, Decimal (as variáveis fora do formato Número). Lança ErroNaConta."""
    arvore = ler_conta(texto)
    with localcontext() as contexto:
        contexto.prec, contexto.Emax, contexto.Emin = 60, 100, -100  # o que passa de 10^100 já estourou
        try:
            r = _valor(arvore, valores)
            if abs(r) > limite:
                raise ErroNaConta("resultado acima do limite")
            r = r.quantize(Decimal("1e-20"), ROUND_HALF_UP)  # tira o erro de uma divisão sem fim: 1 ÷ 3 × 3 é 1
        except (Overflow, DivisionByZero):
            raise ErroNaConta("resultado acima do limite") from None
        except InvalidOperation:  # raiz de negativo (e 0^0)
            raise ErroNaConta("potência sem resultado real") from None
        if not inteiro:
            r = r.quantize(Decimal(1).scaleb(-casas), ROUND_HALF_UP)
            return r + 0 if exato else float(r) + 0.0  # + 0: sem "-0"
        if r != r.to_integral_value():
            raise ErroNaConta(f"o resultado {r.normalize():f} não é inteiro, e a variável é int".replace(".", ","))
        return Decimal(int(r)) if exato else int(r)
