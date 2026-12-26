"""A execução de uma gravação ou de um fluxo: a fila de blocos rodando numa thread, com o estado dela."""

import re
import shutil
import struct
from contextlib import suppress
from decimal import Decimal, localcontext
from itertools import count
from pathlib import Path
from random import randint, randrange
from threading import Event, Thread
from types import SimpleNamespace

from clicker_bot.ai import como_dado, pedido, VEZES
from clicker_bot.conferencia import comeco_de, conferir_lido, decidir, Duvida, sem_espacos_extras
from clicker_bot.contas import calcular, ErroNaConta, formatos_dos_numeros
from clicker_bot.motor import Interrompido, PrazoEsgotado, TextoLongo
from clicker_bot.numeros import como_decimal, EXATO, formato_do_resultado, formato_do_texto, LIMITE_COM_FORMATO
from clicker_bot.regras import (
    AGORA, ARRAYS, CAMPOS_DE_VALOR, casas_de, com_condicoes_proprias, com_lacos_proprios, com_valores_proprios, CONDICOES, ERROS_DE_LEITURA, escrever_json,
    identidade, formato_de, itens_do_array, JUNCOES, ler_fluxo, LIMITE_DE_VARIAVEL, marcada_na_tela, motivo_das_condicoes, motivo_dos_lacos, motivo_dos_valores, NUMERICOS, o_que_transcreve, OPERADORES,
    PRIMEIRO_DIA, TAMANHO_DO_PROCURADO, tipo_de, TIPOS_DE_VARIAVEL, ULTIMO_DIA, UNIDADES, USO_DE_VARIAVEL,
)
from clicker_bot.transcricao import LIMITE, PERGUNTA, sem_latex

PRINTS = ("Clicker-Bot", "Prints")  # em Documentos: o app nunca apaga essa pasta
TECLAS_ESTENDIDAS = {*range(0x21, 0x29), 0x2D, 0x2E}  # PgUp a Seta baixo, Insert e Delete: o Windows só as distingue do teclado numérico com o bit de estendida
VK_RETURN = 0x0D
VK_PACKET = 0xE7  # o `vk` de uma etapa que o dispositivo digita como Unicode, com o caractere em `scan`
MODIFICADOR_DA_TECLA = {"ctrl": 0xA2, "alt": 0xA4, "shift": 0xA0}
PROIBIDO_EM_ARQUIVO = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
TOLERANCIA_DA_IMAGEM = 10  # quanto cada canal de um pixel pode diferir da referência e ainda valer como igual
ESPERA_DO_LACO = 0.5  # segundos entre os testes de um "Repetir até" de corpo vazio


def sortear(v):
    """Um valor ao acaso entre o mínimo e o máximo (incluídos); a double, com as casas dela."""
    escala = 10 ** casas_de(v) if v["tipo"] == "double" else 1
    with localcontext(EXATO):
        n = randint(round(v["minimo"] * escala), round(v["maximo"] * escala))
        if formato_de(v) != "numero":
            return Decimal(n) / escala
    return n / escala if escala > 1 else n


def valor_de_trabalho(v, bruto):
    """Um item de array no jeito de trabalho da variável `v` que o percorre: no formato Número, int ou float; nos outros, Decimal."""
    if v["tipo"] not in NUMERICOS:
        return TIPOS_DE_VARIAVEL[v["tipo"]][3](bruto)
    valor = como_decimal(bruto)
    return valor if formato_de(v) != "numero" else int(valor) if v["tipo"] == "int" else float(valor)


def com_valores_de_trabalho(v, agora):
    """A variável pronta para executar: valores no formato de trabalho de cada tipo ("hoje" e "agora" lidos de `agora`) e o passo da hora em segundos."""
    ler = tipo_de(v)[3]
    palavra, formato = AGORA.get(v["tipo"], (None, None))
    pronta = v | {k: ler(agora.strftime(formato) if v[k] == palavra else v[k]) for k in CAMPOS_DE_VALOR if v.get(k) is not None}
    if formato_de(v) != "numero" and "passo" in v:
        pronta["passo"] = ler(v["passo"])
    return pronta | {"passo": pronta["passo"] * UNIDADES[pronta.pop("unidade")]} if "unidade" in pronta else pronta


def item_atual(v):
    """O item do array na posição da variável que o percorre; no Auto, ela passa a mostrá-lo no formato em que foi escrito."""
    if "formatos" in v:
        v["formato_atual"] = v["formatos"][v["indice"]]
    return v["itens"][v["indice"]]


def valor_inicial(v):
    if v["regra"] == "percorrer":  # `indice`: a posição no array, guardada na cópia de trabalho da execução
        v["indice"] = {"progressivo": 0, "regressivo": len(v["itens"]) - 1, "aleatorio": randrange(len(v["itens"]))}[v["ordem"]]
        return item_atual(v)
    return sortear(v) if v["regra"] == "aleatorio" else v["valor"] if v["regra"] == "fixo" else v["inicial"]


def proximo_valor(v, atual):
    """O valor que o "Próximo valor" dá à variável `v` que vale `atual`: passou do limite, volta ao inicial."""
    if v["regra"] == "percorrer":
        n = len(v["itens"])
        v["indice"] = randrange(n) if v["ordem"] == "aleatorio" else (v["indice"] + (1 if v["ordem"] == "progressivo" else -1)) % n
        return item_atual(v)
    if v["regra"] == "fixo":
        return atual
    if v["regra"] == "aleatorio":
        return sortear(v)
    sobe = v["regra"] == "progressivo"
    with localcontext(EXATO):
        novo = round(atual + v["passo"] if sobe else atual - v["passo"], casas_de(v))  # arredondar nas casas tira o erro do ponto flutuante; no inteiro, não muda nada
    passou = v["limite"] is not None and (novo > v["limite"] if sobe else novo < v["limite"])
    passou = passou or v["tipo"] == "date" and not PRIMEIRO_DIA <= novo <= ULTIMO_DIA  # o dd/mm/aa só diz o ano de 2000 a 2099
    return v["inicial"] if passou else novo % 86400 if v["tipo"] == "time" else novo  # a hora dá a volta no dia


