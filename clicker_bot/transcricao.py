r"""O que o app pede ao transcritor (ADR 0011) e a limpeza do que ele devolve: `\(5^{2} \times 3\)` vira `5² × 3`."""

import re

PERGUNTA = "OCR:"  # a que o PaddleOCR-VL aprendeu para ler um texto
LIMITE = 20_000  # caracteres
PRAZO = (60, 1800)  # segundos

FORMULA = re.compile(r"\\\((.+?)\\\)|\\\[(.+?)\\\]", re.S)  # o transcritor só usa LaTeX entre \( \) ou \[ \]; o resto é o texto da tela
SIMBOLOS = {
    "times": "×", "div": "÷", "cdot": "·", "pm": "±", "geq": "≥", "ge": "≥", "leq": "≤", "le": "≤", "neq": "≠", "ne": "≠", "approx": "≈", "infty": "∞",
    "circ": "°", "pi": "π", "alpha": "α", "beta": "β", "theta": "θ", "Delta": "Δ", "rightarrow": "→", "to": "→", "ldots": "…", "dots": "…",
    "left": "", "right": "", "quad": " ", "qquad": " ",
}  # fmt: skip
COM_CHAVES = {"frac", "dfrac", "tfrac", "sqrt", "text", "mathrm", "mathbf", "textbf"}
EXPOENTES = dict(zip("0123456789+-−=()ni", "⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁻⁼⁽⁾ⁿⁱ"))
INDICES = dict(zip("0123456789+-−=()", "₀₁₂₃₄₅₆₇₈₉₊₋₋₌₍₎"))
SEM_CHAVES = r"\{([^{}]*)\}"


def _junto(texto):
    """O texto entre parênteses, se for mais do que um número ou um nome."""
    return texto if re.fullmatch(r"[\w.,]+", texto) else f"({texto})"


def _elevado(m):
    sinal, dentro = m[1], (m[2] if m[2] is not None else m[3]).strip()
    tabela = EXPOENTES if sinal == "^" else INDICES
    if sinal == "^" and dentro == "°":
        return "°"
    letras = dentro.replace(" ", "")
    if letras and all(c in tabela for c in letras):
        return "".join(map(tabela.get, letras))
    return sinal + (dentro if len(dentro) == 1 else f"({dentro})")  # com parênteses, a volta seguinte não o relê


def _raiz(m):
    indice = "".join(EXPOENTES.get(c, c) for c in m[2] or "")
    return f"{m[1]}{' ' if m[1] and indice else ''}{indice}√{_junto(m[3])}"  # 2 ³√8: junto, seria 2³ × √8


def _formula(m):
    texto = (m[1] or m[2]).replace("\\\\", "\n").replace("\\{", "\1").replace("\\}", "\2")
    texto = re.sub(r"\\([A-Za-z]+)", lambda c: c[0] if c[1] in COM_CHAVES else SIMBOLOS.get(c[1], c[1]), texto)
    texto = re.sub(r"\\[,;:! ]", " ", texto)
    texto = re.sub(r"\\([%$#&_])", r"\1", texto)
    antes = None
    while texto != antes:  # de dentro para fora
        antes = texto
        texto = re.sub(rf"\\(?:text|mathrm|mathbf|textbf){SEM_CHAVES}", r"\1", texto)
        texto = re.sub(r"(\\sqrt(?:\[[^\[\]]*\])?|\\[dt]?frac(?:\{[^{}]*\})?)\s*(\w)", r"\1{\2}", texto)  # `\frac12` é `\frac{1}{2}`
        texto = re.sub(rf"(\w?)\\sqrt(?:\[([^\[\]]*)\])?{SEM_CHAVES}", _raiz, texto)
        texto = re.sub(rf"([\^_])(?:{SEM_CHAVES}|([\w°]))", _elevado, texto)
        texto = re.sub(rf"(\d?)\\[dt]?frac{SEM_CHAVES}{SEM_CHAVES}", lambda f: f"{f[1]}{' ' if f[1] else ''}{_junto(f[2])}/{_junto(f[3])}", texto)
    texto = re.sub(r"[{}]", "", texto).replace("\1", "{").replace("\2", "}")  # `2{,}5` é 2,5
    return re.sub(r" {2,}", " ", texto).strip()


def sem_latex(texto):
    return FORMULA.sub(_formula, texto)
