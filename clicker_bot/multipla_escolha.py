"""As opções de uma questão no texto lido. O modelo copia as opções e a escolhida; aqui cada cópia vira o lugar em que a opção começa no texto, já
sem o rótulo: `b) 12`, `12` e `b` são a mesma opção, e a posição sai da ordem dos lugares, que o modelo erra."""

import re
from collections import Counter
from itertools import pairwise

from clicker_bot.ai import Duvida

LETRA_OU_NUMERO = r"[A-Ja-j]|\d{1,2}"
COM_SINAL = re.compile(rf"[(\[] ?({LETRA_OU_NUMERO})? ?[)\]] ?|({LETRA_OU_NUMERO})(?:\) ?| ?[.:–-] )|()[-•*○●□☐] ")  # `a)`, `(a)`, `( )`, `1.`, `a -`, `•`
SEM_SINAL = re.compile(r"([A-J]|\d{1,2}) (?=\S)")  # `B Pedro`, mas também `A bell`: só é rótulo se as opções formarem a sequência
NO_MEIO = re.compile(rf"(?<= )(?:[(\[] ?({LETRA_OU_NUMERO})? ?[)\]] ?|({LETRA_OU_NUMERO})\) ?)")  # `a) 10 b) 12`, na mesma linha
SO_ROTULO = re.compile(rf"[(\[]?({LETRA_OU_NUMERO})[)\].]?")
PONTUACAO = " .;,:"


def _juntar(texto):
    return " ".join(texto.split())


def _minusculas(texto):  # sem mudar o tamanho: os lugares valem nos dois
    return "".join(c.lower() if len(c.lower()) == 1 else c for c in texto)


class Questao:
    """O texto lido numa linha só, com o que se sabe das linhas dele."""

    def __init__(self, lido):
        self._linhas, self._rotulos, self._fins = [], {}, set()  # rótulos: onde ele começa -> (onde o texto dele começa, o rótulo, se tem sinal)
        partes, inicio = [t for linha in lido.splitlines() if (t := _juntar(linha))], 0
        for parte in partes:
            fim = inicio + len(parte)
            self._linhas.append((inicio, fim))
            inicio = fim + 1
        self.texto = " ".join(partes)
        self._busca = _minusculas(self.texto)
        for n, (inicio, fim) in enumerate(self._linhas):
            self._fins.add(fim)
            if self._rotulo_da_linha(n):
                if n + 1 < len(self._linhas):
                    self._rotulos[inicio] = self._linhas[n + 1][0], "", True  # sozinho na linha: de quem ele é se decide em `rotular`
                continue
            onde = inicio
            for forma, com_sinal in (COM_SINAL, True), (SEM_SINAL, False):
                if (m := forma.match(self.texto, onde, fim)) and m.end() < fim:
                    self._rotulos[onde] = m.end(), next(filter(None, m.groups()), ""), com_sinal
                    onde = m.end()
            for m in NO_MEIO.finditer(self.texto, onde, fim):
                if m.end() < fim:
                    self._rotulos[m.start()] = m.end(), next(filter(None, m.groups()), ""), True
                    self._fins.add(m.start() - 1)
        self._antes = {texto: (inicio, rotulo, com_sinal) for inicio, (texto, rotulo, com_sinal) in self._rotulos.items()}

    def _rotulo_da_linha(self, n):
        """O rótulo, se a linha `n` só tem ele."""
        m = 0 <= n < len(self._linhas) and SO_ROTULO.fullmatch(self.texto, *self._linhas[n])
        return m[1] if m else None

    def achar(self, copia, inteira=False):
        """{onde a opção copiada pelo modelo começa: onde acaba}: vazio se ela não está no texto, e mais de um se não dá para saber qual é.
        `inteira`: só vale o que é uma opção do começo ao fim."""
        copia = _minusculas(_juntar(copia))
        sem_rotulo = COM_SINAL.sub("", copia, count=1) if COM_SINAL.match(copia) else copia
        for procurada in dict.fromkeys(c for c in (copia, copia.strip(PONTUACAO), sem_rotulo, sem_rotulo.strip(PONTUACAO)) if c):
            borda = lambda c, sinal: rf"(?{sinal}\w)" if re.match(r"\w", c) else ""  # noqa: E731
            achados = [self._lugar(m.start(), m.end()) for m in re.finditer(borda(procurada[0], "<!") + re.escape(procurada) + borda(procurada[-1], "!"), self._busca)]
            if achados:  # o que está escrito como uma opção vale mais do que as mesmas palavras no enunciado
                melhor = min(como for como, _, _ in achados)
                return {} if inteira and melhor > (0, 1) else {inicio: fim for como, inicio, fim in achados if como == melhor}
        return {}

    def _lugar(self, inicio, fim):
        """(quanto o trecho não parece uma opção, onde ela começa sem o rótulo, onde acaba)."""
        sozinho = inicio in {i for i, _ in self._linhas} or self._antes.get(inicio, (0, 0, False))[2]
        while inicio in self._rotulos and self._rotulos[inicio][0] < fim:
            inicio = self._rotulos[inicio][0]
        comeco = 0 if sozinho else 1 if inicio in self._antes else 2
        ultima = next(n for n, (_, f) in enumerate(self._linhas) if fim <= f)
        if self._linhas[ultima][0] > inicio and self._rotulo_da_linha(ultima):  # `High heels` e, na linha de baixo, `1`
            fim = self._linhas[ultima - 1][1]
        resto = fim
        while resto < len(self.texto) and resto not in self._fins and self.texto[resto] in PONTUACAO:
            resto += 1
        return (2, 0) if comeco == 2 else (int(resto not in self._fins), comeco), inicio, fim

    def rotular(self, inicios):
        """{onde a opção começa: (o rótulo ou "", onde o texto dela começa)}: um `A` ou um número sem sinal só é rótulo quando as opções formam a sequência."""
        linha_de = {i: next(n for n, (_, f) in enumerate(self._linhas) if i < f) for i in inicios}
        com_sinal, sem_sinal, proprio = {}, {}, {}
        for i in inicios:
            antes = i
            if self._antes.get(antes, (0, "", True))[2] is False:
                antes, sem_sinal[i], _ = self._antes[antes]
            if antes in self._antes and self._antes[antes][1]:
                com_sinal[i] = self._antes[antes][1]
            if rotulo := self._rotulo_da_linha(linha_de[i]):  # a opção é só a letra, como as de um desenho
                proprio[i] = rotulo
        ao_lado = [{i: r for i in inicios if i not in proprio and (r := self._rotulo_da_linha(linha_de[i] + lado))} for lado in (-1, 1)]
        certos = [r for r in (sem_sinal, *ao_lado) if _em_sequencia([r[i] for i in sorted(r)])]
        rotulos = max(certos, key=len, default={}) | com_sinal | proprio
        letras = sem_sinal in certos and not any(map(str.isdigit, sem_sinal.values()))  # em `2 dias` o número é da opção
        return {i: (rotulos.get(i, ""), i if i not in sem_sinal or letras else self._antes[i][0]) for i in inicios}


