"""Os números com formato: a leitura (letras e notação científica) e a escrita. Fora do formato Número, o valor é guardado como o usuário o escreveu (ADR 0012)."""

import re
from decimal import Context, Decimal, localcontext, ROUND_HALF_UP

LETRAS = ("K", "M", "B", "T", "Qa", "Qi", "Sx", "Sp", "Oc", "No", "Dc")  # 10³ a 10³³, de mil em mil
LIMITE_COM_FORMATO = Decimal("1e36")
FORMATOS = ("numero", "letras", "cientifica", "auto")
EXATO = Context(prec=60)  # 10³⁶ com 5 casas cabe com folga: o contexto padrão (28 dígitos) perderia dígitos
TAMANHO_DO_NUMERO = 60
SOBRESCRITOS = str.maketrans("0123456789-+", "⁰¹²³⁴⁵⁶⁷⁸⁹⁻⁺")
DE_SOBRESCRITO = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹⁻⁺", "0123456789-+")
NUMERO = re.compile(
    r"\s*(?P<sinal>[-−]?)\s*(?P<digitos>\d+(?:[.,]\d+)?)"
    r"(?:(?P<letras>[A-Za-z]+)|\s*[eE](?P<e>[-+]?\d{1,3})|\s*[×x*]\s*10(?:\s*\^\s*(?P<chapeu>[-+]?\d{1,3})|(?P<sobre>[⁻⁺]?[⁰¹²³⁴⁵⁶⁷⁸⁹]{1,3})))?\s*"
)


def ler_numero(texto):
    """O valor exato de `1,5M`, `2 × 10^6`, `2e6` ou um número comum, ou None. Só o K aceita minúscula."""
    if type(texto) is not str or len(texto) > TAMANHO_DO_NUMERO or not (m := NUMERO.fullmatch(texto)):
        return None
    expoente = m["e"] or m["chapeu"] or (m["sobre"] or "").translate(DE_SOBRESCRITO) or 0
    if letras := m["letras"]:
        letras = "K" if letras == "k" else letras
        if letras not in LETRAS:
            return None
        expoente = 3 * (LETRAS.index(letras) + 1)
    with localcontext(EXATO):
        valor = Decimal(m["digitos"].replace(",", ".")).scaleb(int(expoente))
        return -valor if m["sinal"] else valor


COM_MILHAR = re.compile(r"[1-9]\d{0,2}([.,])\d{3}(?:\1\d{3})*(?:(?!\1)[.,]\d+)?")


def ler_quantia(texto):
    """Os valores que um número com ou sem separador de milhar pode ter: `1.000,50` tem um; `1.000`, dois (1 e 1000, nesta ordem); o que não é número, nenhum."""
    if not (m := re.fullmatch(r"\s*([-−]?)\s*(\d[\d.,]*)(.*)", texto, re.S)):
        return []
    sinal, numero, resto = m.groups()
    separadores = re.findall("[.,]", numero)
    escritos = [numero] if len(separadores) < 2 else []
    if COM_MILHAR.fullmatch(numero) and (len(separadores) > 1 or not resto.strip()):  # em `1.234M`, o ponto só pode ser decimal
        escritos.append(numero.replace(separadores[0], ""))
    return [valor for e in escritos if (valor := ler_numero(sinal + e + resto)) is not None]


def separador_decimal(texto):
    """O separador decimal que os números do `texto` deixam claro, ou None: em `Itens 1.152 a 9,90`, a vírgula."""
    claros = set()
    for numero in re.findall(r"(?<![\d.,])\d[\d.,]*\d", texto):
        separadores = re.findall("[.,]", numero)
        if len(separadores) == 1 and len(ler_quantia(numero)) == 1:
            claros.add(separadores[0])
        elif len(separadores) > 1 and COM_MILHAR.fullmatch(numero):
            claros.add("," if separadores[0] == "." else ".")
    return claros.pop() if len(claros) == 1 else None


def motivo_do_milhao(texto):
    """O `m` minúsculo colado ao número, que o usuário pode achar que é milhão: diz o que escrever. None nos outros casos."""
    if type(texto) is str and re.fullmatch(r"\s*[-−]?\d+(?:[.,]\d+)?m\s*", texto):
        return f"{texto.strip()}: milhão é M maiúsculo (m minúsculo não é aceito)."


def formato_do_texto(texto):
    """O formato em que o valor foi escrito, para o Auto."""
    m = NUMERO.fullmatch(texto) if type(texto) is str else None
    return "numero" if not m else "letras" if m["letras"] else "cientifica" if m["e"] or m["chapeu"] or m["sobre"] else "numero"


def formato_do_resultado(formatos, valor):
    """O formato que o Auto dá ao resultado de uma conta, pelos formatos dos operandos: o app decide, não quem escreveu a conta."""
    if "cientifica" in formatos:
        return "cientifica"
    return "letras" if "letras" in formatos or abs(valor) > 1_000_000_000 else "numero"


def como_decimal(x):
    """Um valor salvo ou de trabalho (número ou texto) como Decimal."""
    return ler_numero(x) if type(x) is str else Decimal(str(x))


def _arredondado(valor, casas):
    return valor.quantize(Decimal(1).scaleb(-casas), ROUND_HALF_UP)


def _sem_zeros(valor):
    texto = f"{valor:f}"
    return (texto.rstrip("0").rstrip(".") if "." in texto else texto).replace(".", ",")


def escrever_numero(valor, formato, casas):
    """`valor` (Decimal) como o formato o mostra. `casas`: as da double; None no inteiro, que no Número e abaixo de mil sai sem casas."""
    mantissa = 2 if casas is None else casas
    with localcontext(EXATO):
        comum = f"{_arredondado(valor, casas or 0):f}".replace(".", ",")
        if formato == "cientifica":
            if not valor:
                return "0"
            e = valor.adjusted()
            m = _arredondado(valor.scaleb(-e), mantissa)
            if abs(m) >= 10:
                e, m = e + 1, m.scaleb(-1)
            return f"{_sem_zeros(m)} × 10{str(e).translate(SOBRESCRITOS)}"
        if formato == "letras":
            if abs(valor) < 1000 and abs(_arredondado(valor, casas or 0)) < 1000:
                return comum
            for i, letras in enumerate(LETRAS):
                m = _arredondado(valor.scaleb(-3 * (i + 1)), mantissa)
                if abs(m) < 1000 or i == len(LETRAS) - 1:
                    return _sem_zeros(m) + letras
        return comum
