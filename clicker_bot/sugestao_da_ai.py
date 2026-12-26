"""A sugestão do Livre: do objetivo que o usuário descreve, um contexto e as variáveis da resposta, propostos pelo próprio modelo em uso. Nada muda sem ele aceitar."""

import json
import re

from clicker_bot.ai import encaixar, MAX_CONTEXTO, MAX_DESCRICAO, objeto, PRAZO
from clicker_bot.motor import PrazoEsgotado

MAX_OBJETIVO = 1000
MAX_VARIAVEIS = 6
TIPOS = {"texto": "string", "inteiro": "int", "decimal": "double", "data": "date", "hora": "time"}  # o que o modelo escolhe -> o tipo do app
INSTRUCAO = (
    "O usuário monta automações e quer que uma AI leia um texto da tela e preencha variáveis. A mensagem dele é o objetivo. Escreva em contexto uma instrução "
    "clara e curta para essa AI, dizendo o que é o texto, o que achar nele e quando avisar que faltam dados. Não fale de variáveis, tipos, JSON nem null: disso cuida o app. "
    "Em variaveis, liste só as necessárias: nome curto, sem espaços nem acentos, tipo e descricao do que entra nela. "
    "O tipo é decimal para preços e valores, inteiro para quantidades e contagens, data para datas, hora para horários e texto só para o resto. "
    "Se o objetivo for vago demais, escreva em pergunta o que falta saber; senão, deixe pergunta vazia."
)
ESQUEMA = objeto({
    "pergunta": {"type": "string", "maxLength": 200},
    "contexto": {"type": "string", "maxLength": 700},
    "variaveis": {"type": "array", "minItems": 1, "maxItems": MAX_VARIAVEIS, "items": objeto({
        "nome": {"type": "string", "pattern": "^[a-z][a-z0-9_]{0,30}$"}, "tipo": {"enum": list(TIPOS)}, "descricao": {"type": "string", "maxLength": 150},
    })},
})  # fmt: skip
DA_FORMA = re.compile(r"\b(?:null|nul[oa]s?|json|strings?|integers?|int|float|double|boolean[oa]?|true|false)\b", re.I)  # a forma da resposta é do app


def ler_sugestao(resposta, variaveis, ler=None):
    """A sugestão pronta para mostrar: {"pergunta", "contexto", "resposta": [{"variavel", "descricao"}], "novas": as variáveis a criar, "trocadas":
    {nome de agora: nome que já era de outra}}. `variaveis`: as do fluxo; `ler`: a que o bloco lê, que não recebe resposta. Lança ValueError se ela não serve."""
    try:
        dados = json.loads(resposta)
        pergunta, contexto = dados["pergunta"].strip(), dados["contexto"].strip()
        sugeridas = [(v["nome"], TIPOS[v["tipo"]], v["descricao"].strip()[:MAX_DESCRICAO]) for v in dados["variaveis"]]
        if not 1 <= len(sugeridas) <= MAX_VARIAVEIS or any(not re.fullmatch(r"[a-z][a-z0-9_]{0,30}", nome) for nome, *_ in sugeridas):
            raise ValueError
    except (ValueError, KeyError, TypeError, AttributeError):
        raise ValueError("a sugestão veio fora da forma pedida") from None
    contexto = " ".join(frase for frase in re.split(r"(?<=[.!?])\s+", contexto) if not DA_FORMA.search(frase))[:MAX_CONTEXTO]
    if not contexto:
        raise ValueError("a sugestão veio sem contexto")
    nomes, novas, trocadas = encaixar([(nome, tipo) for nome, tipo, _ in sugeridas], variaveis, ler)
    resposta = [{"variavel": nome, "descricao": descricao} for nome, (_, _, descricao) in zip(nomes, sugeridas)]
    return {"pergunta": pergunta, "contexto": contexto, "resposta": resposta, "novas": novas, "trocadas": trocadas}


def sugerir(motor, ai, objetivo, variaveis, ler, interromper):
    """A sugestão para o `objetivo`. `ai`: (arquivos, {se raciocina: opções}) do modelo em uso. Lança Interrompido, ou RuntimeError ou ValueError se não deu."""
    arquivos, raciocinio = ai
    try:
        [resposta] = motor.responder(arquivos, INSTRUCAO, objetivo, ESQUEMA, raciocinio[False], 1, PRAZO[0], interromper)
    except PrazoEsgotado:
        raise RuntimeError(f"a resposta não chegou em {PRAZO[0] // 60} min") from None
    return ler_sugestao(resposta, variaveis, ler)