def _em_sequencia(rotulos):
    """A, B, C ou 1, 2, 3: ao menos dois, do primeiro em diante."""
    valores = [int(r) if r.isdigit() else ord(r.lower()) - ord("a") + 1 for r in rotulos]
    return len(valores) > 1 and valores[0] == 1 and all(b == a + 1 for a, b in pairwise(valores)) and len({r.isdigit() for r in rotulos}) == 1


def escolher(lido, listas, escolhidas, quantas=None, com_posicao=False):
    """O que cada resposta escolheu: {"posicao", "rotulo", "texto"} ou a Duvida dela. `listas` e `escolhidas`: as opções e a escolhida que cada
    resposta copiou do texto `lido`. Só é opção a que está em duas das listas (com uma resposta só, na dela). `quantas`: as opções que o usuário disse haver.
    `com_posicao`: a posição vai ser usada, então nenhuma opção pode estar em lugar incerto."""
    questao = Questao(lido)
    achadas = [[questao.achar(o) for o in lista] for lista in listas]
    votos = Counter(lugares for lista in achadas for lugares in {frozenset(o) for o in lista if o})
    opcoes = [lugares for lugares, n in votos.items() if n >= min(2, len(listas))]
    certas = sorted(i for lugares in opcoes if len(lugares) == 1 for i in lugares)
    geral = None
    if len(opcoes) < 2:
        geral = "as opções não foram achadas no texto"
    elif quantas and len(opcoes) != quantas:
        geral = f"a questão tem {quantas} opções, e foram achadas {len(opcoes)}"
    elif com_posicao and len(certas) < len(opcoes):
        geral = "uma opção aparece em mais de um lugar, e a posição não é segura"
    rotulos = questao.rotular(certas)
    fins = {}
    for o in [o for lista in achadas for o in lista] + [questao.achar(e) for e in escolhidas]:
        if len(o) == 1:
            [(inicio, fim)] = o.items()
            fins.setdefault(inicio, Counter())[fim] += 1

    def escolher_uma(escolhida):
        lugares, m = questao.achar(escolhida), SO_ROTULO.fullmatch(_juntar(escolhida))
        if m and not questao.achar(escolhida, inteira=True).keys() & set(certas):  # `d`: só o rótulo dela
            lugares = dict.fromkeys(i for i, (rotulo, _) in rotulos.items() if rotulo.lower() == m[1].lower())
        if not lugares:
            return Duvida(f"a opção “{_juntar(escolhida)[:120]}” não está no texto lido")
        if len(lugares) > 1:
            return Duvida(f"a opção “{_juntar(escolhida)[:120]}” aparece em mais de um lugar")
        [inicio] = lugares
        if inicio not in certas:
            return Duvida(f"“{_juntar(escolhida)[:120]}” não está entre as opções da questão")
        rotulo, comeco = rotulos[inicio]
        fim = max(fins[inicio], key=lambda f: (fins[inicio][f], f))
        return {"posicao": certas.index(inicio) + 1, "rotulo": rotulo, "texto": questao.texto[comeco:fim].rstrip(PONTUACAO)}

    return [Duvida(geral) if geral else escolher_uma(e) for e in escolhidas]