def achar_texto(linhas, texto):
    """O centro do retângulo que junta as palavras da primeira ocorrência de `texto` nas linhas do OCR (em ordem de leitura), numa linha só e
    sem diferenciar maiúsculas nem espaços extras; None se não achar. Cada linha é uma lista de palavras (texto, x, y, largura, altura)."""
    procurado = sem_espacos_extras(texto)
    for linha in linhas:
        palavras = [(t, p[1:]) for p in linha if (t := sem_espacos_extras(p[0]))]  # uma palavra só de espaços sobraria como espaço duplo
        inicio = " ".join(t for t, _ in palavras).find(procurado)
        if inicio < 0:
            continue
        caixas, pos = [], 0
        for t, caixa in palavras:
            if pos < inicio + len(procurado) and pos + len(t) > inicio:
                caixas.append(caixa)
            pos += len(t) + 1
        x0, y0 = min(c[0] for c in caixas), min(c[1] for c in caixas)
        x1, y1 = max(c[0] + c[2] for c in caixas), max(c[1] + c[3] for c in caixas)
        return (x0 + x1) // 2, (y0 + y1) // 2
    return None


class LimiteDoLaco(Exception):
    """Um "Repetir até" chegou ao limite sem as condições darem verdadeiro."""


class ErroNoFluxo(RuntimeError):
    """Um erro que já diz em qual fluxo de dentro aconteceu."""


