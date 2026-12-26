"""O Testar do bloco AI no editor: pergunta como a execução perguntaria e conta o que veio, sem mudar variáveis nem seguir por um ramo."""

from clicker_bot.ai import como_dado, pedido, VEZES
from clicker_bot.conferencia import conferir_lido, decidir, Duvida, ler_resposta
from clicker_bot.motor import PrazoEsgotado, TextoLongo
from clicker_bot.numeros import formato_do_texto
from clicker_bot.regras import formato_de, tipo_de
from clicker_bot.transcricao import LIMITE, PERGUNTA, sem_latex


def testar(motor, transcritor, ai, bloco, variaveis, texto, imagem, interromper):
    """{"respostas": [{"valores": [[variável, valor]], "motivo", "problema"}], "ramo", "porque"} do `bloco` com o `texto` ou, se veio uma
    `imagem` (PNG), com o que o `transcritor` ler nela, que vai em "lido". `ai`: (arquivos, {se raciocina: opções}) do modelo em uso.
    Lança Interrompido, ou RuntimeError se não deu para testar."""
    minutos, lido = bloco["prazo"] // 60, {}
    if imagem:
        try:
            texto, _ = motor.perguntar(transcritor, PERGUNTA, imagem, bloco["prazo"], interromper)
        except PrazoEsgotado:
            raise RuntimeError(f"o texto da área não chegou em {minutos} min") from None
        texto = sem_latex(texto).strip()[:LIMITE]
        lido = {"lido": texto}
    por_nome = {v["nome"].casefold(): v for v in variaveis}
    da_resposta = {r["variavel"]: por_nome[r["variavel"].casefold()] for r in bloco["resposta"]}
    respostas, ramo, porque = [], "duvida", ""
    try:
        conferir_lido(texto)
        instrucao, esquema = pedido(bloco, da_resposta)
        arquivos, raciocinio = ai
        vezes = VEZES if bloco["conferir"] else 1
        vieram = motor.responder(arquivos, instrucao, como_dado(texto), esquema, raciocinio[bloco["raciocinio"]], vezes, bloco["prazo"], interromper)
        respostas = [_contar(bloco, resposta, da_resposta, texto) for resposta in vieram]
        iguais = decidir(bloco, vieram, da_resposta, texto)[2]
        ramo, porque = "respondeu", f"a mais votada, {iguais} de {vezes}" if iguais < vezes else ""
    except Duvida as duvida:
        porque = str(duvida)
    except TextoLongo:
        porque = "o texto é longo demais para o modelo"
    except PrazoEsgotado:
        porque = f"a resposta não chegou em {minutos} min"
    return lido | {"respostas": respostas, "ramo": ramo, "porque": porque}


def _contar(bloco, resposta, variaveis, lido):
    try:
        valores, motivo, faltam = ler_resposta(bloco, resposta, variaveis, lido)
    except Duvida as duvida:
        return {"valores": [], "motivo": duvida.motivo, "problema": str(duvida)}
    return {"valores": [[nome, _mostrar(variaveis[nome], *valor)] for nome, valor in valores.items()], "motivo": motivo, "problema": "faltam dados no texto" if faltam else ""}


def _mostrar(v, valor, escrito):
    """O valor como a variável o mostraria."""
    if formato_de(v) == "auto":
        v = v | {"formato_atual": formato_do_texto(escrito)}
    return tipo_de(v)[1](valor)