class Execucao:
    """Roda a fila de blocos de `App._preparar` e guarda o estado da execução: as variáveis, os prints temporários e a pilha de fluxos.
    A App só a começa, pede para parar ou avançar e recebe o "fim". Sem os argumentos depois do `dispositivo`, serve só para avaliar
    uma condição que não depende da execução (o "Testar agora" do editor)."""

    def __init__(self, dispositivo, ao_terminar=None, registro=None, em_fluxo=False, nome=None, pausa=lambda: 0, abrir=None, fluxos=None, pontos=None, temporarios=None, documentos=None, motor=None, transcritor=None, ai=None):
        self._dispositivo = dispositivo
        self._ao_terminar = ao_terminar  # recebe o que vai no evento "fim"
        self._registro = registro  # o do histórico
        self._em_fluxo, self._nome_em_execucao = em_fluxo, nome
        self._pausa = pausa  # lida a cada bloco: a pausa salva durante a execução vale a partir do próximo
        self._abrir = abrir  # `App._abrir`: confere e abre o fluxo de dentro na hora de entrar nele
        self._fluxos, self._pontos = fluxos, pontos  # a pasta dos fluxos (e das imagens deles) e a dos pontos de parada
        self._temporarios, self._documentos = temporarios, documentos  # a pasta dos prints temporários; None: a Documentos do usuário
        self._motor, self._transcritor = motor, transcritor  # quem lê o que o Transcrever pede, e os arquivos do modelo dele
        self._ai = ai  # (os arquivos do modelo em uso no bloco AI, as opções dele {se raciocina: opções}), ou None
        # `_interromper` também acorda a espera quando o usuário avança; `_parar` diz qual dos dois foi.
        self._parar, self._interromper = Event(), Event()
        self._variaveis, self._prints, self._numeros = {}, {}, count()  # prints: nome -> (arquivo, quando), só do fluxo que está executando
        self._thread = None

    def comecar(self, passos, repeticao, tempo, janela=None, agendado=None, ponto=None, comeco=(0, 0), variaveis=()):
        """Roda numa thread. `janela`: o Future da página, que a execução espera sair da frente; `agendado`: o texto que identifica o agendamento,
        se for um; `ponto`: o arquivo do ponto de parada, e `comeco`: (bloco, repetição) de onde começar; `variaveis`: as do fluxo."""
        self._thread = Thread(target=self._rodar, args=(passos, repeticao, tempo, janela, agendado, ponto, comeco, variaveis), daemon=True)
        self._thread.start()

    def parar(self):
        self._parar.set()  # antes: quem acorda por `_interromper` já enxerga o `_parar`
        self._interromper.set()

    def avancar(self):
        """Encerra o bloco atual do fluxo e segue para o próximo. Fora de um fluxo, não faz nada."""
        if self._em_fluxo:
            self._interromper.set()

    def join(self):
        self._thread.join()

    def _rodar(self, passos, repeticao, tempo, janela, agendado, ponto, comeco, variaveis):
        # A espera desiste ao parar: fechar() ocupa a thread de que a janela precisa para sair da frente.
        while janela and not janela.done() and not self._parar.wait(0.01):
            pass
        presas, aviso, registro = {}, {}, self._registro
        resolucao = self._dispositivo.resolucao()
        resultado, motivo = "terminou", None
        try:
            self._tocar(passos, repeticao, tempo, presas, ponto, comeco, variaveis)
            if self._parar.is_set():
                resultado = "interrompida"
            elif ponto:  # só o fim normal (também pelo tempo) apaga; parar e erro deixam o ponto
                with suppress(OSError):
                    ponto.unlink()
        except Exception as erro:
            aviso = {"aviso": f"{agendado or 'A execução'} parou por um erro: {erro}"}
            resultado, motivo = "erro", str(erro)
        self._soltar(presas)
        if self._motor:
            with suppress(Exception):
                self._motor.fechar()  # o modelo só ocupa a memória durante a execução
        shutil.rmtree(self._temporarios, ignore_errors=True)
        if self._dispositivo.resolucao() != resolucao:  # terminou, parou, deu erro ou o app está fechando
            with suppress(Exception):
                self._dispositivo.restaurar_resolucao()
        if registro:
            registro.terminar(resultado, motivo)
        self._ao_terminar(aviso | ({"agendado": True} if agendado else {}))

    def _soltar(self, presas):
        for etapa in presas.values():
            with suppress(Exception):  # um soltar que falha não pode impedir os outros
                self._dispositivo.enviar(etapa | {"pressionar": False})
        presas.clear()

    def _tocar(self, passos, repeticao, tempo, presas, ponto=None, comeco=(0, 0), variaveis=()):
        """`passos`: a fila de blocos de `com_dados`. Cada ciclo começa no fim previsto do anterior, sem acumular atraso.
        Com `tempo` (segundos), nenhum ciclo novo começa depois dele, contado do início pelo relógio do dispositivo.
        Com `ponto` (arquivo), ao começar cada bloco da fila guarda onde está; `comeco`: (bloco, repetição) por onde começar."""
        self._variaveis, self._prints = self._variaveis_de(variaveis), {}
        inicio = self._dispositivo.agora()
        ex = SimpleNamespace(parar=self._parar, interromper=self._interromper, presas=presas, inicio=inicio, limite=tempo and inicio + tempo, avancou=False, ate=0, pilha=[self._nome_em_execucao] if self._em_fluxo else [])
        primeiro, repeticao_inicial = comeco
        for n in count(repeticao_inicial) if repeticao is None else range(repeticao_inicial, repeticao):
            for i, bloco in enumerate(passos):
                if n == repeticao_inicial and i < primeiro:
                    continue
                if ex.avancou:
                    self._depois_de_avancar(ex)
                if ponto:
                    with suppress(OSError):  # sem o ponto a execução segue; só não dá para continuar depois
                        self._pontos.mkdir(exist_ok=True)
                        escrever_json(ponto, {"bloco": i, "repeticao": n})
                if self._bloco(bloco, ex):
                    return

    def _variaveis_de(self, variaveis):
        """As variáveis de um fluxo prontas para a execução, cada uma no valor inicial; o valor segue entre as repetições."""
        por_nome = {v["nome"].casefold(): v for v in variaveis}
        def pronta(v):  # "hoje" e "agora": o relógio de agora, lido uma vez; os arrays só valem pelos itens de quem os percorre
            auto = formato_de(v) == "auto"
            extra = {}
            if v["regra"] == "percorrer":
                itens = itens_do_array(por_nome[v["array"].casefold()], por_nome)
                extra = {"itens": [valor_de_trabalho(v, i) for i in itens]} | ({"formatos": [formato_do_texto(i) for i in itens]} if auto else {})
            elif auto:
                extra = {"formato_atual": formato_do_texto(next(v[k] for k in ("valor", "inicial", "minimo") if k in v))}
            return com_valores_de_trabalho(v, self._dispositivo.hora()) | extra

        prontas = [pronta(v) for v in variaveis if v["regra"] not in ARRAYS]
        return {v["nome"].casefold(): [v, valor_inicial(v)] for v in prontas}

    def _depois_de_avancar(self, ex):
        """O bloco seguinte a um avançar só começa quando o usuário solta o atalho; se não há seguinte, não espera."""
        ex.avancou = False
        self._soltar(ex.presas)
        self._dispositivo.esperar_soltar(ex.interromper)
        ex.inicio = self._dispositivo.agora()

    def _bloco(self, bloco, ex):
        """Executa um bloco. Devolve True se a execução acabou (parada ou tempo de execução esgotado)."""
        if bloco["tipo"] == "gravacao":
            return self._gravacao(bloco, ex) or self._pausar(ex)
        if ex.parar.is_set() or ex.limite and self._dispositivo.agora() >= ex.limite:
            return True
        if bloco["tipo"] == "decisao":
            return self._decisao(bloco, ex)
        if bloco["tipo"] == "ai":
            return self._interpretar(bloco, ex)
        if bloco["tipo"] == "repetir":
            return self._repetir(bloco, ex)
        if bloco["tipo"] == "repetir_ate":
            return self._repetir_ate(bloco, ex)
        if bloco["tipo"] == "fluxo":
            return self._fluxo(bloco, ex)
        if bloco["tipo"] == "esperar":
            self._dispositivo.esperar(self._dispositivo.agora() + bloco["segundos"], ex.interromper)
            ex.avancou = ex.interromper.is_set()  # o avançar encerra a espera
        else:
            getattr(self, f"_acao_{bloco['tipo']}")(bloco, ex)
        ex.interromper.clear()  # um avançar fora de uma espera não faz nada; só depois confere `_parar`: um parar simultâneo acende o evento de novo
        ex.inicio = self._dispositivo.agora()  # a gravação seguinte não corre atrás do tempo gasto aqui
        return ex.parar.is_set() or bloco["tipo"] != "esperar" and self._pausar(ex)  # o "Esperar" já é uma pausa

    def _pausar(self, ex):
        """A pausa ao fim de um bloco de fluxo; um avançar a encerra, e depois do avançar de uma gravação ela não acontece. Devolve True se a execução parou."""
        pausa = self._pausa()
        if not self._em_fluxo or not pausa or ex.avancou:
            return False
        self._dispositivo.esperar(self._dispositivo.agora() + pausa, ex.interromper)
        if ex.interromper.is_set():  # o avançar encerra só a pausa: no "Repetir até", `ex.avancou` encerraria o laço
            ex.interromper.clear()  # só depois confere `_parar`: um parar simultâneo acende o evento de novo
            if ex.parar.is_set():
                return True
            self._dispositivo.esperar_soltar(ex.interromper)  # o bloco seguinte só começa quando o usuário solta o atalho
            ex.interromper.clear()
            if ex.parar.is_set():
                return True
        ex.inicio = self._dispositivo.agora()  # a gravação seguinte não corre atrás da pausa
        return False

    def _fluxo(self, bloco, ex):
        """Roda o fluxo de dentro uma vez, lido agora, com as variáveis dele. Um erro lá dentro diz o fluxo. Devolve True se a execução acabou."""
        nome = bloco["nome"]
        if nome.casefold() in (n.casefold() for n in ex.pilha):
            raise RuntimeError(f"Um fluxo não pode conter a si mesmo: {' › '.join([*ex.pilha, nome])}.")
        try:
            fluxo = ler_fluxo(self._fluxos / f"{nome}.json")
        except FileNotFoundError:
            raise RuntimeError(f'O fluxo "{nome}" não existe mais.') from None
        except ERROS_DE_LEITURA:
            raise RuntimeError(f'O fluxo "{nome}" está danificado.') from None
        passos, aviso = self._abrir(nome, fluxo, ex.pilha)  # a reserva: o arquivo pode ter mudado depois da conferência do começo
        if aviso:
            raise ErroNoFluxo(aviso)  # o aviso já diz o fluxo
        variaveis = fluxo.get("variaveis", [])
        if "valores" in bloco:  # o fluxo de dentro pode ter mudado fora do app desde que o bloco foi salvo
            if motivo := motivo_dos_valores(bloco["valores"], variaveis):
                raise ErroNoFluxo(f'Valores próprios do fluxo "{nome}": {motivo}')
            variaveis = com_valores_proprios(variaveis, bloco["valores"])
        if "lacos" in bloco:
            if motivo := motivo_dos_lacos(bloco["lacos"], fluxo["blocos"]):
                raise ErroNoFluxo(f'Valores próprios do fluxo "{nome}": {motivo}')
            passos = com_lacos_proprios(passos, bloco["lacos"])
        if "imagens" in bloco:
            if motivo := motivo_das_condicoes(bloco["imagens"], fluxo["blocos"]):
                raise ErroNoFluxo(f'Valores próprios do fluxo "{nome}": {motivo}')
            passos = com_condicoes_proprias(passos, bloco["imagens"], self._fluxos / ex.pilha[-1])  # as imagens ficam com o fluxo que tem o bloco
        registro, fora, prints_fora = self._registro, self._variaveis, self._prints
        if registro:
            registro.fluxo(nome)
        ex.pilha.append(nome)
        self._variaveis, self._prints = self._variaveis_de(variaveis), {}
        try:
            return self._fila(passos, ex)
        except ErroNoFluxo:  # só o fluxo mais de dentro
            raise
        except Exception as erro:
            raise ErroNoFluxo(f'No fluxo "{nome}": {erro}') from erro
        finally:
            ex.pilha.pop()
            for foto in self._prints.values():
                foto[0].unlink(missing_ok=True)
            self._variaveis, self._prints = fora, prints_fora
            if registro:
                registro.sair_do_fluxo()
            ex.inicio = self._dispositivo.agora()

    def _decisao(self, bloco, ex):
        """Avalia as condições, anota a decisão no histórico e executa o ramo escolhido. Devolve True se a execução acabou."""
        verdadeiro = JUNCOES[bloco["juncao"]](self.avaliar(c) for c in bloco["condicoes"])
        ramo = "entao" if verdadeiro else "senao"
        if self._registro:
            juntar = f" {bloco['juncao']} "
            texto = juntar.join(CONDICOES[c["tipo"]][2](c) for c in bloco["condicoes"])
            self._registro.decisao(texto, verdadeiro, ramo)
        ex.inicio = self._dispositivo.agora()  # a gravação seguinte não corre atrás do tempo gasto aqui
        return self._fila(bloco[ramo], ex)

    def _interpretar(self, bloco, ex):
        """O bloco AI: pergunta ao modelo, preenche as variáveis e segue por RESPONDEU ou EM DÚVIDA. O avançar o encerra sem seguir por nenhum. Devolve True se a execução acabou."""
        dispositivo, lido = self._dispositivo, self._variaveis[bloco["ler"].casefold()][1]
        resto = ex.limite - dispositivo.agora() if ex.limite else bloco["prazo"]
        variaveis = {r["variavel"]: self._variaveis[r["variavel"].casefold()][0] for r in bloco["resposta"]}
        try:
            conferir_lido(bloco, lido)
            instrucao, esquema = pedido(bloco, variaveis)
            arquivos, raciocinio = self._ai
            vezes = VEZES if bloco["conferir"] else 1
            respostas = self._motor.responder(
                arquivos, instrucao, como_dado(bloco, lido), esquema, raciocinio[bloco["raciocinio"]], vezes, min(resto, bloco["prazo"]), ex.interromper
            )
            valores, motivo, iguais = decidir(bloco, respostas, variaveis, lido)
        except Interrompido:
            ex.interromper.clear()  # só depois confere `_parar`: um parar simultâneo acende o evento de novo
            ex.avancou = not ex.parar.is_set()
            ex.inicio = dispositivo.agora()
            return ex.parar.is_set()
        except Duvida as duvida:
            ramo, conta, motivo = "duvida", str(duvida), duvida.motivo
        except TextoLongo:
            ramo, conta, motivo = "duvida", "o texto é longo demais para o modelo", ""
        except PrazoEsgotado:
            if resto < bloco["prazo"]:  # acabou o tempo de execução, não o prazo do bloco
                dispositivo.esperar(ex.limite, ex.interromper)
                return True
            ramo, conta, motivo = "duvida", f"a resposta não chegou em {bloco['prazo'] // 60} min", ""
        except RuntimeError as erro:
            raise RuntimeError(f"AI: {erro}") from erro
        else:
            contas = []
            for nome, (valor, escrito) in valores.items():
                v = variaveis[nome]
                if formato_de(v) == "auto":
                    v["formato_atual"] = formato_do_texto(escrito)
                self._variaveis[nome.casefold()][1] = valor
                contas.append(f"{nome} = {comeco_de(valor) if v['tipo'] == 'string' else tipo_de(v)[1](valor)}")
            ramo, conta = "respondeu", "; ".join(contas)
            if iguais < vezes:
                conta += f" (a mais votada, {iguais} de {vezes})"
        if self._registro:
            seguiu = {"respondeu": "RESPONDEU", "duvida": "EM DÚVIDA"}[ramo]
            self._registro.ai(f"AI: {conta} → {seguiu}.{motivo and f' Motivo: {motivo}'}", ramo)
        ex.interromper.clear()  # um avançar que chegou junto da resposta não encerra o primeiro bloco do ramo
        ex.inicio = dispositivo.agora()  # a gravação seguinte não corre atrás do tempo gasto aqui
        return ex.parar.is_set() or self._fila(bloco[ramo], ex)

    def _fila(self, blocos, ex):
        """Executa a fila de dentro de um bloco. Devolve True se a execução acabou."""
        for filho in blocos:
            if ex.avancou:
                if ex.ate:  # o avançar encerra o "Repetir até" em que está: o resto do corpo não roda
                    return False
                self._depois_de_avancar(ex)
            if self._bloco(filho, ex):
                return True
        return False

    def _repetir(self, bloco, ex):
        for _ in range(bloco["vezes"]):
            if self._fila(bloco["blocos"], ex):
                return True
            if ex.avancou and ex.ate:
                break
        return False

    def _repetir_ate(self, bloco, ex):
        ex.ate += 1
        try:
            fim = self._voltas_do_repetir_ate(bloco, ex)
        finally:
            ex.ate -= 1
        if ex.avancou and ex.ate:  # o avançar valeu só para este; um "Repetir até" de fora segue
            self._depois_de_avancar(ex)
        return fim

    def _voltas_do_repetir_ate(self, bloco, ex):
        """Testa as condições antes de cada volta e sai quando dão verdadeiro. Com o corpo vazio, testa no máximo duas vezes por segundo.
        O limite atingido para a execução com erro. Devolve True se a execução acabou."""
        dispositivo, registro, limite = self._dispositivo, self._registro, bloco["limite"] or {}
        inicio, voltas = dispositivo.agora(), 0
        texto = f" {bloco['juncao']} ".join(CONDICOES[c["tipo"]][2](c) for c in bloco["condicoes"])
        while True:
            if ex.parar.is_set() or ex.limite and dispositivo.agora() >= ex.limite:
                return True
            testou = dispositivo.agora()
            if JUNCOES[bloco["juncao"]](self.avaliar(c) for c in bloco["condicoes"]):
                registro and registro.laco(f"Repetir até {texto}: saiu depois de {voltas} volta(s)")
                return False
            if "voltas" in limite and voltas >= limite["voltas"]:
                motivo = f"o \"Repetir até {texto}\" chegou ao limite de {limite['voltas']} volta(s) sem as condições darem verdadeiro"
            elif "segundos" in limite and dispositivo.agora() - inicio >= limite["segundos"]:
                motivo = f"o \"Repetir até {texto}\" chegou ao limite de {limite['segundos']} segundo(s) sem as condições darem verdadeiro"
            else:
                motivo = None
            if motivo:
                registro and registro.laco(f"Repetir até: limite atingido, {motivo}")
                raise LimiteDoLaco(motivo)
            if bloco["blocos"]:
                if self._fila(bloco["blocos"], ex):
                    return True
            else:
                dispositivo.esperar(testou + ESPERA_DO_LACO, ex.interromper)
                ex.avancou = ex.interromper.is_set()
                ex.interromper.clear()  # só depois confere `_parar`: um parar simultâneo acende o evento de novo
            voltas += 1
            if ex.avancou:  # o avançar encerra o "Repetir até" e segue
                registro and registro.laco(f"Repetir até {texto}: encerrado pelo atalho de avançar depois de {voltas} volta(s)")
                return ex.parar.is_set()

    def avaliar(self, condicao):
        """O valor da condição agora, já com a negação. Uma condição nova ganha o seu `_condicao_<tipo>` (e entra em CONDICOES)."""
        return bool(getattr(self, f"_condicao_{condicao['tipo']}")(condicao)) != condicao["negar"]

    def _condicao_app(self, condicao):
        """O executável está aberto (com janela, mesmo minimizada), sem diferenciar maiúsculas?"""
        return condicao["app"].casefold() in {n.casefold() for n in self._dispositivo.executaveis_abertos()}

    def _condicao_cor(self, condicao):
        """A cor do ponto marcado (ou de onde o cursor está) difere do hexadecimal no máximo pela tolerância em cada canal?"""
        dispositivo = self._dispositivo
        if "resolucao" in condicao and condicao["resolucao"] != dispositivo.resolucao():  # só na execução; "Testar agora" olha a tela de agora
            dispositivo.trocar_resolucao(*condicao["resolucao"])
        x, y = (condicao["x"], condicao["y"]) if condicao["onde"] == "ponto" else dispositivo.posicao_do_cursor()
        esperada = bytes.fromhex(condicao["cor"][1:])
        return all(abs(a - b) <= condicao["tolerancia"] for a, b in zip(dispositivo.cor_do_pixel(x, y), esperada))

    def _print_temporario(self, nome):
        """(arquivo, área fotografada) do print temporário `nome`."""
        if not (foto := self._prints.get(nome)):
            raise RuntimeError(f"O print temporário {nome} ainda não foi tirado.")
        return foto

    def _condicao_imagem(self, condicao):
        """Pelo menos `semelhanca` % dos pixels da área marcada estão dentro da tolerância por canal do print de referência?
        No modo "existe", de um pedaço da área do tamanho da referência, em qualquer lugar dela."""
        dispositivo = self._dispositivo
        if "resolucao" in condicao and condicao["resolucao"] != dispositivo.resolucao():  # só na execução; "Testar agora" olha a tela de agora
            dispositivo.trocar_resolucao(*condicao["resolucao"])
        area = [condicao[k] for k in ("x", "y", "largura", "altura")]
        if "temporario" in condicao:
            foto = self._print_temporario(condicao["temporario"])
            return dispositivo.semelhanca_do_print(foto[0], area, TOLERANCIA_DA_IMAGEM, foto[1]) >= condicao["semelhanca"] / 100
        if condicao.get("modo") == "existe":
            return dispositivo.procurar_imagem(Path(condicao["arquivo"]), area, TOLERANCIA_DA_IMAGEM, condicao["semelhanca"] / 100) is not None
        return dispositivo.semelhanca(Path(condicao["arquivo"]), area, TOLERANCIA_DA_IMAGEM) >= condicao["semelhanca"] / 100

    def _condicao_variavel(self, condicao):
        """A variável está como a condição diz em relação ao valor fixo ou à outra variável?"""
        valor = lambda nome: self._variaveis[nome.casefold()][1]  # noqa: E731
        tipo = self._variaveis[condicao["variavel"].casefold()][0]["tipo"]
        a, b = valor(condicao["variavel"]), condicao["valor"] if "valor" in condicao else valor(condicao["outra"])
        if tipo in NUMERICOS:  # o valor, seja qual for o formato: Decimal exato
            a, b = como_decimal(a), como_decimal(b)
        elif "valor" in condicao:
            b = TIPOS_DE_VARIAVEL[tipo][3](b)
        return OPERADORES[condicao["operador"]](a, b)

    def _condicao_texto(self, condicao):
        """O OCR do Windows lê o texto procurado na tela inteira (ou na área marcada), sem diferenciar maiúsculas nem espaços extras?"""
        dispositivo = self._dispositivo
        if "resolucao" in condicao and condicao["resolucao"] != dispositivo.resolucao():  # só na execução; "Testar agora" olha a tela de agora
            dispositivo.trocar_resolucao(*condicao["resolucao"])
        area = [condicao[k] for k in ("x", "y", "largura", "altura")] if condicao["onde"] == "area" else None
        return sem_espacos_extras(condicao["texto"]) in sem_espacos_extras(dispositivo.ler_texto(area))

    def _acao_clique(self, bloco, ex):
        if bloco["resolucao"] != self._dispositivo.resolucao():  # a troca acontece entre um bloco e outro, como nas gravações
            self._dispositivo.trocar_resolucao(*bloco["resolucao"])
        x, y = bloco["x"], bloco["y"]
        self._dispositivo.enviar({"tipo": "movimento", "x": x, "y": y})
        for _ in range(2 if bloco["duplo"] else 1):
            for pressionar in (True, False):
                etapa = {"tipo": "botao", "botao": bloco["botao"], "pressionar": pressionar, "x": x, "y": y}
                self._dispositivo.enviar(etapa)
                if pressionar:  # o que ficar apertado por um erro no meio é solto no fim da execução
                    ex.presas[identidade(etapa)] = etapa
                    if self._registro:
                        self._registro.clique(x, y)
                else:
                    ex.presas.pop(identidade(etapa), None)

    def _acao_clicar_em(self, bloco, ex):
        """Procura a imagem ou o texto (no máximo duas vezes por segundo) até o prazo e clica no centro do que achou; sem achar, a execução para com erro."""
        dispositivo = self._dispositivo
        if "resolucao" in bloco and bloco["resolucao"] != dispositivo.resolucao():  # o texto na tela inteira não tem resolução
            dispositivo.trocar_resolucao(*bloco["resolucao"])
        area = [bloco[k] for k in ("x", "y", "largura", "altura")] if marcada_na_tela(bloco) else None
        if bloco["modo"] == "texto":
            procurado = " ".join(self._com_valores(bloco["texto"]).split())
            if not procurado:
                raise RuntimeError(f"Clicar em: o texto a procurar ({bloco['texto']}) ficou vazio")
            if len(procurado) > TAMANHO_DO_PROCURADO:
                raise RuntimeError(f"Clicar em: o texto a procurar ({bloco['texto']}) passou de {TAMANHO_DO_PROCURADO} caracteres")
            if self._registro and USO_DE_VARIAVEL.search(bloco["texto"]):
                self._registro.clicar_em(f"Clicar em “{procurado}”")
            procurar = lambda: achar_texto(dispositivo.ler_linhas(area), procurado)  # noqa: E731
            o_que = f"o texto “{procurado}” " + (f"na área em {bloco['x']}, {bloco['y']}" if area else "na tela")
        else:
            arquivo = Path(bloco["arquivo"])
            largura, altura = struct.unpack(">II", arquivo.read_bytes()[16:24])  # o tamanho vem do cabeçalho do PNG
            achado = lambda: dispositivo.procurar_imagem(arquivo, area, TOLERANCIA_DA_IMAGEM, bloco["semelhanca"] / 100)  # noqa: E731
            procurar = lambda: (a := achado()) and (a[0] + largura // 2, a[1] + altura // 2)  # noqa: E731
            o_que = f"a imagem na área em {bloco['x']}, {bloco['y']}"
        fim = dispositivo.agora() + bloco["prazo"]
        while True:
            testou = dispositivo.agora()
            if centro := procurar():
                return self._acao_clique(bloco | {"x": centro[0], "y": centro[1], "resolucao": dispositivo.resolucao()}, ex)
            if testou >= fim or ex.parar.is_set() or ex.limite and testou >= ex.limite:
                break
            dispositivo.esperar(min(testou + ESPERA_DO_LACO, fim), ex.interromper)
            if ex.interromper.is_set():  # o avançar e o parar cortam a espera
                ex.avancou = not ex.parar.is_set()
                return
        if not ex.parar.is_set() and not (ex.limite and testou >= ex.limite):
            raise RuntimeError(f"não achou {o_que} em {bloco['prazo']:g} s")

    def _acao_teclas(self, bloco, ex):
        atalho = bloco["atalho"]
        todas = [*(vk for m, vk in MODIFICADOR_DA_TECLA.items() if m in atalho["modificadores"]), atalho["vk"]]
        for pressionar, vks in ((True, todas), (False, todas[::-1])):  # modificadores primeiro; a soltura, na ordem inversa
            for vk in vks:
                etapa = {"tipo": "tecla", "vk": vk, "scan": 0, "estendida": vk == atalho["vk"] and vk in TECLAS_ESTENDIDAS, "pressionar": pressionar}
                self._dispositivo.enviar(etapa)
                # o que ficar apertado por um erro no meio é solto no fim da execução, como numa gravação
                if pressionar:
                    ex.presas[identidade(etapa)] = etapa
                else:
                    ex.presas.pop(identidade(etapa), None)

    def _com_valores(self, texto):
        """O texto com cada `{nome}` trocado pelo valor que a variável tem agora."""
        def valor(m):
            v, atual = self._variaveis[m[1].casefold()]
            return tipo_de(v)[1](atual)

        return USO_DE_VARIAVEL.sub(valor, texto)

    def _acao_proximo(self, bloco, ex):
        estado = self._variaveis[bloco["variavel"].casefold()]
        estado[1] = proximo_valor(*estado)

    def _acao_calcular(self, bloco, ex):
        estado = self._variaveis[bloco["variavel"].casefold()]
        v = estado[0]
        conta, titulo = bloco.get("conta"), "Calcular"
        if "da_ai" in bloco:
            conta, titulo = self._variaveis[bloco["da_ai"].casefold()][1], f"Calcular a conta de {bloco['da_ai']}"
            if not conta.strip():
                raise RuntimeError(f"{titulo}: ela está vazia.")
            if "{" in conta:  # só a conta escrita no bloco usa variáveis
                raise RuntimeError(f"{titulo}: {comeco_de(conta)} não é uma conta.")
        usadas = [self._variaveis[n.casefold()] for n in USO_DE_VARIAVEL.findall(conta)]
        valores = {u["nome"].casefold(): como_decimal(atual) for u, atual in usadas}
        formato = formato_de(v)
        try:
            resultado = calcular(conta, valores, casas_de(v), v["tipo"] == "int",
                                 LIMITE_DE_VARIAVEL if formato == "numero" else LIMITE_COM_FORMATO, formato != "numero")
        except ErroNaConta as erro:
            raise RuntimeError(f"Calcular {comeco_de(conta) if 'da_ai' in bloco else conta}: {erro}") from None
        registrado = self._registro and self._com_valores(conta)  # antes: no Auto, o resultado muda o formato
        if formato == "auto":
            operandos = {u.get("formato_atual", "numero") if formato_de(u) == "auto" else formato_de(u) for u, _ in usadas}
            v["formato_atual"] = formato_do_resultado(operandos | formatos_dos_numeros(conta), resultado)
        if self._registro:
            self._registro.calculo(f"Calcular: {registrado} = {tipo_de(v)[1](resultado)} → {v['nome']}")
        estado[1] = resultado

    def _acao_transcrever(self, bloco, ex):
        """Fotografa a tela inteira ou a área (ou usa o print temporário), pede o texto ao transcritor e o guarda na variável. O avançar encerra a leitura e a deixa como estava."""
        dispositivo, estado = self._dispositivo, self._variaveis[bloco["variavel"].casefold()]
        self._temporarios.mkdir(parents=True, exist_ok=True)
        arquivo = self._temporarios / f"{next(self._numeros)}.png"
        area = [bloco[k] for k in ("x", "y", "largura", "altura")] if "x" in bloco else None
        if bloco["onde"] == "print":  # já foi tirado: a resolução da tela não importa mais
            foto = self._print_temporario(bloco["temporario"])
            if area:
                dispositivo.recortar_print(arquivo, foto[0], area, foto[1])
        elif area:
            if bloco["resolucao"] != dispositivo.resolucao():
                dispositivo.trocar_resolucao(*bloco["resolucao"])
            dispositivo.recortar_tela(arquivo, area)
        else:
            dispositivo.guardar_print(arquivo)
        imagem = (arquivo if area or bloco["onde"] == "tela" else foto[0]).read_bytes()
        arquivo.unlink(missing_ok=True)
        resto = ex.limite - dispositivo.agora() if ex.limite else bloco["prazo"]
        try:
            lido, inteiro = self._motor.perguntar(self._transcritor, PERGUNTA, imagem, min(resto, bloco["prazo"]), ex.interromper)
        except Interrompido:
            ex.avancou = not ex.parar.is_set()
            return
        except PrazoEsgotado:
            if resto < bloco["prazo"]:  # acabou o tempo de execução, não o prazo do bloco
                return dispositivo.esperar(ex.limite, ex.interromper)
            raise RuntimeError(f"Transcrever: o texto não chegou em {bloco['prazo'] / 60:g} min".replace(".", ",")) from None
        except RuntimeError as erro:
            raise RuntimeError(f"Transcrever: {erro}") from erro
        lido = sem_latex(lido).strip()
        if self._registro:
            comeco = comeco_de(lido) if lido else "nenhum texto"
            corte = "" if inteiro and len(lido) <= LIMITE else " (cortado: o texto era longo demais)"
            self._registro.transcricao(f"Transcrever {o_que_transcreve(bloco)} → {estado[0]['nome']}: {comeco}{corte}")
        estado[1] = lido[:LIMITE]

    def _acao_texto(self, bloco, ex):
        texto = self._com_valores(bloco["texto"]).replace("\r\n", "\n")  # o texto lido da tela traz quebras de linha
        unidades = texto.encode("utf-16-le")  # um pacote por unidade UTF-16: o que passa de U+FFFF vai em dois
        for i in range(0, len(unidades), 2):
            if ex.parar.is_set() or ex.limite and self._dispositivo.agora() >= ex.limite:
                return
            unidade = int.from_bytes(unidades[i : i + 2], "little")
            vk, scan = (VK_RETURN, 0) if unidade == 10 else (VK_PACKET, unidade)
            for pressionar in (True, False):
                self._dispositivo.enviar({"tipo": "tecla", "vk": vk, "scan": scan, "estendida": False, "pressionar": pressionar})

    def _acao_rolar(self, bloco, ex):
        for _ in range(bloco["cliques"]):
            self._dispositivo.enviar({"tipo": "roda", "dy": 120 if bloco["direcao"] == "cima" else -120})

    def _acao_print(self, bloco, ex):
        if "temporario" in bloco:  # a tela inteira, num arquivo da execução: o mesmo nome troca o anterior
            if antigo := self._prints.pop(bloco["temporario"], None):
                antigo[0].unlink(missing_ok=True)
            self._temporarios.mkdir(parents=True, exist_ok=True)
            if "resolucao" in bloco and bloco["resolucao"] != self._dispositivo.resolucao():  # a mesma que a condição vai usar
                self._dispositivo.trocar_resolucao(*bloco["resolucao"])
            self._prints[bloco["temporario"]] = (foto := self._temporarios / f"{next(self._numeros)}.png"), self._dispositivo.guardar_print(foto)
            return
        pasta = (self._documentos or self._dispositivo.documentos()).joinpath(*PRINTS, ex.pilha[-1])  # o fluxo que tem o bloco, como se rodasse sozinho
        pasta.mkdir(parents=True, exist_ok=True)
        # o valor de uma variável pode trazer / e : (data, hora) ou qualquer coisa (String): o nome preenchido é que vira arquivo
        nome = (PROIBIDO_EM_ARQUIVO.sub("-", self._com_valores(bloco["nome"]))[:100].rstrip(". ") or "print") if "nome" in bloco else self._dispositivo.hora().strftime("%Y-%m-%d %H-%M-%S")
        arquivo, n = pasta / f"{nome}.png", 1
        while arquivo.exists():  # dois prints no mesmo segundo
            n += 1
            arquivo = pasta / f"{nome} ({n}).png"
        self._dispositivo.guardar_print(arquivo)

    def _gravacao(self, bloco, ex):
        dados, velocidade, ciclos = bloco["dados"], bloco["velocidade"], bloco["ciclos"]
        for _ in count() if ciclos is None else range(ciclos):
            if ex.limite and self._dispositivo.agora() >= ex.limite:
                return True
            if dados["resolucao"] != self._dispositivo.resolucao():  # a troca acontece entre uma gravação e outra
                self._dispositivo.trocar_resolucao(*dados["resolucao"])
                ex.inicio = self._dispositivo.agora()  # a troca demora: o ciclo começa depois dela
            ex.inicio = self._ciclo(dados, velocidade, ex.inicio, ex.interromper, ex.presas)
            if not ex.interromper.is_set():
                continue
            ex.interromper.clear()  # só depois confere `_parar`: um parar simultâneo acende o evento de novo
            if ex.parar.is_set():
                return True
            ex.avancou = True  # o avançar encerra esta gravação
            return False
        return False

    def _ciclo(self, dados, velocidade, inicio, interromper, presas):
        """Uma passada pela gravação a partir de `inicio`. Devolve onde o próximo ciclo começa."""
        dispositivo = self._dispositivo
        for etapa in dados["etapas"]:
            dispositivo.esperar(inicio + etapa["tempo"] / velocidade, interromper)
            if interromper.is_set():
                return inicio
            dispositivo.enviar(etapa)
            if "pressionar" in etapa:
                if etapa["pressionar"]:
                    presas[identidade(etapa)] = etapa
                    if etapa["tipo"] == "botao" and self._registro:
                        self._registro.clique(etapa["x"], etapa["y"])
                else:
                    presas.pop(identidade(etapa), None)
        fim = inicio + dados["duracao"] / velocidade
        dispositivo.esperar(fim, interromper)
        return fim
