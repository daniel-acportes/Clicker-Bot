import base64
import json
import os
import shutil
import tempfile
import zipfile
import zlib
from contextlib import suppress
from copy import deepcopy
from pathlib import Path
from secrets import token_hex
from threading import Event, RLock, Thread
from urllib.request import urlopen

from clicker_bot import VERSAO, agendamentos, ai, atualizacao, historico, modelos, sugestao_da_ai
from clicker_bot.contas import motivo_da_conta
from clicker_bot.dispositivo import SemOcr
from clicker_bot.execucao import Execucao
from clicker_bot.motor import Interrompido, Motor
from clicker_bot.regras import (
    ACOES, ajustes_validos, ARQUIVO_ICONES, ARQUIVO_TERMOS, arredondar, arrumar, atalho_valido, ATALHOS, atualizar_valores, bloco_valido, blocos_de,
    caminho_do_ciclo, com_condicoes_proprias, com_dados, com_lacos_proprios, com_os_abertos, com_ponto_de, com_tempo, com_valores_proprios,
    condicoes_editaveis, conferir_fluxo, conferir_gravacao, coordenada, dados_do_fluxo, digita, editavel_do_laco_valido, ERROS_DE_LEITURA,
    escrever_json, ESPERA_DO_EDITOR, ESTRUTURAS, EXTENSAO, gravacoes_de, HEX_DE_COR, ICONES_PADRAO, item_com_nome, item_novo, LACOS, lacos_editaveis,
    ler, ler_arquivo_do_app, ler_config, ler_fluxo, limite_valido, MANTER, MAX_IMPORTACAO, MAX_PARTICAO, mesmo_atalho, motivo_da_condicao,
    motivo_da_decisao, motivo_da_escolha, motivo_da_particao, motivo_da_variavel, motivo_das_condicoes, motivo_das_variaveis, MOTIVO_DAS_VEZES,
    MOTIVO_DO_EDITAVEL, MOTIVO_DO_LIMITE, motivo_do_nome, motivo_do_tema, motivo_do_tempo, motivo_dos_lacos, motivo_dos_valores, mudar_item, na_ordem,
    nome_de_editavel_valido, NOMES_DOS_ATALHOS, numero_entre, onde_na_fila, OPCOES_DO_AVANCAR, particoes_validas, PAUSA_MAXIMA, PAUSA_PADRAO,
    recusa_dos_editaveis, recusa_dos_temporarios, recusa_dos_usos, REFERENCIA, referencias_de, resolucao_valida, SEM_DADOS, sem_ultimo_gesto,
    tem_pontos, tema_salvo, TIPOS, tirar_item, trocar_gravacao, trocar_variavel, usos_de_fluxos, usos_de_variaveis, VERSAO_DA_EXPORTACAO,
    vezes_validas,
)
from clicker_bot.modos import Modos
from clicker_bot.teste_da_ai import testar as testar_o_bloco


class App:
    """Tudo que a interface pode pedir. O pywebview expõe os métodos públicos à página.

    `notificar(evento, dados)` não pode bloquear; se devolver um Future, a execução espera por ele. Eventos: "inicio", "ponto" ({"nome", "gravacao", "total"}, mais "blocos": True se algum bloco não é uma gravação: o fluxo tem ponto de parada e espera a escolha), "fim" ({"nomear"}, {"substituir": nome} ou {"aviso"}), "aviso" e
    "atualizacao" ({"versao"}, {"progresso"} ou {"erro"}), "tema" (o tema salvo), "modelos" (o que `inteligencia_artificial` devolve), "abrir_ia" (levar à aba Inteligência artificial) e "fluxos" (a lista de fluxos mudou). Uma execução agendada termina com "fim" ({"agendado": True}, e
    {"aviso"} se deu errado); um agendamento cancelado vira "notificacao" ({"texto"}), e os avisos antes de rodar também, com {"agendamento": id, "ocorrencia": ISO}; o Windows sempre as mostra. `instalar(arquivo)` fecha o app e instala a versão nova, ou devolve False. `editor(acao)` cria ("abrir"), traz para a frente ("trazer"), esconde ("esconder", para marcar na tela) ou fecha ("fechar") a janela do editor de fluxos; "mostrar" a traz de volta. `marcador(acao)` abre ("abrir") ou fecha ("fechar") a janela de marcar na tela. `janela(acao)` esconde ("esconder") ou mostra ("mostrar") a janela principal, quando o ajuste rápido marca na tela ou o editor pede a tela de download. `motor` roda os modelos (o Motor de motor.py). `arquivo(modo, sugestao)` pergunta ao usuário um caminho ("salvar" ou "abrir", com o nome sugerido) e devolve None se ele cancelou.
    """

    def __init__(self, dispositivo, pasta, notificar, instalar=None, abrir_url=urlopen, arquivo=None, editor=None, marcador=None, documentos=None, janela=None, motor=None):
        self._documentos = documentos  # None: a pasta Documentos do usuário, pedida ao dispositivo na hora de guardar um print
        self._escolhidas = None  # a combinação que o usuário apertou no editor e a página ainda não buscou
        self._instalar, self._abrir_url, self._escolher_arquivo = instalar, abrir_url, arquivo
        self._editor = editor or (lambda acao: None)
        self._marcador = marcador or (lambda acao: None)
        self._janela = janela or (lambda acao: None)  # a principal: "esconder" e "mostrar", para marcar na tela pelo ajuste rápido
        self._marcando = None  # {"imagem", "area", "resolucao", "trocou"} enquanto a janela de marcar está aberta
        self._marcado = None  # o que o usuário marcou e o editor ainda não buscou
        self._editando = None  # {"original": nome do fluxo ou None} enquanto o editor está aberto
        self._ajustando = None  # o fluxo que o ajuste rápido está salvando: as imagens que ele já tem contam como existentes
        self._versao_nova, self._baixando, self._fechando = None, False, False
        self._dispositivo = dispositivo
        self._gravacoes = pasta / "gravacoes"
        self._fluxos = pasta / "fluxos"
        self._temporarios = pasta / "prints_temporarios"  # os prints temporários da execução em curso
        shutil.rmtree(self._temporarios, ignore_errors=True)  # sobra de uma execução que o app não terminou
        self._rascunho = pasta / "editor_imagens"  # as referências tiradas no editor que o fluxo ainda não salvou
        shutil.rmtree(self._rascunho, ignore_errors=True)  # sobra de um app que fechou com o editor aberto
        self._pontos = pasta / "pontos_de_parada"  # um arquivo por fluxo, longe de fluxos/ para não ser listado como fluxo
        self._config = pasta / "config.json"
        self._organizacao = pasta / "organizacao.json"  # ícones e partições, à parte das gravações e dos fluxos
        self._notificar = notificar
        self._trava = RLock()
        self._modos = Modos(pasta / "modos.json")
        self._modelos = modelos.Modelos(pasta / "modelos", abrir_url, lambda: notificar("modelos", self.inteligencia_artificial()))
        self._motor = motor or Motor([self._modelos.motor / modelos.ARQUIVOS_DO_MOTOR])
        self._importacao = None  # o pacote lido que espera o "sim" para substituir o que já existe
        self._selecao = None  # ("gravacao" | "fluxo", nome): o app tem uma só seleção
        self._etapas = None  # lista enquanto grava
        self._sem_nome = None  # gravação terminada que ainda não foi salva
        self._destino = None  # nome da gravação que a em curso ou pendente vai substituir (Regravar)
        self._execucao = None  # a Execucao em curso
        self._teste = None  # o Event que interrompe o teste em curso do bloco AI; o motor é de um só: ou ele, ou a execução
        self._resultado_do_teste = None  # o que o último teste deu e o editor ainda não buscou
        self._agenda = agendamentos.Agenda(
            pasta / "agendamentos.json", dispositivo.hora, escrever_json, notificar, self._impedimento, self._preparar_agendado, self._motivo_do_alvo
        )
        self._nomes_de_icones = [n for n in ler_arquivo_do_app(ARQUIVO_ICONES, list) if isinstance(n, str)]
        self._termos = {k: v for k, v in ler_arquivo_do_app(ARQUIVO_TERMOS, dict).items() if isinstance(v, str)}
        self._icones = {*self._nomes_de_icones, *ICONES_PADRAO.values()}
        config = ler_config(self._config)
        self._tema = tema_salvo(config.get("tema"))
        self._fotos = config.get("fotos") if type(config.get("fotos")) is bool else True
        self._pausa = config["pausa"] if numero_entre(config.get("pausa"), 0, PAUSA_MAXIMA) else PAUSA_PADRAO
        ia = config.get("ia") if isinstance(config.get("ia"), dict) else {}  # {"modelo": o escolhido, "raciocinio": {modelo: nível}}
        self._ia = {"modelo": ia.get("modelo"), "raciocinio": ia["raciocinio"] if isinstance(ia.get("raciocinio"), dict) else {}}
        gravar_em = config.get("gravar_em")
        self._gravar_em = gravar_em if resolucao_valida(gravar_em) else None  # None: "Resolução atual"
        self._trocou_ao_gravar = False
        self._historico = historico.Historico(pasta, escrever_json)
        self._registro = None  # o da última execução
        salvos = config.get("atalhos")
        self._atalhos = ATALHOS  # nunca alterado: cada troca cria outro dicionário
        if (
            isinstance(salvos, dict)
            and atalho_valido(salvos.get("gravar"))
            and atalho_valido(salvos.get("executar"))
            and not mesmo_atalho(salvos["gravar"], salvos["executar"])
        ):
            dois = [salvos["gravar"], salvos["executar"]]
            avancar = salvos.get("avancar")  # a v1 não o tinha
            if not (atalho_valido(avancar) and not any(mesmo_atalho(avancar, a) for a in dois)):
                avancar = next(o for o in OPCOES_DO_AVANCAR if not any(mesmo_atalho(o, a) for a in dois))
            self._atalhos = {"gravar": dois[0], "executar": dois[1], "avancar": avancar}
        dispositivo.definir_atalhos(self._atalhos, self._ao_atalho)

    def icones(self):
        """Todos os ícones da fonte e, dos mais comuns, os termos em português para a busca."""
        return {"nomes": self._nomes_de_icones, "termos": self._termos}

    def _lido(self, tipo):
        """({nome em minúsculas: {"icone", "particao"}}, [partições]) do organizacao.json. O que estiver fora do formato
        vale como ausente; uma partição que não está na lista vale como nenhuma, nunca esconde o item."""
        grupo = ler_config(self._organizacao).get(tipo)
        grupo = grupo if isinstance(grupo, dict) else {}
        particoes = particoes_validas(grupo.get("particoes"))
        existentes = {p.casefold(): p for p in particoes}
        itens = grupo.get("itens")
        lidos = {}
        for nome, entrada in itens.items() if isinstance(itens, dict) else ():
            if not isinstance(entrada, dict):
                continue
            icone, particao, posicao = entrada.get("icone"), entrada.get("particao"), entrada.get("posicao")
            lidos[nome.casefold()] = {
                "posicao": posicao if type(posicao) is int and posicao >= 0 else None,
                "icone": icone if isinstance(icone, str) and icone in self._icones else ICONES_PADRAO[tipo],
                "particao": existentes.get(particao.casefold()) if isinstance(particao, str) else None,
            }
        return lidos, particoes

    def _motivo_do_icone(self, icone):
        if icone is not None and not (isinstance(icone, str) and icone in self._icones):
            return "Esse ícone não existe."

    def _ler_organizacao(self):
        """O organizacao.json, para ser reescrito. Um OSError recusa a escrita: trocar um arquivo que não deu para ler o perderia."""
        try:
            texto = self._organizacao.read_bytes()
        except FileNotFoundError:
            return {}
        with suppress(ValueError):
            if isinstance(dados := json.loads(texto), dict):
                return dados
        self._organizacao.with_name("organizacao.json.danificado").write_bytes(texto)
        return {}

    def _organizar(self, tipo, mudar):
        """Aplica `mudar(itens, particoes)` aos itens e às partições de `tipo` no organizacao.json e grava, deixando o resto
        como está. Devolve o conteúdo de antes se gravou (para `_desfazer`), ou None; OSError se não conseguiu gravar."""
        antes = self._ler_organizacao()
        grupo = antes.get(tipo)
        grupo = grupo if isinstance(grupo, dict) else {}
        itens = grupo.get("itens")
        itens = itens if isinstance(itens, dict) else {}
        particoes = particoes_validas(grupo.get("particoes"))
        novos, novas = deepcopy(itens), list(particoes)
        mudar(novos, novas)
        if novos != itens or novas != particoes:
            novo = grupo | {"itens": novos} | ({"particoes": novas} if novas != particoes else {})
            escrever_json(self._organizacao, antes | {tipo: novo})
            return antes

    def _desfazer(self, antes):
        if antes is not None:
            with suppress(OSError):
                escrever_json(self._organizacao, antes)

    def listar(self):
        dados_de, particoes = self._lido("gravacao")
        gravacoes, danificadas = [], []
        for arquivo in sorted(self._gravacoes.glob("*.json"), key=lambda a: a.stem.casefold()):
            try:
                dados = ler(arquivo)
            except ERROS_DE_LEITURA:
                danificadas.append(arquivo.stem)
            else:
                gravacoes.append(
                    {
                        "nome": arquivo.stem,
                        "duracao": dados["duracao"],
                        "etapas": sum(e["tipo"] != "movimento" for e in dados["etapas"]),
                    }
                    | dados_de.get(arquivo.stem.casefold(), SEM_DADOS["gravacao"])
                )
        return {
            "gravacoes": na_ordem(gravacoes),
            "danificadas": danificadas,
            "selecionada": self._selecionado("gravacao"),
            "particoes": particoes,
        }

    def listar_fluxos(self):
        dados_de, particoes = self._lido("fluxo")
        fluxos, danificados = [], []
        for arquivo in sorted(self._fluxos.glob("*.json"), key=lambda a: a.stem.casefold()):
            try:
                fluxos.append(
                    {"nome": arquivo.stem}
                    | dados_de.get(arquivo.stem.casefold(), SEM_DADOS["fluxo"])
                    | (fluxo := ler_fluxo(arquivo))
                    | {"gravacoes": [{k: g[k] for k in ("nome", "velocidade", "ciclos")} for g in gravacoes_de(fluxo["blocos"])], "fluxos": usos_de_fluxos(fluxo["blocos"])}
                    | {"ajustavel": any(v.get("editavel") for v in fluxo.get("variaveis", [])) or bool(lacos_editaveis(fluxo["blocos"]) or condicoes_editaveis(fluxo["blocos"]))}
                )
            except ERROS_DE_LEITURA:
                danificados.append(arquivo.stem)
        return {"fluxos": na_ordem(fluxos), "danificados": danificados, "selecionado": self._selecionado("fluxo"), "particoes": particoes}

    def _selecionado(self, tipo):
        """Nome do item selecionado se for desse tipo; uma gravação e um fluxo podem ter o mesmo nome."""
        return self._selecao[1] if self._selecao and self._selecao[0] == tipo else None

    def selecionar(self, nome):
        with self._trava:  # não muda enquanto executar() lê o que está selecionado
            self._selecao = ("gravacao", nome)

    def selecionar_fluxo(self, nome):
        with self._trava:
            self._selecao = ("fluxo", nome)

    def atalhos(self):
        return self._atalhos

    def historico(self):
        """As execuções da mais recente para a mais antiga: {id, tipo, nome, inicio, duracao, agendado, resultado, motivo, fotos}."""
        return self._historico.listar()

    def fotos_da_execucao(self, id):
        """As fotos da execução por tempo: {arquivo, tempo, area, cliques: [[x, y], ...]}."""
        return self._historico.fotos(id)

    def linhas_da_execucao(self, id):
        """As linhas da execução, na ordem: {tempo, texto, resultado, ramo} (decisões: ramo "entao" ou "senao"; AI: "respondeu" ou "duvida"; saídas e limites de laço: resultado e ramo None)."""
        return self._historico.linhas(id)

    def foto(self, id, arquivo):
        """A foto como "data:image/jpeg;base64,...", ou None."""
        return self._historico.foto(id, arquivo)

    def fotos_ligadas(self):
        return self._fotos

    def ligar_fotos(self, ligadas):
        """Vale a partir da próxima execução. Devolve o motivo, se for recusado."""
        if type(ligadas) is not bool:
            return "Escolha ligar ou desligar as fotos."
        with self._trava:
            try:
                escrever_json(self._config, ler_config(self._config) | {"fotos": ligadas})
            except OSError:
                return "Não foi possível salvar a escolha das fotos."
            self._fotos = ligadas

    def pausa(self):
        """Os segundos que um fluxo espera ao fim de cada bloco."""
        return self._pausa

    def salvar_pausa(self, segundos):
        """Vale a partir do próximo bloco. Devolve o motivo, se for recusada."""
        if type(segundos) is bool or not numero_entre(segundos, 0, PAUSA_MAXIMA):
            return f"A pausa vai de 0 a {PAUSA_MAXIMA} segundos."
        segundos = round(segundos, 1)
        with self._trava:
            try:
                escrever_json(self._config, ler_config(self._config) | {"pausa": segundos})
            except OSError:
                return "Não foi possível salvar a pausa."
            self._pausa = segundos

    def apagar_historico(self):
        """Devolve o motivo, se for recusado."""
        with self._trava:
            if self._execucao:
                return "Não dá para apagar o histórico durante uma execução."
            if not self._historico.apagar():
                return "Não foi possível apagar tudo. Algum arquivo do histórico pode estar em uso."

    def tema(self):
        return dict(self._tema)

    def salvar_tema(self, modo, cor):
        """Salva o modo ("escuro", "claro" ou "sistema") e a cor de destaque ("#rrggbb" ou None).
        Devolve o motivo, se forem recusados."""
        if motivo := motivo_do_tema(modo, cor):
            return motivo
        novo = {"modo": modo, "cor": cor and cor.lower()}
        with self._trava:
            try:
                escrever_json(self._config, ler_config(self._config) | {"tema": novo})
            except OSError:
                return "Não foi possível salvar o tema."
            self._tema = novo
        self._notificar("tema", dict(novo))

    def escolher_atalho(self, qual):
        """Espera o usuário apertar o novo atalho de `qual`; o resultado chega em "atalho".
        Devolve o motivo, se não dá para escolher agora."""
        with self._trava:
            if qual not in ATALHOS:
                return "Atalho desconhecido."
            if self._etapas is not None or self._execucao:
                return "Não dá para trocar um atalho durante uma gravação ou execução."
            self._dispositivo.escolher_atalho(lambda atalho: self._escolhido(qual, atalho))

    def escolher_teclas(self):
        """Espera o usuário apertar a combinação de uma ação do editor (qualquer tecla, nada é gravado no config); a página a
        busca com `teclas_escolhidas`. Devolve o motivo, se não dá para escolher agora."""
        with self._trava:
            if self._etapas is not None or self._execucao:
                return "Não dá para escolher teclas durante uma gravação ou execução."
            self._escolhidas = None
            self._dispositivo.escolher_atalho(lambda atalho: setattr(self, "_escolhidas", atalho))

    def teclas_escolhidas(self):
        """A combinação apertada desde `escolher_teclas` ou None, se ainda não veio; só entrega uma vez."""
        escolhidas, self._escolhidas = self._escolhidas, None
        return escolhidas

    def cancelar_escolha(self):
        self._escolhidas = None
        self._dispositivo.cancelar_escolha()

    def gravar(self):
        """Começa a gravar ou, se já estiver gravando, termina."""
        with self._trava:
            if self._etapas is not None:
                self._terminar_gravacao()
            elif self._execucao or self._marcando:
                return
            elif self._sem_nome:
                self._notificar("aviso", f"{self._pendencia()} antes de começar outra.")
            else:
                self._destino = None
                if motivo := self._comecar():
                    self._notificar("aviso", motivo)

    def _pendencia(self):
        return "Confirme ou descarte a regravação" if self._destino else "Dê um nome à gravação"

    def gravar_em(self):
        """A resolução escolhida para gravar (None: a atual) e os modos que se pode escolher. Com vários monitores, nenhum."""
        dispositivo = self._dispositivo
        if dispositivo.monitores() != 1:
            return {"escolha": None, "modos": []}
        modos = dispositivo.modos()
        return {"escolha": self._gravar_em if self._gravar_em in modos else None, "modos": modos}

    def salvar_gravar_em(self, resolucao):
        """Salva a resolução para gravar ([L, A], ou None para a atual). Devolve o motivo, se for recusada."""
        with self._trava:
            if resolucao is not None and resolucao not in self.gravar_em()["modos"]:
                return "Esse monitor não aceita essa resolução."
            try:
                escrever_json(self._config, ler_config(self._config) | {"gravar_em": resolucao})
            except OSError:
                return "Não foi possível salvar a resolução para gravar."
            self._gravar_em = resolucao

    def _comecar(self):
        """Troca a resolução, se escolhida, e começa a capturar. Devolve o motivo, se não começar."""
        escolhida = self.gravar_em()["escolha"]
        if escolhida and escolhida != self._dispositivo.resolucao():
            try:
                self._dispositivo.trocar_resolucao(*escolhida)
            except OSError:
                return f"Não foi possível trocar a tela para {escolhida[0]}×{escolhida[1]}. A gravação não começou."
            self._trocou_ao_gravar = True
        etapas = self._etapas = []
        self._inicio = self._dispositivo.agora()
        try:
            self._dispositivo.iniciar_captura(lambda etapa: etapas.append({"tempo": self._tempo()} | etapa))
        except Exception:
            self._etapas = None
            if self._trocou_ao_gravar:
                self._trocou_ao_gravar = False
                with suppress(Exception):
                    self._dispositivo.restaurar_resolucao()
            raise
        self._notificar("inicio")

    def regravar(self, nome):
        """Grava de novo a gravação `nome`; ao terminar, `substituir` grava por cima. Devolve o motivo, se não começar."""
        with self._trava:
            arquivo = self._arquivo(nome)
            if not arquivo or not arquivo.is_file():
                return "Essa gravação não existe mais."
            if self._etapas is not None or self._execucao or self._marcando:
                return "Não dá para regravar durante uma gravação, execução ou marcação na tela."
            if self._sem_nome:
                return f"{self._pendencia()} antes de regravar."
            self._destino = nome
            if motivo := self._comecar():
                self._destino = None
                return motivo

    def substituir(self):
        """Grava a regravação por cima da antiga, mantendo nome e ajustes. Devolve o motivo, se falhar."""
        with self._trava:
            if not (self._sem_nome and self._destino):
                return "Não há regravação para substituir."
            arquivo = self._arquivo(self._destino)
            try:
                ajustes = ler(arquivo)["ajustes"]
            except ERROS_DE_LEITURA:  # a nova não pode se perder por causa da antiga
                ajustes = {"velocidade": 1, "ciclos": None}
            try:
                escrever_json(arquivo, self._sem_nome | {"ajustes": ajustes})
            except OSError:
                return "Não foi possível substituir a gravação."
            self._sem_nome = None
            self._selecao = ("gravacao", self._destino)

    def executar(self, continuar=None):
        """Começa a executar a gravação ou o fluxo selecionado ou, se já estiver executando, para. Um fluxo com ponto de
        parada não começa sozinho: o evento "ponto" ({"nome", "gravacao", "total"}) pede a escolha, e a página chama de novo
        com `continuar` True (recomeça na gravação interrompida) ou False (do começo, apagando o ponto)."""
        with self._trava:
            if self._execucao:
                self._execucao.parar()
                return
            if self._etapas is not None or self._marcando:
                return
            aviso = f"{self._pendencia()} antes de executar." if self._sem_nome else None
            if self._teste:
                aviso = "Um bloco AI está sendo testado no editor. Cancele o teste ou espere ele acabar antes de executar."
            if not aviso and self._em_edicao(*self._selecao or ()):
                aviso = "Feche o editor antes de executar este fluxo."
            passos = repeticao = tempo = None
            if not aviso:
                passos, repeticao, tempo, variaveis, aviso = self._preparar(*self._selecao or (None, None))
            if aviso:
                self._notificar("aviso", aviso)
                return
            tipo, nome = self._selecao
            ponto, comeco = None, (0, 0)
            if tipo == "fluxo" and not variaveis and next(blocos_de(passos, *ESTRUTURAS), None) is None:  # com decisão, laço, outro fluxo ou variável, o fluxo sempre começa do começo
                ponto = self._pontos / f"{nome}.json"
                achado = self._ler_ponto(ponto, len(passos), repeticao)
                if achado and continuar is None:
                    self._notificar("ponto", {"nome": nome, "gravacao": achado[0] + 1, "total": len(passos)} | ({"blocos": True} if any(b["tipo"] != "gravacao" for b in passos) else {}))
                    return
                if continuar and achado:
                    comeco = achado
                elif continuar is False:
                    with suppress(OSError):
                        ponto.unlink()
            self._iniciar(passos, repeticao, tempo, tipo == "fluxo", nome, ponto=ponto, comeco=comeco, variaveis=variaveis)

    @staticmethod
    def _ler_ponto(arquivo, gravacoes, repeticao):
        """(bloco, repetição) de 0 do ponto de parada, ou None se não há, está danificado ou não cabe mais no fluxo.
        O ponto da v3.1 guardava a gravação em "gravacao": naquela fila, é o mesmo número."""
        try:
            dados = json.loads(arquivo.read_text(encoding="utf-8"))
            i, n = dados["bloco"] if "bloco" in dados else dados["gravacao"], dados["repeticao"]
        except ERROS_DE_LEITURA:
            return None
        if type(i) is type(n) is int and 0 <= i < gravacoes and 0 <= n and (repeticao is None or n < repeticao):
            return i, n

    def _apagar_ponto(self, nome):
        with suppress(OSError):
            (self._pontos / f"{nome}.json").unlink()

    def _iniciar(self, passos, repeticao, tempo, em_fluxo, nome, agendado=None, ponto=None, comeco=(0, 0), variaveis=()):
        """Começa a executar o que `_preparar` devolveu. `agendado`: o texto que identifica o agendamento, se for um.
        `ponto`: o arquivo do ponto de parada, só quando um fluxo é executado à mão; `comeco`: (gravação, repetição) de onde ele começa. `variaveis`: as do fluxo."""
        self._registro = self._historico.comecar(self._dispositivo, "fluxo" if em_fluxo else "gravacao", nome, bool(agendado), self._fotos)
        execucao = Execucao(
            self._dispositivo, self._terminou, self._registro, em_fluxo, nome, lambda: self._pausa, self._abrir,
            fluxos=self._fluxos, pontos=self._pontos, temporarios=self._temporarios, documentos=self._documentos,
            motor=self._motor, transcritor=self._modelos.arquivos(modelos.TRANSCRITOR),
            ai=self._ai_em_uso(),
        )
        aviso = self._aviso_de_inicio(passos)
        janela = self._notificar("inicio", {"aviso": aviso}) if aviso else self._notificar("inicio")
        self._execucao = execucao
        execucao.comecar(passos, repeticao, tempo, janela, agendado, ponto, comeco, variaveis)

    def _terminou(self, fim):
        """Chamado pela thread da execução, no fim: `fim` é o que vai no evento "fim"."""
        with self._trava:
            self._execucao = None
        self._notificar("fim", fim)

    def _avancar(self):
        """Encerra o bloco atual do fluxo e segue para o próximo. Fora de um fluxo, não faz nada."""
        with self._trava:
            if self._execucao:
                self._execucao.avancar()

    def _preparar(self, tipo, nome, agendamento=None):
        """Lê a gravação ou o fluxo. Devolve (passos, repetição, tempo, variáveis, aviso); passos: a fila de blocos de `com_dados`.
        Com um `agendamento`, as repetições ou o tempo dele valem no lugar dos ciclos da gravação e da repetição do fluxo."""
        selecionada = agendamento is None  # o agendamento diz qual é no próprio aviso
        repeticoes, tempo = (agendamento["repeticoes"], agendamento.get("tempo")) if agendamento else (None, None)
        grav, flux = ("gravação selecionada", "fluxo selecionado") if selecionada else ("gravação", "fluxo")
        if tipo == "gravacao" and nome:
            try:
                dados = ler(self._gravacoes / f"{nome}.json")
            except ERROS_DE_LEITURA:
                return None, None, None, None, f"Não foi possível ler a {grav}."
            if motivo := self._motivo_da_resolucao(dados["resolucao"], "A gravação", "desde a gravação"):
                return None, None, None, None, motivo
            ajustes = dados["ajustes"]
            bloco = {"tipo": "gravacao", "dados": dados, "velocidade": ajustes["velocidade"]}
            if agendamento:
                return [bloco | {"ciclos": repeticoes}], 1, tempo, [], None
            return [bloco | {"ciclos": ajustes["ciclos"]}], 1, ajustes.get("tempo"), [], None
        if tipo != "fluxo" or not nome:
            return None, None, None, None, "Selecione uma gravação ou um fluxo para executar."
        try:
            fluxo = ler_fluxo(self._fluxos / f"{nome}.json")
        except ERROS_DE_LEITURA:
            return None, None, None, None, f"Não foi possível ler o {flux}."
        if not fluxo["blocos"]:
            return None, None, None, None, f"O {flux} não tem gravações."
        if agendamento and any(item["ciclos"] is None for item in gravacoes_de(self._com_os_de_dentro(fluxo["blocos"]))):
            return None, None, None, None, 'O fluxo tem uma gravação que roda "até avançar".'
        passos, aviso = self._abrir(nome, fluxo)
        if aviso:
            return None, None, None, None, aviso
        if agendamento:
            return passos, repeticoes, tempo, fluxo.get("variaveis", []), None
        return passos, fluxo["repeticao"], fluxo.get("tempo"), fluxo.get("variaveis", []), None

    def _abrir(self, nome, fluxo, fora=(), abertos=None):
        """Os passos do `fluxo` já lido, nome `nome` (a fila de `com_dados`), ou o aviso do que impede de executá-lo: (passos, aviso). Tudo é conferido antes de enviar qualquer coisa,
        também os fluxos de dentro, em qualquer profundidade: cada bloco Fluxo leva em "passos" os do dele. `fora`: os nomes dos fluxos em que este está (o aviso de um fluxo de dentro diz qual é);
        `abertos`: os fluxos de dentro já abertos nesta conferência, por nome sem maiúsculas."""
        abertos = {} if abertos is None else abertos
        pilha = [*fora, nome]
        rotulo = f'No fluxo "{nome}": ' if fora else ""
        if tem_pontos(fluxo["blocos"]) and (motivo := self._motivo_da_resolucao(fluxo["resolucao"], "O fluxo", "desde que o fluxo foi marcado")):
            return None, rotulo + motivo
        if any(not (self._fluxos / nome / r).is_file() for r in referencias_de(fluxo["blocos"])):
            return None, rotulo + "Uma imagem de referência do fluxo não existe mais. Tire o print de novo no editor."
        if next(blocos_de(fluxo["blocos"], "transcrever"), None) and not self._modelos.pronto(modelos.TRANSCRITOR):
            return None, rotulo + "O transcritor ainda não foi baixado. Baixe-o na aba Inteligência artificial."
        if next(blocos_de(fluxo["blocos"], "ai"), None) and not self._modelo_em_uso():
            return None, rotulo + "Nenhum modelo do bloco AI foi baixado. Baixe um na aba Inteligência artificial."
        if recusa := recusa_dos_usos(fluxo["blocos"], fluxo.get("variaveis", [])):
            return None, rotulo + recusa["motivo"]
        for dentro in usos_de_fluxos(fluxo["blocos"]):
            if dentro.casefold() in (n.casefold() for n in pilha):
                return None, rotulo + f"Um fluxo não pode conter a si mesmo: {' › '.join([*pilha, dentro])}."
            if dentro.casefold() in abertos:
                continue
            try:
                lido = ler_fluxo(self._fluxos / f"{dentro}.json")
            except FileNotFoundError:
                return None, rotulo + f'O fluxo "{dentro}" não existe mais.'
            except ERROS_DE_LEITURA:
                return None, rotulo + f'O fluxo "{dentro}" está danificado.'
            abertos[dentro.casefold()], aviso = self._abrir(dentro, lido, pilha, abertos)
            if aviso:
                return None, aviso
        lidas = {}
        for item in gravacoes_de(fluxo["blocos"]):
            if item["nome"] in lidas:
                continue
            arquivo = self._gravacoes / f"{item['nome']}.json"
            try:
                dados = ler(arquivo)
            except FileNotFoundError:
                return None, rotulo + f'A gravação "{item["nome"]}" do fluxo não existe mais.'
            except ERROS_DE_LEITURA:
                return None, rotulo + f'A gravação "{item["nome"]}" do fluxo está danificada.'
            gravacao = f'A gravação "{item["nome"]}" do fluxo'
            if motivo := self._motivo_da_resolucao(dados["resolucao"], gravacao, f'desde a gravação "{item["nome"]}" do fluxo'):
                return None, rotulo + motivo
            lidas[item["nome"]] = dados
        passos = com_dados(fluxo["blocos"], lidas, fluxo.get("resolucao"), self._fluxos / nome)
        for bloco in blocos_de(passos, "fluxo"):  # cópias: o arquivo não muda
            bloco["passos"] = abertos[bloco["nome"].casefold()]
        return passos, None

    def _com_os_de_dentro(self, blocos):
        """A fila `blocos` e as dos fluxos que ela usa, em qualquer profundidade (o que não dá para ler fica de fora: a execução avisa)."""
        achados, vistos, pendentes = list(blocos), set(), usos_de_fluxos(blocos)
        while pendentes:
            nome = pendentes.pop()
            if nome.casefold() in vistos:
                continue
            vistos.add(nome.casefold())
            with suppress(*ERROS_DE_LEITURA):
                dentro = ler_fluxo(self._fluxos / f"{nome}.json")["blocos"]
                achados += dentro
                pendentes += usos_de_fluxos(dentro)
        return achados

    def _grafo_de_fluxos(self, nome=None, blocos=(), original=None):
        """{nome sem maiúsculas: nomes dos fluxos que ele usa} dos fluxos salvos; com `nome`, ele passa a usar o que `blocos` usa e, com `original`
        (o fluxo que está sendo renomeado para `nome`), o nome antigo sai do grafo e quem o usa passa a usar `nome`."""
        antigo = original.casefold() if isinstance(original, str) and nome is not None and original.casefold() != nome.casefold() else None
        grafo = {}
        for arquivo in self._fluxos.glob("*.json"):
            with suppress(*ERROS_DE_LEITURA):
                grafo[arquivo.stem.casefold()] = [nome if f.casefold() == antigo else f for f in usos_de_fluxos(ler_fluxo(arquivo)["blocos"])]
        grafo.pop(antigo, None)
        if nome is not None:
            grafo[nome.casefold()] = usos_de_fluxos(blocos)
        return grafo

    def fluxos_para_o_bloco(self, nome=None):
        """Os fluxos que o bloco Fluxo do fluxo `nome` (None: um novo) pode escolher, em ordem alfabética: {"nome", "icone"}. Sem ele mesmo nem os que o usam, direta ou indiretamente."""
        grafo = self._grafo_de_fluxos()
        alvo = nome.casefold() if isinstance(nome, str) else None
        usado_por = {}
        for n, usados in grafo.items():
            for f in usados:
                usado_por.setdefault(f.casefold(), set()).add(n)
        contem, pendentes = set(), [alvo]  # uma busca só, de baixo para cima a partir do alvo
        while pendentes:
            for n in usado_por.get(pendentes.pop(), ()):
                if n not in contem:
                    contem.add(n)
                    pendentes.append(n)
        dados_de, _ = self._lido("fluxo")
        oferecidos = [
            {"nome": n} | dados_de.get(n.casefold(), SEM_DADOS["fluxo"])
            for arquivo in self._fluxos.glob("*.json")
            if (n := arquivo.stem).casefold() in grafo and n.casefold() != alvo and n.casefold() not in contem
        ]
        return sorted(({k: f[k] for k in ("nome", "icone")} for f in oferecidos), key=lambda f: f["nome"].casefold())

    def _motivo_da_resolucao(self, resolucao, gravacao, desde):
        """Por que a gravação feita em `resolucao` não pode rodar, ou None. Outra resolução só roda com um monitor ligado,
        num modo que ele aceita: a execução troca a resolução do Windows (ADR 0003)."""
        dispositivo = self._dispositivo
        if resolucao == dispositivo.resolucao():
            return None
        if dispositivo.monitores() != 1:
            return f"A resolução da tela mudou {desde}. O app só troca a resolução com um monitor ligado."
        if resolucao not in dispositivo.modos():
            return f"{gravacao} precisa da tela em {resolucao[0]}×{resolucao[1]}, que este monitor não aceita."
        return None

    def _aviso_de_inicio(self, passos):
        """O que avisar ao começar: a resolução para a qual a tela vai mudar e a escala do Windows diferente da gravada."""
        atual, escala = self._dispositivo.resolucao(), self._dispositivo.escala()
        passos = com_os_abertos(passos)
        lidas = [b["dados"] for b in gravacoes_de(passos)]
        resolucoes = [d["resolucao"] for d in lidas] + [b["resolucao"] for b in com_ponto_de(passos)]
        trocas = list(dict.fromkeys(f"{r[0]}×{r[1]}" for r in resolucoes if r != atual))
        gravada = next((d["escala"] for d in lidas if d.get("escala") not in (None, escala)), None)
        partes = []
        if trocas:
            partes.append(f"A tela vai mudar para {' e '.join(trocas)} durante a execução.")
        if gravada:
            partes.append(f"A escala do Windows está em {escala}%, e a gravação foi feita em {gravada}%: os cliques podem errar.")
        return " ".join(partes)

    def ajustes(self):
        """Ajustes do item selecionado, ou None se não há como abrir o popup de execução.
        Gravação: {"nome", "velocidade", "ciclos"}; fluxo: {"nome", "repeticao"}. Com tempo de execução, ele vem em "tempo"."""
        with self._trava:
            if self._sem_nome or self._etapas is not None or self._execucao or self._teste or not self._selecao or self._em_edicao(*self._selecao):
                return None  # em edição ou testando a AI, `executar` explica
            tipo, nome = self._selecao
            try:
                if tipo == "fluxo":
                    fluxo = ler_fluxo(self._fluxos / f"{nome}.json")
                    return {"nome": nome, "repeticao": fluxo["repeticao"]} | com_tempo(fluxo.get("tempo")) if fluxo["blocos"] else None
                return {"nome": nome} | ler(self._gravacoes / f"{nome}.json")["ajustes"]
            except ERROS_DE_LEITURA:
                return None

    def salvar_ajustes(self, velocidade, ciclos, tempo=None):
        """Salva os ajustes na gravação selecionada; `tempo` (segundos) vale no lugar dos ciclos. Devolve o motivo, se forem recusados."""
        if motivo := motivo_do_tempo(tempo, ciclos):
            return motivo
        if not ajustes_validos(velocidade, ciclos):
            return "A velocidade vai de 0,2× a 4×, e os ciclos de 1 a 99."
        with self._trava:
            if not (nome := self._selecionado("gravacao")):
                return "Selecione uma gravação."
            arquivo = self._gravacoes / f"{nome}.json"
            try:
                dados = ler(arquivo)
            except ERROS_DE_LEITURA:
                return "Não foi possível ler a gravação selecionada."
            dados["ajustes"] = {"velocidade": round(velocidade, 1), "ciclos": ciclos} | com_tempo(tempo)
            try:
                escrever_json(arquivo, dados)
            except OSError:
                return "Não foi possível salvar os ajustes."

    def salvar_repeticao(self, repeticao, tempo=None):
        """Salva a repetição (1 a 99, ou None para até parar) ou o tempo (segundos) no fluxo selecionado. Devolve o motivo, se for recusada."""
        if motivo := motivo_do_tempo(tempo, repeticao):
            return motivo
        if not (repeticao is None or type(repeticao) is int and 1 <= repeticao <= 99):
            return "A repetição vai de 1 a 99 vezes."
        with self._trava:
            if not (nome := self._selecionado("fluxo")):
                return "Selecione um fluxo."
            arquivo = self._fluxos / f"{nome}.json"
            try:
                dados = ler_fluxo(arquivo)
            except ERROS_DE_LEITURA:
                return "Não foi possível ler o fluxo selecionado."
            try:
                escrever_json(arquivo, dados_do_fluxo(repeticao, dados["blocos"], tempo, dados.get("resolucao"), dados.get("variaveis")))
            except OSError:
                return "Não foi possível salvar a repetição."

    def salvar(self, nome):
        """Salva a gravação que acabou de ser feita. Devolve o motivo, se for recusada."""
        with self._trava:
            if not self._sem_nome:
                return "Não há gravação para salvar."
            nome = nome.strip()
            if motivo := motivo_do_nome(nome):
                return motivo
            try:
                self._gravacoes.mkdir(exist_ok=True)
                escrever_json(self._gravacoes / f"{nome}.json", self._sem_nome, novo=True)
            except FileExistsError:
                return "Já existe uma gravação com esse nome."
            except OSError:
                return "Não foi possível salvar. Tente um nome mais curto."
            with suppress(OSError):  # sobra de uma gravação que já não existe: não vale para esta
                self._organizar("gravacao", lambda itens, _: tirar_item(itens, nome))
            self._sem_nome = None
            self._selecao = ("gravacao", nome)

    def _arquivo(self, nome, pasta=None):
        """Arquivo da gravação (ou do fluxo, em `pasta`), ou None se o nome da página não serve."""
        if isinstance(nome, str) and not motivo_do_nome(nome):
            return (pasta or self._gravacoes) / f"{nome}.json"

    def renomear(self, nome, novo, icone=None, particao=MANTER):
        """Troca o nome de uma gravação e, com `icone`, o ícone dela (sem `icone`, ele continua). Com `particao`, troca a
        partição (None: nenhuma; um nome novo cria a partição); sem ela, continua. Tudo ou nada. Devolve o motivo, se for recusado."""
        with self._trava:
            novo = novo.strip()
            if motivo := motivo_do_nome(novo) or self._motivo_do_icone(icone) or motivo_da_escolha(particao):
                return motivo
            origem = self._arquivo(nome)
            if not origem or not origem.is_file():
                return "Essa gravação não existe mais."
            if novo != nome:
                try:
                    origem.rename(self._gravacoes / f"{novo}.json")  # recusa destino existente
                except FileExistsError:
                    return "Já existe uma gravação com esse nome."
                except OSError:
                    if not origem.exists():
                        return "Essa gravação não existe mais."
                    return "Não foi possível renomear. Ela pode estar em uso; tente um nome mais curto."
            try:
                self._organizar(
                    "gravacao",
                    lambda itens, ps: mudar_item(itens, ps, nome, novo, icone, ICONES_PADRAO["gravacao"], particao),
                )
            except OSError:
                if novo != nome:
                    with suppress(OSError):
                        (self._gravacoes / f"{novo}.json").rename(origem)
                return "Não foi possível salvar o ícone e a partição."
            if novo != nome:
                self._atualizar_fluxos(nome, novo)
                self._agenda.renomear("gravacao", nome, novo)
            if self._selecao == ("gravacao", nome):
                self._selecao = ("gravacao", novo)

    def _atualizar_fluxos(self, nome, novo, tipo="gravacao", variaveis=None, renomeadas=None, dentro=(), editaveis_renomeados=None, antes=()):
        """Troca `nome` por `novo` (None: tira) nos fluxos que usam a gravação (ou, com `tipo` "fluxo", o fluxo). Com `variaveis` e `dentro` (as novas variáveis e a
        nova fila do fluxo `novo`; `antes`: a fila dele antes de salvar), põe em dia os valores próprios dos blocos dele, seguindo as `renomeadas` e os `editaveis_renomeados`.
        Apaga as imagens que os valores próprios descartados deixam de usar. Avisa os que não conseguir atualizar e os que perderam valores."""
        falharam, perderam = [], []
        for arquivo in sorted(self._fluxos.glob("*.json")):
            try:
                fluxo = ler_fluxo(arquivo)
            except OSError:  # em uso por outro programa: pode ter ficado com o nome antigo
                if variaveis is None or nome != novo:  # salvar sem renomear não precisa mexer em quem não dá para ler
                    falharam.append(arquivo.stem)
                continue
            except ERROS_DE_LEITURA:  # o danificado já é avisado em listar_fluxos
                continue
            if not any(g["nome"].casefold() == nome.casefold() for g in blocos_de(fluxo["blocos"], tipo)):
                continue
            blocos = trocar_gravacao(fluxo["blocos"], nome, novo, tipo)
            if variaveis is not None:
                blocos, perdeu = atualizar_valores(blocos, novo, variaveis, renomeadas or {}, dentro, editaveis_renomeados, antes)
                if blocos == fluxo["blocos"]:
                    continue
            sobrou = referencias_de(fluxo["blocos"]) - referencias_de(blocos)  # a imagem do valor próprio descartado
            fluxo["blocos"] = blocos
            try:
                escrever_json(arquivo, fluxo)
            except OSError:
                falharam.append(arquivo.stem)
            else:
                for imagem in sobrou:
                    with suppress(OSError):
                        (self._fluxos / arquivo.stem / imagem).unlink()
                if variaveis is not None and perdeu:
                    perderam.append(arquivo.stem)
                if not novo:  # tirar uma gravação desloca as posições: o ponto não vale mais
                    self._apagar_ponto(arquivo.stem)
        avisos = ([f"Não foi possível atualizar os fluxos: {', '.join(falharam)}."] if falharam else []) + (
            [f"Estes fluxos perderam valores próprios do fluxo {novo}: {', '.join(perderam)}."] if perderam else []
        )
        if avisos:  # um aviso só: o seguinte cobriria o anterior
            self._notificar("aviso", " ".join(avisos))

    def excluir(self, nome):
        """Apaga uma gravação. Devolve o motivo, se for recusado."""
        with self._trava:
            arquivo = self._arquivo(nome)
            if not arquivo:
                return "Essa gravação não existe mais."
            try:
                arquivo.unlink()
            except FileNotFoundError:
                erro = "Essa gravação não existe mais."
            except OSError:
                return "Não foi possível excluir. A gravação pode estar em uso."
            else:
                erro = None
                self._atualizar_fluxos(nome, None)
            with suppress(OSError):
                self._organizar("gravacao", lambda itens, _: tirar_item(itens, nome))
            self._agenda.renomear("gravacao", nome, None)
            if self._selecao == ("gravacao", nome):
                self._selecao = None
            return erro

    def _em_edicao(self, tipo=None, nome=None):
        """O fluxo `nome` está aberto no editor?"""
        edicao = self._editando
        return bool(edicao and tipo == "fluxo" and isinstance(nome, str) and (edicao["original"] or "").casefold() == nome.casefold())

    def abrir_editor(self, nome=None):
        """Abre o editor de fluxos, vazio ou com o fluxo `nome`. Só um fica aberto: pedir outro traz o aberto para a frente.
        Devolve o motivo, se o fluxo não pode ser editado."""
        with self._trava:
            if not self._editando:
                if nome is not None:
                    arquivo = self._arquivo(nome, self._fluxos)
                    if not arquivo or not arquivo.is_file():
                        return "Esse fluxo não existe mais."
                    try:
                        ler_fluxo(arquivo)
                    except ERROS_DE_LEITURA:
                        return "Não foi possível ler esse fluxo."
                self._editando = {"original": nome}
                acao = "abrir"
            else:
                acao = "trazer"
        self._editor(acao)

    def editor_aberto(self):
        return self._editando is not None

    def dados_do_editor(self):
        """O que a página do editor mostra ao abrir: {"original", "nome", "icone", "blocos", "variaveis"} e, se há pontos marcados, "resolucao"; None se não há editor aberto."""
        with self._trava:
            if not self._editando:
                return None
            original = self._editando["original"]
        fluxo = next((f for f in self.listar_fluxos()["fluxos"] if f["nome"] == original), None)
        if fluxo is None:  # fluxo novo (ou apagado por fora): começa vazio
            return {"original": None, "nome": "", "icone": ICONES_PADRAO["fluxo"], "blocos": [], "variaveis": []}
        return {"original": original, "nome": original, "icone": fluxo["icone"], "blocos": fluxo["blocos"], "variaveis": fluxo.get("variaveis", [])} | ({"resolucao": fluxo["resolucao"]} if "resolucao" in fluxo else {})

    def executaveis_abertos(self):
        """Os nomes dos executáveis com janela aberta agora, sem repetir e em ordem alfabética; vazio se o Windows não os lista."""
        try:
            nomes = self._dispositivo.executaveis_abertos()
        except Exception:
            return []
        return sorted(set(nomes), key=str.casefold)

    def _referencia(self, nome):
        """O arquivo da imagem de referência `nome` para o editor: o print novo ainda não salvo ou o da pasta do fluxo aberto; None se não existe."""
        if type(nome) is not str or not REFERENCIA.fullmatch(nome):
            return None
        original = self._editando["original"] if self._editando else self._ajustando
        achados = [self._rascunho / nome] + ([self._fluxos / original / nome] if original else [])
        return next((a for a in achados if a.is_file()), None)

    def imagem_da_referencia(self, nome):
        """A imagem de referência `nome` como data URL, para a miniatura do painel; None se não existe."""
        with self._trava:
            arquivo = self._referencia(nome)
            try:
                return f"data:image/png;base64,{base64.b64encode(arquivo.read_bytes()).decode()}" if arquivo else None
            except OSError:
                return None

    def variaveis_editaveis(self, fluxo):
        """As variáveis editáveis do fluxo `fluxo`, inteiras, com os valores que ele tem agora (o editor mostra o do fluxo e deixa dar um valor próprio); vazio se não dá para ler."""
        try:
            return [v for v in ler_fluxo(self._fluxos / f"{fluxo}.json").get("variaveis", []) if v.get("editavel")]
        except ERROS_DE_LEITURA:
            return []

    def lacos_editaveis(self, fluxo):
        """Os laços editáveis do fluxo `fluxo`, na ordem do fluxo, com o número que têm agora: {nome, tipo, vezes} ou {nome, tipo, limite}; vazio se não dá para ler."""
        try:
            blocos = ler_fluxo(self._fluxos / f"{fluxo}.json")["blocos"]
        except ERROS_DE_LEITURA:
            return []
        return [{"nome": b["editavel"], "tipo": b["tipo"]} | ({"vezes": b["vezes"]} if b["tipo"] == "repetir" else {"limite": b["limite"]})
                for b in blocos_de(blocos, *LACOS) if "editavel" in b]

    def condicoes_editaveis(self, fluxo):
        """As condições editáveis do fluxo `fluxo`, na ordem do fluxo: {nome, modo, x, y, largura, altura, semelhanca, resolucao (a do fluxo, em que a área
        própria é marcada), miniatura (a imagem dele, como data URL, ou None)}; vazio se não dá para ler."""
        try:
            lido = ler_fluxo(self._fluxos / f"{fluxo}.json")
        except ERROS_DE_LEITURA:
            return []

        def miniatura(referencia):
            try:
                return f"data:image/png;base64,{base64.b64encode((self._fluxos / fluxo / referencia).read_bytes()).decode()}"
            except OSError:
                return None

        return [{"nome": c["editavel"], "modo": c.get("modo", "igual"), "resolucao": lido.get("resolucao"), "miniatura": miniatura(c["referencia"])}
                | {k: c[k] for k in ("x", "y", "largura", "altura", "semelhanca")} for c in condicoes_editaveis(lido["blocos"]).values()]

    def salvar_ajuste(self, nome, valores, lacos, imagens=None):
        """O ajuste rápido (ADR 0009): muda as variáveis, laços e condições editáveis do próprio fluxo `nome`, nas formas dos valores próprios
        ({variável: campos}, {laço: número}, {condição: área e referência}), e salva como o editor. Devolve o motivo, se for recusado."""
        imagens = {} if imagens is None else imagens
        if not all(type(x) is dict and all(type(n) is str and type(c) is dict for n, c in x.items()) for x in (valores, lacos, imagens)):
            return "O ajuste não está no formato esperado."
        with self._trava:  # do ler ao salvar: o editor não abre este fluxo no meio
            if self._em_edicao("fluxo", nome):
                return "Feche o editor antes de ajustar este fluxo."
            arquivo = self._arquivo(nome, self._fluxos)
            if not arquivo or not arquivo.is_file():
                return "Esse fluxo não existe mais."
            try:
                lido = ler_fluxo(arquivo)
            except ERROS_DE_LEITURA:
                return "Não foi possível ler o fluxo."
            variaveis, blocos = lido.get("variaveis", []), lido["blocos"]
            if motivo := motivo_dos_valores(valores, variaveis) or motivo_dos_lacos(lacos, blocos) or motivo_das_condicoes(imagens, blocos):
                return motivo
            blocos = com_condicoes_proprias(com_lacos_proprios(blocos, lacos), imagens)
            self._ajustando = arquivo.stem
            try:
                motivo = self._salvar_fluxo(arquivo.stem, blocos, arquivo.stem, None, lido.get("resolucao"), com_valores_proprios(variaveis, valores), {}, {})
            finally:
                self._ajustando = None
        return motivo["motivo"] if isinstance(motivo, dict) else motivo

    def inteligencia_artificial(self):
        """{"transcritor": o estado (veja Modelos.estado), "modelos": os do bloco AI, cada um com o estado, "id", "nome", "sobre", "recomendado", "em_uso",
        "grande" (não deve caber na memória do PC), "niveis" do raciocínio e o "nivel" dele}."""
        em_uso, memoria = self._modelo_em_uso(), self._dispositivo.memoria()
        return {"transcritor": self._modelos.estado(modelos.TRANSCRITOR), "modelos": [
            self._modelos.estado(id) | {
                "id": id, "nome": m["nome"], "sobre": m["sobre"], "recomendado": m["recomendado"], "em_uso": id == em_uso,
                "grande": sum(a["tamanho"] for a in modelos.CATALOGO[id]) + modelos.RESTO_DO_PC > memoria,
                "niveis": m["raciocinio"], "nivel": self._nivel(id),
            }
            for id, m in modelos.MODELOS.items()
        ]}  # fmt: skip

    def _modelo_em_uso(self):
        return self._modelos.em_uso(self._ia["modelo"], modelos.MODELOS)

    def _ai_em_uso(self):
        """(os arquivos do modelo em uso, as opções dele {se raciocina: opções}), ou None sem nenhum baixado."""
        em_uso = self._modelo_em_uso()
        return em_uso and (self._modelos.arquivos(em_uso), {False: modelos.raciocinio(em_uso), True: modelos.raciocinio(em_uso, self._nivel(em_uso))})

    def _nivel(self, modelo):
        niveis, escolhido = modelos.MODELOS[modelo]["raciocinio"], self._ia["raciocinio"].get(modelo)
        return escolhido if escolhido in niveis else niveis[0]

    def _salvar_ia(self, **mudou):
        with self._trava:
            nova = self._ia | mudou
            try:
                escrever_json(self._config, ler_config(self._config) | {"ia": nova})
            except OSError:
                return "Não foi possível salvar a escolha."
            self._ia = nova
        self._notificar("modelos", self.inteligencia_artificial())

    def usar_modelo(self, modelo):
        """Põe em uso um modelo baixado. Devolve o motivo, se for recusado."""
        if modelo not in modelos.MODELOS or not self._modelos.pronto(modelo):
            return "Baixe o modelo antes de usá-lo."
        return self._salvar_ia(modelo=modelo)

    def definir_raciocinio(self, modelo, nivel):
        """Guarda o nível do raciocínio de um modelo. Devolve o motivo, se for recusado."""
        if modelo not in modelos.MODELOS or nivel not in modelos.MODELOS[modelo]["raciocinio"]:
            return "Esse modelo não tem esse nível de raciocínio."
        return self._salvar_ia(raciocinio=self._ia["raciocinio"] | {modelo: nivel})

    def baixar_modelo(self, item):
        """Baixa o transcritor ou um modelo, com o motor se faltar (o evento "modelos" leva o progresso). Devolve o motivo, se não dá para começar."""
        if item not in modelos.CATALOGO:
            return "Esse modelo não existe."
        return self._modelos.baixar(item)

    def abrir_inteligencia_artificial(self):
        """O editor pede a tela de download: a janela principal vem para a frente na aba dela, e o editor continua aberto."""
        self._janela("mostrar")
        self._notificar("abrir_ia")

    def cancelar_download(self):
        self._modelos.cancelar()

    def apagar_modelo(self, item):
        with self._trava:
            if item not in modelos.CATALOGO:
                return "Esse modelo não existe."
            if self._execucao:
                return "Pare a execução antes de apagar."
            if self._teste:
                return "Cancele o teste do bloco AI antes de apagar."
            return self._modelos.apagar(item)

    def motivo_da_conta(self, conta):
        """Por que a conta do Calcular não se lê, para o campo dizer enquanto se escreve, ou None."""
        return motivo_da_conta(conta)

    def motivo_da_variavel(self, variavel, outras):
        """Por que a variável do painel não serve (`outras`: as outras variáveis do fluxo, só os nomes ou inteiras), ou None."""
        return motivo_da_variavel(variavel, outras if isinstance(outras, list) else [])

    def usos_da_variavel(self, blocos, nome, variaveis=()):
        """Onde a variável `nome` é usada nos `blocos` do editor: um texto por uso, como "Digitar texto (bloco 2 › ENTÃO › 1)".
        Com as `variaveis` do fluxo, também as junções e as variáveis que percorrem o array `nome`."""
        mesmo = lambda outro: str(outro).casefold() == str(nome).casefold()  # noqa: E731
        usos = [f"{rotulo} (bloco {onde_na_fila(caminho)})" for caminho, _, usada, rotulo in usos_de_variaveis(blocos) if mesmo(usada)]
        for v in variaveis if isinstance(variaveis, list) else []:
            if isinstance(v, dict) and (v.get("regra") == "juncao" and any(map(mesmo, v.get("arrays", ()))) or v.get("regra") == "percorrer" and mesmo(v.get("array"))):
                usos.append(f"Junção do array {v['nome']}" if v["regra"] == "juncao" else f"Variável {v['nome']}, que percorre o array")
        return usos

    def renomear_variavel(self, blocos, nome, novo):
        """Os `blocos` do editor com a variável `nome` trocada por `novo`, nos blocos, nos textos e nas condições."""
        return trocar_variavel(blocos, nome, novo)

    def testar_condicao(self, condicao):
        """"Testar agora": esconde o editor, avalia a condição (como ela está, com a negação) e o mostra de novo. Devolve {"resultado": bool}
        ou {"motivo"}, se a condição está incompleta, não dá para testar agora ou a avaliação falhou."""
        if motivo := motivo_da_condicao(condicao):
            return {"motivo": motivo}
        if condicao["tipo"] == "variavel":
            return {"motivo": "O valor de uma variável só existe durante a execução: não dá para testar agora."}
        if condicao.get("temporario"):
            return {"motivo": "O print temporário só existe durante a execução: não dá para testar agora."}
        with self._trava:
            if self._etapas is not None or self._execucao or self._marcando:
                return {"motivo": "Não dá para testar durante uma gravação, execução ou marcação."}
            if condicao["tipo"] == "imagem":
                if not (arquivo := self._referencia(condicao["referencia"])):
                    return {"motivo": "A imagem de referência não existe mais. Tire o print de novo."}
                condicao = condicao | {"arquivo": str(arquivo)}
            self._editor("esconder")
            try:
                if condicao["tipo"] in ("cor", "imagem", "texto"):  # a janela do editor precisa sumir antes de a tela ser lida
                    self._dispositivo.esperar(self._dispositivo.agora() + ESPERA_DO_EDITOR, Event())
                return {"resultado": Execucao(self._dispositivo).avaliar(condicao)}
            except SemOcr as erro:
                return {"motivo": str(erro)}
            except Exception:
                return {"motivo": "Não foi possível testar a condição."}
            finally:
                self._editor("mostrar")

    def modos_salvos(self):
        """Os modos salvos do bloco AI: {"modos": [{"nome", "modo": o do app de que partiu}], "aviso"}."""
        with self._trava:
            try:
                salvos, danificado = self._modos.ler()
            except OSError:
                return {"modos": [], "aviso": "Não foi possível ler os modos salvos."}
        aviso = "Parte dos modos salvos estava danificada e foi ignorada. Uma cópia do arquivo foi guardada." if danificado else None
        return {"modos": [{"nome": m["nome"], "modo": m["modo"]} for m in salvos], "aviso": aviso}

    def _com_os_modos(self, fazer, *args):
        with self._trava:
            try:
                return fazer(*args)
            except OSError as erro:
                return f"Não foi possível usar os modos salvos: {erro.strerror or erro}."

    def salvar_modo(self, nome, bloco, variaveis, substituir=False):
        """Guarda a configuração do `bloco` AI como o modo `nome`. Devolve o motivo, se for recusado, ou {"existe": nome}, se é preciso confirmar com `substituir`."""
        if motivo := self._motivo_do_bloco_ai(bloco, variaveis):
            return motivo
        return self._com_os_modos(self._modos.salvar, nome, bloco, variaveis, substituir is True)

    def renomear_modo(self, nome, novo):
        return self._com_os_modos(self._modos.renomear, nome, novo)

    def apagar_modo(self, nome):
        return self._com_os_modos(self._modos.apagar, nome)

    def usar_modo(self, nome, variaveis, ler):
        """O que o modo `nome` põe num bloco que lê `ler`, num fluxo com as `variaveis`, sem mudar nada: o de `Modos.usar`, ou o motivo."""
        return motivo_das_variaveis(variaveis) or self._com_os_modos(self._modos.usar, nome, variaveis, ler)

    def _motivo_do_bloco_ai(self, bloco, variaveis):
        """Por que o bloco não serve como modo; a variável que ele lê e os ramos não contam."""
        if not isinstance(bloco, dict) or bloco.get("tipo") != "ai" or not ai.forma_valida(bloco):
            return "O bloco não está no formato esperado."
        if motivo := ai.motivo_da_ai(bloco | {"ler": "x"}) or motivo_das_variaveis(variaveis):
            return motivo
        recusa = recusa_dos_usos([bloco | {"ler": None} | {ramo: [] for ramo in ai.RAMOS}], variaveis)
        return recusa and recusa["motivo"]

    def testar_ai(self, bloco, variaveis, entrada):
        """O Testar do bloco AI: pergunta ao modelo com o `bloco` e as `variaveis` como estão no painel, sem clicar nem mudar nada. `entrada`: {"texto"}
        ou {"imagem": o recorte que a janela de marcar tirou}. Devolve o motivo, se não começou; o resultado vem em `teste_da_ai`."""
        if not isinstance(bloco, dict) or bloco.get("tipo") != "ai" or not ai.forma_valida(bloco):
            return "O bloco não está no formato esperado."
        bloco = bloco | {ramo: [] for ramo in ai.RAMOS}  # o que há nos ramos não importa para a resposta
        if motivo := ai.motivo_da_ai(bloco) or motivo_das_variaveis(variaveis):
            return motivo
        if recusa := recusa_dos_usos([bloco], variaveis):
            return recusa["motivo"]
        texto, imagem = entrada.get("texto"), None
        with self._trava:
            if motivo := self._motivo_para_nao_perguntar():
                return motivo
            if type(texto) is not str:
                if not self._modelos.pronto(modelos.TRANSCRITOR):
                    return "O transcritor ainda não foi baixado. Baixe-o na aba Inteligência artificial."
                try:
                    imagem = self._referencia(entrada.get("imagem")).read_bytes()
                except (AttributeError, OSError):  # sem recorte, ou ele se foi com o editor anterior
                    return "Marque a área da tela que a AI vai ler."
            em_uso, transcritor = self._ai_em_uso(), self._modelos.arquivos(modelos.TRANSCRITOR)
            self._perguntar("testar", lambda interromper: testar_o_bloco(self._motor, transcritor, em_uso, bloco, variaveis, texto, imagem, interromper))

    def sugerir_ai(self, objetivo, variaveis, ler=None):
        """A sugestão do Livre para o `objetivo` que o usuário escreveu: não muda nada. `variaveis`: as do fluxo como estão no editor; `ler`: a que o
        bloco lê. Devolve o motivo, se não começou; o resultado (o de `ler_sugestao`) vem em `teste_da_ai`, e `cancelar_teste_da_ai` o interrompe."""
        if type(objetivo) is not str or not objetivo.strip() or len(objetivo) > sugestao_da_ai.MAX_OBJETIVO:
            return f"Escreva o objetivo, com até {sugestao_da_ai.MAX_OBJETIVO} caracteres."
        if motivo := motivo_das_variaveis(variaveis):
            return motivo
        with self._trava:
            if motivo := self._motivo_para_nao_perguntar():
                return motivo
            em_uso = self._ai_em_uso()
            self._perguntar("sugerir", lambda interromper: sugestao_da_ai.sugerir(self._motor, em_uso, objetivo.strip(), variaveis, ler, interromper))

    def _motivo_para_nao_perguntar(self):
        if not self._editando:
            return "Abra o editor de fluxos para testar."
        if self._etapas is not None or self._execucao or self._marcando:
            return "Não dá para testar durante uma gravação, execução ou marcação."
        if self._teste:
            return "O teste anterior ainda não acabou."
        if not self._ai_em_uso():
            return "Nenhum modelo do bloco AI foi baixado. Baixe um na aba Inteligência artificial."

    def _perguntar(self, para, pergunta):
        """Faz a `pergunta` ao modelo noutra thread; o resultado fica para o `teste_da_ai`."""
        self._teste, self._resultado_do_teste = Event(), None
        Thread(target=self._esperar_a_ai, args=(para, pergunta, self._teste), daemon=True).start()

    def _esperar_a_ai(self, para, pergunta, interromper):
        inicio = self._dispositivo.agora()
        try:
            resultado = pergunta(interromper)
            resultado["segundos"] = self._dispositivo.agora() - inicio
        except Interrompido:
            resultado = {"cancelado": True}
        except Exception as erro:
            resultado = {"motivo": f"Não foi possível {para}: {erro}."}
        with suppress(Exception):
            self._motor.fechar()  # como na execução: o modelo só ocupa a memória enquanto é usado
        with self._trava:
            self._teste, self._resultado_do_teste = None, resultado

    def teste_da_ai(self):
        """O resultado do teste ou da sugestão, uma vez só (None enquanto não acabou): o de `teste_da_ai.testar` ou de `ler_sugestao` com os "segundos", {"cancelado": True} ou {"motivo"}."""
        with self._trava:
            resultado, self._resultado_do_teste = self._resultado_do_teste, None
            return resultado

    def cancelar_teste_da_ai(self):
        if teste := self._teste:
            teste.set()

    def fechar_editor(self):
        """Fecha o editor (a página já perguntou o que fazer com as alterações). Vale chamar mais de uma vez."""
        self.cancelar_teste_da_ai()
        with self._trava:
            if not self._editando:
                return
            self._editando = None
            shutil.rmtree(self._rascunho, ignore_errors=True)  # descartar as alterações descarta os prints novos
        self._editor("fechar")

    def salvar_fluxo(self, nome, blocos, original=None, icone=None, resolucao=None, variaveis=None, renomeadas=None, editaveis_renomeados=None):
        """Cria o fluxo `nome` ou, com `original`, edita e renomeia esse fluxo (a partição fica como está; o novo não tem). Sem
        `icone`, o fluxo novo fica com o padrão e o editado mantém o dele. `blocos`: a árvore do editor; `resolucao`: a da tela em que os pontos dos blocos foram marcados ([L, A]; sem pontos, é ignorada); `variaveis`: as variáveis do fluxo; `renomeadas`: {nome que a variável tinha ao abrir: nome de agora}, para os valores próprios dos outros fluxos a seguirem; `editaveis_renomeados`: o mesmo, dos laços editáveis. Devolve o motivo, se for
        recusado: um texto, ou {"motivo", "caminho"} se o problema é de um bloco (`caminho`: índice na fila, e, dentro de um
        bloco, o nome da fila e o índice, como [2, "entao", 0])."""
        textos = lambda d: {a: n for a, n in d.items() if type(a) is str and type(n) is str} if isinstance(d, dict) else {}  # noqa: E731
        motivo = self._salvar_fluxo(nome, blocos, original, icone, resolucao, variaveis or [], textos(renomeadas), textos(editaveis_renomeados))
        if motivo is None:
            with self._trava:
                if self._editando and self._editando["original"] == original:
                    self._editando["original"] = nome.strip()
            self._notificar("fluxos", None)
        return motivo

    def _recusar_blocos(self, blocos, caminho):
        """O motivo de recusar a fila `blocos` (que está em `caminho`, como em `salvar_fluxo`), ou None. Devolve {"motivo", "caminho"}
        para o problema de um bloco e um texto para o que não tem bloco."""
        for i, bloco in enumerate(blocos):
            aqui = [*caminho, i]
            if isinstance(bloco, dict) and bloco.get("tipo") in ("repetir", "repetir_ate"):
                if recusa := self._recusar_laco(bloco, aqui):
                    return recusa
                continue
            if isinstance(bloco, dict) and bloco.get("tipo") == "decisao":
                forma = {k for k in bloco if k != "tipo"} == {"juncao", "condicoes", "entao", "senao"} and type(bloco["entao"]) is list and type(bloco["senao"]) is list
                if not forma:
                    return "Um dos blocos do fluxo não está no formato esperado."
                if motivo := motivo_da_decisao(bloco):
                    return {"motivo": motivo, "caminho": aqui}
                if any(not self._referencia(r) for r in referencias_de([bloco])):
                    return {"motivo": "A imagem de referência não existe mais. Tire o print de novo.", "caminho": aqui}
                for ramo in ("entao", "senao"):
                    if recusa := self._recusar_blocos(bloco[ramo], [*aqui, ramo]):
                        return recusa
                continue
            if isinstance(bloco, dict) and bloco.get("tipo") == "ai":
                if not ai.forma_valida(bloco):
                    return "Um dos blocos do fluxo não está no formato esperado."
                if motivo := ai.motivo_da_ai(bloco):
                    return {"motivo": motivo, "caminho": aqui}
                for ramo in ai.RAMOS:
                    if recusa := self._recusar_blocos(bloco[ramo], [*aqui, ramo]):
                        return recusa
                continue
            if isinstance(bloco, dict) and bloco.get("tipo") in ACOES:
                if not bloco_valido(bloco):
                    return {"motivo": ACOES[bloco["tipo"]][1], "caminho": aqui}
                if bloco["tipo"] == "clicar_em" and bloco["modo"] == "imagem" and not self._referencia(bloco["referencia"]):
                    return {"motivo": "A imagem de referência não existe mais. Tire o print de novo.", "caminho": aqui}
                if bloco["tipo"] == "fluxo" and not (self._fluxos / f"{bloco['nome']}.json").is_file():
                    return {"motivo": f"O fluxo {bloco['nome']} não existe mais.", "caminho": aqui}
                if bloco["tipo"] == "fluxo" and bloco.keys() & {"valores", "lacos", "imagens"}:
                    try:
                        lido = ler_fluxo(self._fluxos / f"{bloco['nome']}.json")
                        motivo = ("valores" in bloco and motivo_dos_valores(bloco["valores"], lido.get("variaveis", []))
                                  or "lacos" in bloco and motivo_dos_lacos(bloco["lacos"], lido["blocos"])
                                  or "imagens" in bloco and motivo_das_condicoes(bloco["imagens"], lido["blocos"]))
                    except ERROS_DE_LEITURA:
                        motivo = "o fluxo está danificado"
                    if motivo:
                        return {"motivo": f'Valores próprios do fluxo {bloco["nome"]}: {motivo}', "caminho": aqui}
                    if any(not self._referencia(r) for r in referencias_de([bloco])):
                        return {"motivo": "A imagem de referência não existe mais. Tire o print de novo.", "caminho": aqui}
                continue
            if not (isinstance(bloco, dict) and bloco.get("tipo") == "gravacao" and item_com_nome({k: v for k, v in bloco.items() if k != "tipo"})):
                return "Um dos blocos do fluxo não está no formato esperado."
            if not bloco_valido(bloco):
                return {"motivo": f"{bloco['nome']}: a velocidade vai de 0,2× a 4×, e os ciclos de 1 a 99.", "caminho": aqui}
            arquivo = self._arquivo(bloco["nome"])
            if not arquivo or not arquivo.is_file():
                return {"motivo": f"A gravação {bloco['nome']} não existe mais.", "caminho": aqui}

    def _recusar_laco(self, bloco, aqui):
        """O motivo de recusar o laço (o bloco em `aqui`), ou None; vale também para o que há dentro dele."""
        ate = bloco["tipo"] == "repetir_ate"
        campos = {"juncao", "condicoes", "limite", "blocos"} if ate else {"vezes", "blocos"}
        if {k for k in bloco if k not in ("tipo", "editavel")} != campos or type(bloco["blocos"]) is not list:
            return "Um dos blocos do fluxo não está no formato esperado."
        if "editavel" in bloco and not nome_de_editavel_valido(bloco["editavel"]):
            return {"motivo": MOTIVO_DO_EDITAVEL, "caminho": aqui}
        if not editavel_do_laco_valido(bloco):
            return {"motivo": 'O "Repetir até" sem limite não pode ser editável por fora: não há número para mudar. Dê um limite a ele.', "caminho": aqui}
        if ate:
            if motivo := motivo_da_decisao(bloco, "repetição"):
                return {"motivo": motivo, "caminho": aqui}
            if not limite_valido(bloco["limite"]):
                return {"motivo": MOTIVO_DO_LIMITE, "caminho": aqui}
            if any(not self._referencia(r) for r in referencias_de([bloco])):
                return {"motivo": "A imagem de referência não existe mais. Tire o print de novo.", "caminho": aqui}
        elif not vezes_validas(bloco["vezes"]):
            return {"motivo": MOTIVO_DAS_VEZES, "caminho": aqui}
        if not bloco["blocos"] and not ate:  # o "Repetir até" vazio é o jeito de esperar algo aparecer
            return {"motivo": "Coloque ao menos um bloco dentro do laço.", "caminho": aqui}
        return self._recusar_blocos(bloco["blocos"], [*aqui, "blocos"])

    def _salvar_fluxo(self, nome, blocos, original, icone, resolucao, variaveis, renomeadas, editaveis_renomeados):
        if not isinstance(nome, str):
            return motivo_do_nome("", "o fluxo")
        nome = nome.strip()
        if motivo := motivo_do_nome(nome, "o fluxo"):
            return motivo
        if motivo := self._motivo_do_icone(icone):
            return motivo
        if not isinstance(blocos, list) or not blocos:
            return "Adicione ao menos uma gravação ao fluxo."
        if recusa := self._recusar_blocos(blocos, []) or recusa_dos_editaveis(blocos):
            return recusa
        if caminho := caminho_do_ciclo(self._grafo_de_fluxos(nome, blocos, original), nome):
            return f"Um fluxo não pode conter a si mesmo, nem por outro fluxo: {caminho}."
        if motivo := motivo_das_variaveis(variaveis):
            return motivo
        if recusa := recusa_dos_usos(blocos, variaveis) or recusa_dos_temporarios(blocos):
            return recusa
        if tem_pontos(blocos):
            if not resolucao_valida(resolucao):
                return "Marque os pontos de novo: a resolução da tela em que foram marcados se perdeu."
        else:
            resolucao = None  # um fluxo sem pontos não tem resolução
        with self._trava:
            repeticao, tempo, blocos_antes = 1, None, []
            if original is not None:
                antigo = self._arquivo(original, self._fluxos)
                if not antigo or not antigo.is_file():
                    return "Esse fluxo não existe mais."
                with suppress(*ERROS_DE_LEITURA):
                    antigo_lido = ler_fluxo(antigo)
                    repeticao, tempo, blocos_antes = antigo_lido["repeticao"], antigo_lido.get("tempo"), antigo_lido["blocos"]
            blocos = arredondar(blocos)
            dados = dados_do_fluxo(repeticao, blocos, tempo, resolucao, variaveis)
            destino = self._fluxos / f"{nome}.json"
            if original is None:
                try:
                    self._fluxos.mkdir(exist_ok=True)
                    escrever_json(destino, dados, novo=True)
                except FileExistsError:
                    return "Já existe um fluxo com esse nome."
                except OSError:
                    return "Não foi possível salvar o fluxo. Tente um nome mais curto."
                try:
                    self._organizar("fluxo", lambda itens, ps: item_novo(itens, ps, nome, icone, ICONES_PADRAO["fluxo"]))
                except OSError:
                    with suppress(OSError):
                        destino.unlink()
                    return "Não foi possível salvar o ícone e a partição do fluxo."
                self._guardar_referencias(nome, None, blocos)
                return
            trocou = nome != original
            if trocou:
                try:
                    antigo.rename(destino)  # recusa destino existente; só maiúsculas troca o mesmo arquivo
                except FileExistsError:
                    return "Já existe um fluxo com esse nome."
                except OSError:
                    return "Não foi possível renomear o fluxo. Ele pode estar em uso; tente um nome mais curto."
            try:
                antes = self._organizar(
                    "fluxo",
                    lambda itens, ps: mudar_item(itens, ps, original, nome, icone, ICONES_PADRAO["fluxo"]),
                )
            except OSError:
                if trocou:
                    with suppress(OSError):
                        destino.rename(antigo)
                return "Não foi possível salvar o ícone e a partição do fluxo."
            try:
                escrever_json(destino, dados)
            except OSError:
                if trocou:
                    with suppress(OSError):
                        destino.rename(antigo)
                self._desfazer(antes)
                return "Não foi possível salvar o fluxo."
            self._guardar_referencias(nome, original, blocos)
            self._atualizar_fluxos(original, nome, "fluxo", variaveis, renomeadas, blocos, editaveis_renomeados, blocos_antes)
            if original:
                self._apagar_ponto(original)
            self._apagar_ponto(nome)
            if trocou:
                self._agenda.renomear("fluxo", original, nome)
            if self._selecao == ("fluxo", original):
                self._selecao = ("fluxo", nome)

    def _guardar_referencias(self, nome, original, blocos):
        """Põe na pasta do fluxo `nome` (que antes se chamava `original`) as imagens de referência que as condições de `blocos` usam, vindas do editor
        ou da pasta antiga, e apaga as que nenhuma usa mais."""
        usadas, pasta = referencias_de(blocos), self._fluxos / nome
        try:
            if original and original != nome and (self._fluxos / original).is_dir():
                (self._fluxos / original).rename(pasta)
            if usadas:
                pasta.mkdir(exist_ok=True)
            for usada in usadas:
                if (novo := self._rascunho / usada).is_file():
                    shutil.move(novo, pasta / usada)
            for arquivo in pasta.glob("*") if pasta.is_dir() else ():
                if arquivo.name not in usadas:
                    arquivo.unlink()
            if pasta.is_dir() and not usadas:
                pasta.rmdir()
        except OSError:
            self._notificar("aviso", "Não foi possível guardar as imagens de referência do fluxo.")

    def iniciar_marcacao(self, resolucao=None, cor=False, referencia=False, principal=False):
        """Esconde o editor, tira o print da tela e abre a janela de marcar. `resolucao`: a dos pontos que o fluxo já tem ([L, A]); sem ela,
        vale a escolha de "Gravar em". `cor`: a janela devolve também a cor do pixel marcado (só de um ponto). `referencia`: só vale uma área, e
        o App tira o print dela (o nome vem em "referencia" no resultado). A tela troca para ela, como numa gravação (ADR 0003), e volta ao fim. O resultado vem em `marcacao`.
        `principal`: quem pede é o ajuste rápido, e é a janela principal que sai da frente, só com o editor fechado (ADR 0009). Devolve o motivo, se não começou."""
        janela = self._janela if principal else self._editor
        with self._trava:
            if principal and self._editando:
                return "Feche o editor para marcar na tela pelo ajuste rápido."
            if not principal and not self._editando:
                return "Abra o editor de fluxos para marcar na tela."
            if self._marcando:
                return "Já está marcando na tela."
            if self._etapas is not None or self._execucao:
                return "Não dá para marcar durante uma gravação ou execução."
            if resolucao is None:
                resolucao = self.gravar_em()["escolha"]
            elif not resolucao_valida(resolucao):
                return "A resolução do fluxo não é válida."
            dispositivo, trocar = self._dispositivo, bool(resolucao) and resolucao != self._dispositivo.resolucao()
            if trocar and (motivo := self._motivo_da_resolucao(resolucao, "O fluxo", "desde que o fluxo foi marcado")):
                return motivo
            janela("esconder")
            if trocar:
                try:
                    dispositivo.trocar_resolucao(*resolucao)
                except OSError:
                    janela("mostrar")
                    return f"Não foi possível trocar a tela para {resolucao[0]}×{resolucao[1]}."
            try:
                with tempfile.TemporaryDirectory() as pasta:
                    arquivo = Path(pasta) / "tela.png"
                    area = dispositivo.guardar_print(arquivo)
                    imagem = base64.b64encode(arquivo.read_bytes()).decode()
            except Exception:  # a falha do print vem do Windows, em qualquer tipo
                if trocar:
                    with suppress(Exception):
                        dispositivo.restaurar_resolucao()
                janela("mostrar")
                return "Não foi possível tirar o print da tela."
            self._marcando = {"imagem": f"data:image/png;base64,{imagem}", "area": area, "resolucao": dispositivo.resolucao(), "trocou": trocar, "cor": bool(cor), "referencia": bool(referencia), "janela": janela}
            self._marcado = None
            self._marcador("abrir")

    def imagem_para_marcar(self):
        """O que a janela de marcar mostra: {"imagem" (data URL), "area" ([x, y, largura, altura] da tela nela)}; None se ninguém pediu."""
        marcando = self._marcando
        return {"imagem": marcando["imagem"], "area": marcando["area"]} | ({"cor": True} if marcando["cor"] else {}) | ({"referencia": True} if marcando["referencia"] else {}) if marcando else None

    def marcado(self, resultado):
        """A janela de marcar entrega o que o usuário marcou, em pixels da tela: {"ponto": [x, y]} (com "cor": "#RRGGBB", se a janela a pediu) ou {"area": [x, y, largura, altura]}.
        Devolve o motivo, se não está no formato (a janela segue aberta)."""
        def inteiros(valor, n):
            return isinstance(valor, list) and len(valor) == n and all(coordenada(i) for i in valor)

        with self._trava:
            if not self._marcando:
                return
            if isinstance(resultado, dict) and resultado.keys() in ({"ponto"}, {"ponto", "cor"}) and inteiros(resultado["ponto"], 2) and (
                "cor" not in resultado or type(resultado["cor"]) is str and HEX_DE_COR.fullmatch(resultado["cor"])
            ):
                marcado = {"ponto": resultado["ponto"]} | ({"cor": resultado["cor"]} if "cor" in resultado else {})
            elif isinstance(resultado, dict) and resultado.keys() == {"area"} and inteiros(resultado["area"], 4) and min(resultado["area"][2:]) > 0:
                marcado = {"area": resultado["area"]}
            else:
                return "A marcação não está no formato esperado."
            if self._marcando["referencia"] and "area" not in marcado:
                return "Arraste para marcar uma área."
            self._terminar_marcacao(marcado | {"resolucao": self._marcando["resolucao"]})

    def cancelar_marcacao(self):
        with self._trava:
            if self._marcando:
                self._terminar_marcacao({"cancelada": True})

    def marcacao(self):
        """O que foi marcado ({"ponto" ou "area", "resolucao"}) ou {"cancelada": True}, uma vez só; None enquanto não há nada."""
        with self._trava:
            marcado, self._marcado = self._marcado, None
            return marcado

    def _terminar_marcacao(self, resultado):
        marcando, self._marcando, self._marcado = self._marcando, None, resultado
        self._marcador("fechar")
        if marcando["referencia"] and "area" in resultado:  # antes de a tela voltar à resolução de antes, e com a janela de marcar já fora
            try:
                self._dispositivo.esperar(self._dispositivo.agora() + ESPERA_DO_EDITOR, Event())
                self._rascunho.mkdir(exist_ok=True)
                nome = f"{token_hex(8)}.png"
                self._dispositivo.recortar_tela(self._rascunho / nome, resultado["area"])
                self._marcado = resultado | {"referencia": nome}
            except Exception:
                self._marcado = {"cancelada": True, "motivo": "Não foi possível tirar o print da área."}
        if marcando["trocou"]:
            with suppress(Exception):
                self._dispositivo.restaurar_resolucao()
        marcando["janela"]("mostrar")

    def excluir_fluxo(self, nome):
        """Apaga um fluxo, nunca as gravações dele. Devolve o motivo, se for recusado."""
        with self._trava:
            arquivo = self._arquivo(nome, self._fluxos)
            if not arquivo:
                return "Esse fluxo não existe mais."
            if self._em_edicao("fluxo", nome):
                return "Feche o editor antes de excluir este fluxo."
            try:
                arquivo.unlink()
            except FileNotFoundError:
                erro = "Esse fluxo não existe mais."
            except OSError:
                return "Não foi possível excluir. O fluxo pode estar em uso."
            else:
                erro = None
            self._apagar_ponto(nome)
            if not erro:
                self._atualizar_fluxos(nome, None, "fluxo")
            shutil.rmtree(self._fluxos / nome, ignore_errors=True)  # as imagens de referência
            with suppress(OSError):
                self._organizar("fluxo", lambda itens, _: tirar_item(itens, nome))
            self._agenda.renomear("fluxo", nome, None)
            if self._selecao == ("fluxo", nome):
                self._selecao = None
            return erro

    def exportar(self, nome, gravacoes, fluxos):
        """Salva num `.clicker` (zip) as gravações e os fluxos marcados, mais as gravações dos fluxos. Devolve {"erro"}, {"salvo": nome do
        arquivo} ou {} se o usuário cancelou a janela de salvar. Formato: exportacao.json ({"versao", "nome"}), gravacoes/<nome>.json, fluxos/<nome>.json e imagens/<fluxo>/<referência>.png (as imagens de referência das condições)."""
        nome = nome.strip() if isinstance(nome, str) else ""
        if motivo := motivo_do_nome(nome, "a exportação"):
            return {"erro": motivo}
        if not all(isinstance(lista, list) and all(isinstance(n, str) for n in lista) for lista in (gravacoes, fluxos)):
            return {"erro": "Marque ao menos uma gravação ou um fluxo."}
        if not gravacoes and not fluxos:
            return {"erro": "Marque ao menos uma gravação ou um fluxo."}
        dados_dos_fluxos, dados_das_gravacoes, escolhidas, dados_das_imagens = {}, {}, {}, {}  # nome -> bytes do arquivo; casefold -> nome; "fluxo/arquivo.png" -> bytes
        lendo = None
        try:
            pendentes, vistos = list(fluxos), set()
            while pendentes:  # os marcados e, em qualquer profundidade, os que eles usam
                lendo = n = pendentes.pop(0)
                arquivo = self._arquivo(n, self._fluxos)
                fluxo = ler_fluxo(arquivo)
                n = next((e.stem for e in self._fluxos.glob("*.json") if e.stem.casefold() == n.casefold()), n)  # o nome como está no disco
                if n.casefold() in vistos:
                    continue
                vistos.add(n.casefold())
                pendentes += usos_de_fluxos(fluxo["blocos"])
                dados_dos_fluxos[n] = json.dumps(fluxo, indent=1)
                for imagem in referencias_de(fluxo["blocos"]):
                    dados_das_imagens[f"{n}/{imagem}"] = (self._fluxos / n / imagem).read_bytes()
                for item in gravacoes_de(fluxo["blocos"]):
                    escolhidas.setdefault(item["nome"].casefold(), item["nome"])
            for n in gravacoes:
                escolhidas.setdefault(n.casefold(), n)
            for n in escolhidas.values():
                lendo = n
                arquivo = self._arquivo(n)
                ler(arquivo)
                dados_das_gravacoes[n] = arquivo.read_bytes()
        except (AttributeError, *ERROS_DE_LEITURA):  # AttributeError: nome que não serve para arquivo
            return {"erro": f"Não foi possível ler {lendo} para exportar."}
        caminho = self._escolher_arquivo("salvar", f"{nome}{EXTENSAO}")
        if not caminho:
            return {}
        caminho = Path(caminho)
        if caminho.suffix.lower() != EXTENSAO:
            caminho = caminho.with_name(caminho.name + EXTENSAO)
        temporario = caminho.with_name(caminho.name + ".tmp")
        try:
            with zipfile.ZipFile(temporario, "w", zipfile.ZIP_DEFLATED) as zip:
                zip.writestr("exportacao.json", json.dumps({"versao": VERSAO_DA_EXPORTACAO, "nome": nome}, indent=1))
                for pasta, itens in (("gravacoes", dados_das_gravacoes), ("fluxos", dados_dos_fluxos), ("imagens", dados_das_imagens)):
                    for n, dados in itens.items():
                        zip.writestr(f"{pasta}/{n}" if pasta == "imagens" else f"{pasta}/{n}.json", dados)
            os.replace(temporario, caminho)
        except OSError:
            with suppress(OSError):
                temporario.unlink()
            return {"erro": "Não foi possível salvar o arquivo. Escolha outro lugar."}
        return {"salvo": caminho.name}

    def _ler_pacote(self, caminho):
        """Lê e confere o `.clicker`: {"nome", "gravacoes": {nome: dados}, "fluxos": {nome: dados}} ou lança um dos erros de leitura."""
        pacote = {"gravacoes": {}, "fluxos": {}, "imagens": {}}  # imagens: (fluxo, arquivo) -> bytes
        with zipfile.ZipFile(caminho) as z:
            if sum(i.file_size for i in z.infolist()) > MAX_IMPORTACAO:
                raise ValueError("arquivo grande demais")
            manifesto = json.loads(z.read("exportacao.json"))
            if manifesto["versao"] != VERSAO_DA_EXPORTACAO or type(manifesto["nome"]) is not str:
                raise ValueError("versão desconhecida")
            pacote["nome"] = manifesto["nome"].strip()
            if motivo_do_nome(pacote["nome"]):
                raise ValueError("nome da exportação inválido")
            vistos = set()
            for entrada in z.namelist():
                pasta, _, arquivo = entrada.partition("/")
                nome = arquivo.removesuffix(".json")
                if entrada == "exportacao.json":
                    continue
                if pasta == "imagens":
                    fluxo, _, imagem = arquivo.partition("/")
                    if motivo_do_nome(fluxo) or not REFERENCIA.fullmatch(imagem) or (fluxo, imagem) in pacote["imagens"]:
                        raise ValueError(f"entrada inesperada: {entrada}")
                    pacote["imagens"][fluxo, imagem] = z.read(entrada)
                    continue
                if pasta not in pacote or not arquivo.endswith(".json") or motivo_do_nome(nome) or (pasta, nome.casefold()) in vistos:
                    raise ValueError(f"entrada inesperada: {entrada}")
                vistos.add((pasta, nome.casefold()))
                dados = json.loads(z.read(entrada))
                pacote[pasta][nome] = conferir_gravacao(dados, entrada) if pasta == "gravacoes" else conferir_fluxo(dados, entrada)
        if any(fluxo not in pacote["fluxos"] for fluxo, _ in pacote["imagens"]) or any(
            (nome, imagem) not in pacote["imagens"] for nome, dados in pacote["fluxos"].items() for imagem in referencias_de(dados["blocos"])
        ):
            raise ValueError("as imagens de referência não batem com os fluxos")
        return pacote

    def _motivo_do_pacote(self, pacote):
        """Por que os fluxos do pacote não podem entrar junto com o que há agora no PC, ou None: uma gravação ou um fluxo de dentro que não veio nem existe, ou um ciclo."""
        existentes = {a.stem for a in self._gravacoes.glob("*.json")} | set(pacote["gravacoes"])
        presentes = {n.casefold() for n in pacote["fluxos"]} | {a.stem.casefold() for a in self._fluxos.glob("*.json")}
        for nome, dados in pacote["fluxos"].items():
            for g in gravacoes_de(dados["blocos"]):
                if g["nome"] not in existentes:
                    return f'O fluxo "{nome}" usa a gravação "{g["nome"]}", que não veio no arquivo nem existe neste PC.'
            for f in usos_de_fluxos(dados["blocos"]):
                if f.casefold() not in presentes:
                    return f'O fluxo "{nome}" usa o fluxo "{f}", que não veio no arquivo nem existe neste PC.'
        grafo = self._grafo_de_fluxos() | {n.casefold(): usos_de_fluxos(d["blocos"]) for n, d in pacote["fluxos"].items()}
        for nome in pacote["fluxos"]:
            if caminho := caminho_do_ciclo(grafo, nome):
                return f"Um fluxo não pode conter a si mesmo, nem por outro fluxo: {caminho}."

    def _conflitos(self, pacote):
        return [
            {"tipo": tipo, "nome": nome}
            for tipo, pasta, itens in (("gravacao", self._gravacoes, pacote["gravacoes"]), ("fluxo", self._fluxos, pacote["fluxos"]))
            for nome in itens
            if (pasta / f"{nome}.json").exists()
        ]

    def importar(self):
        """Abre um `.clicker` escolhido pelo usuário. Devolve {"erro"}, {} (cancelou), {"conflitos": [{"tipo", "nome"}]} (nomes que já
        existem: a página pergunta e chama `confirmar_importacao` ou `cancelar_importacao`) ou {"importado": {"particao", "gravacoes", "fluxos"}}."""
        caminho = self._escolher_arquivo("abrir", None)
        if not caminho:
            return {}
        with self._trava:
            self._importacao = None
            try:
                pacote = self._ler_pacote(caminho)
            except (zipfile.BadZipFile, zipfile.LargeZipFile, RuntimeError, EOFError, zlib.error, *ERROS_DE_LEITURA):
                return {"erro": "Esse arquivo está danificado ou não é uma exportação deste app."}
            if motivo := self._motivo_do_pacote(pacote):
                return {"erro": motivo}
            if conflitos := self._conflitos(pacote):
                self._importacao = pacote
                return {"conflitos": conflitos}
            return self._aplicar(pacote)

    def confirmar_importacao(self):
        """O "sim" do aviso de `importar`: substitui o que já existe. Mesmo retorno de `importar`, sem conflitos."""
        with self._trava:
            pacote, self._importacao = self._importacao, None
            if not pacote:
                return {"erro": "Não há importação para confirmar."}
            if motivo := self._motivo_do_pacote(pacote):  # o que existia pode ter sumido enquanto o usuário decidia
                return {"erro": motivo}
            return self._aplicar(pacote)

    def cancelar_importacao(self):
        self._importacao = None

    def _aplicar(self, pacote):
        """Grava tudo ou nada: o que falhar desfaz o que já foi escrito."""
        particao = pacote["nome"][:MAX_PARTICAO].rstrip()
        escritos, antes = [], []  # (arquivo, bytes de antes ou None); o organizacao.json de antes
        trocados = []  # (tipo, nome antigo) dos que o "sim" apagou com outras maiúsculas: as referências passam ao nome novo
        try:
            for tipo, pasta, itens in (("gravacao", self._gravacoes, pacote["gravacoes"]), ("fluxo", self._fluxos, pacote["fluxos"])):
                pasta.mkdir(exist_ok=True)
                for nome, dados in itens.items():
                    for antigo in [a for a in pasta.glob("*.json") if a.stem.casefold() == nome.casefold()]:  # apaga o item com o nome exato dele
                        escritos.append((antigo, antigo.read_bytes()))
                        antigo.unlink()
                        if antigo.stem != nome:
                            trocados.append((tipo, antigo.stem, nome))
                    arquivo = pasta / f"{nome}.json"
                    escritos.append((arquivo, arquivo.read_bytes() if arquivo.exists() else None))
                    escrever_json(arquivo, dados)
            for nome in pacote["fluxos"]:  # a pasta de imagens do fluxo importado toma o lugar da que existia
                pasta = self._fluxos / nome
                for antigo in pasta.glob("*") if pasta.is_dir() else ():
                    escritos.append((antigo, antigo.read_bytes()))
                    antigo.unlink()
            for (nome, imagem), dados in pacote["imagens"].items():
                (self._fluxos / nome).mkdir(exist_ok=True)
                arquivo = self._fluxos / nome / imagem
                escritos.append((arquivo, None))
                arquivo.write_bytes(dados)
            for tipo, itens in (("gravacao", pacote["gravacoes"]), ("fluxo", pacote["fluxos"])):
                if itens:
                    def mudar(guardados, particoes, tipo=tipo, itens=itens):
                        for nome in itens:
                            item_novo(guardados, particoes, nome, None, ICONES_PADRAO[tipo], particao)

                    antes.append(self._organizar(tipo, mudar))
        except OSError:
            for anterior in reversed(antes):
                self._desfazer(anterior)
            for arquivo, bytes_antigos in reversed(escritos):
                with suppress(OSError):
                    arquivo.unlink() if bytes_antigos is None else arquivo.write_bytes(bytes_antigos)
            return {"erro": "Não foi possível importar. Nada foi alterado."}
        for tipo, antigo, nome in trocados:
            self._atualizar_fluxos(antigo, nome, tipo)
            if tipo == "fluxo":
                self._apagar_ponto(antigo)
            self._agenda.renomear(tipo, antigo, nome)
        for nome in pacote["fluxos"]:
            self._apagar_ponto(nome)
        return {"importado": {"particao": particao, "gravacoes": len(pacote["gravacoes"]), "fluxos": len(pacote["fluxos"])}}

    def criar_particao(self, tipo, nome):
        """Cria uma partição vazia no fim das partições de `tipo`. Devolve o motivo, se for recusado."""
        nome = nome.strip() if isinstance(nome, str) else ""
        if motivo := motivo_da_particao(nome):
            return motivo
        if tipo not in TIPOS:
            return "Não foi possível criar a partição."
        with self._trava:
            atual, _ = self._particao(tipo, nome)
            if atual:
                return "Já existe uma partição com esse nome nesta aba."
            try:
                self._organizar(tipo, lambda _, particoes: particoes.append(nome))
            except OSError:
                return "Não foi possível criar a partição."

    def renomear_particao(self, tipo, nome, novo):
        """Troca o nome da partição `nome` das gravações ou dos fluxos (`tipo`) para todos os itens dela, numa só escrita.
        Devolve o motivo, se for recusado."""
        novo = novo.strip() if isinstance(novo, str) else ""
        if motivo := motivo_da_particao(novo):
            return motivo
        with self._trava:
            atual, particoes = self._particao(tipo, nome)
            if not atual:
                return "Essa partição não existe mais."
            if novo.casefold() != atual.casefold() and novo.casefold() in (p.casefold() for p in particoes):
                return "Já existe uma partição com esse nome nesta aba."

            def mudar(itens, particoes):
                particoes[particoes.index(atual)] = novo
                for entrada in itens.values():
                    if isinstance(entrada, dict) and isinstance(entrada.get("particao"), str) and entrada["particao"].casefold() == atual.casefold():
                        entrada["particao"] = novo

            try:
                self._organizar(tipo, mudar)
            except OSError:
                return "Não foi possível renomear a partição."

    def excluir_particao(self, tipo, nome):
        """Apaga uma partição vazia, nunca os itens. Devolve o motivo, se for recusado."""
        with self._trava:
            atual, _ = self._particao(tipo, nome)
            if not atual:
                return "Essa partição não existe mais."
            itens = self.listar()["gravacoes"] if tipo == "gravacao" else self.listar_fluxos()["fluxos"]
            if any(item["particao"] == atual for item in itens):
                return "Só dá para excluir uma partição vazia."

            def mudar(itens, particoes):
                particoes.remove(atual)
                for entrada in itens.values():  # sobra de um item que já não existe não pode voltar com um nome igual
                    if isinstance(entrada, dict) and isinstance(entrada.get("particao"), str) and entrada["particao"].casefold() == atual.casefold():
                        del entrada["particao"]

            try:
                self._organizar(tipo, mudar)
            except OSError:
                return "Não foi possível excluir a partição."

    def mover_item(self, tipo, nome, particao, indice):
        """Leva a gravação ou o fluxo `nome` (ou a lista deles, a Seleção, juntos e nessa ordem) para a partição `particao` (None: nenhuma)
        e para a posição `indice` dela, contada sem os próprios itens. A ordem de todo o destino passa a ficar guardada.
        Devolve o motivo, se for recusado."""
        nomes = [nome] if isinstance(nome, str) else nome
        if (tipo not in TIPOS or type(indice) is not int or indice < 0 or not isinstance(nomes, list) or not nomes
                or not all(isinstance(n, str) for n in nomes) or len(set(nomes)) < len(nomes)):
            return "Não foi possível mover."
        with self._trava:
            itens = self.listar()["gravacoes"] if tipo == "gravacao" else self.listar_fluxos()["fluxos"]
            existentes = {i["nome"] for i in itens}
            if not all(n in existentes for n in nomes):
                return "Esse item não existe mais."
            destino = None
            if particao is not None:
                destino, _ = self._particao(tipo, particao)
                if not destino:
                    return "Essa partição não existe mais."
            ordem = [i["nome"] for i in itens if i["particao"] == destino and i["nome"] not in nomes]
            ordem[indice:indice] = nomes

            def mudar(guardados, _):
                for posicao, n in enumerate(ordem):
                    chave = next((k for k in guardados if k.casefold() == n.casefold()), n)
                    entrada = guardados[chave] if isinstance(guardados.get(chave), dict) else {}
                    guardados[chave] = entrada | {"posicao": posicao}
                    if n in nomes:
                        guardados[chave].pop("particao", None)
                        if destino is not None:
                            guardados[chave]["particao"] = destino

            try:
                self._organizar(tipo, mudar)
            except OSError:
                return "Não foi possível mover. Nada foi alterado."

    def ordenar_particoes(self, tipo, nomes):
        """Guarda a nova ordem das partições de `tipo`: `nomes` tem de ser todas elas, cada uma uma vez. Devolve o motivo, se for recusado."""
        with self._trava:
            _, atuais = self._particao(tipo, None)
            if not isinstance(nomes, list) or sorted(map(str, nomes), key=str.casefold) != sorted(atuais, key=str.casefold) or not all(isinstance(n, str) for n in nomes):
                return "As partições mudaram. Tente de novo."
            nova = [next(p for p in atuais if p.casefold() == n.casefold()) for n in nomes]

            def mudar(_, particoes):
                particoes[:] = nova

            try:
                self._organizar(tipo, mudar)
            except OSError:
                return "Não foi possível mudar a ordem. Nada foi alterado."

    def _particao(self, tipo, nome):
        """(nome como está guardado ou None, partições) da partição `nome` de `tipo`."""
        particoes = self._lido(tipo)[1] if tipo in TIPOS else []
        achada = next((p for p in particoes if isinstance(nome, str) and p.casefold() == nome.casefold()), None)
        return achada, particoes

    def _motivo_do_alvo(self, tipo, nome):
        """Por que a gravação ou o fluxo não pode ser agendado, ou None."""
        arquivo = self._arquivo(nome, self._fluxos if tipo == "fluxo" else None)
        if not arquivo or not arquivo.is_file():
            return "Essa gravação não existe mais." if tipo == "gravacao" else "Esse fluxo não existe mais."
        if tipo == "fluxo":
            try:
                fluxo = ler_fluxo(arquivo)
            except ERROS_DE_LEITURA:
                return "Não foi possível ler o fluxo."
            todos = self._com_os_de_dentro(fluxo["blocos"])
            if any(item["ciclos"] is None for item in gravacoes_de(todos)):
                return 'O fluxo tem uma gravação que roda "até avançar": não dá para agendá-lo.'
            if any(laco["limite"] is None for laco in blocos_de(todos, "repetir_ate")):
                return 'O fluxo tem um "Repetir até" sem limite: dê um limite de voltas ou de tempo a ele para agendá-lo.'

    def agendamentos(self):
        """Os agendamentos, cada um com "proxima" e "seguinte" (ISO local, ou None)."""
        with self._trava:
            return self._agenda.listar()

    def salvar_agendamento(self, dados, id=None):
        """Cria o agendamento ou, com `id`, edita esse (veja `Agenda.salvar`). Devolve o motivo, se for recusado."""
        with self._trava:
            return self._agenda.salvar(dados, id)

    def excluir_agendamento(self, id):
        """Devolve o motivo, se for recusado."""
        with self._trava:
            return self._agenda.excluir(id)

    def ligar_agendamento(self, id, ligado):
        """Liga ou desliga. Ligar vale a partir de agora. Devolve o motivo, se for recusado."""
        with self._trava:
            return self._agenda.ligar(id, ligado)

    def pular_agendamento(self, id, pular=True):
        """Não roda só a próxima ocorrência (`pular=False` desfaz). Devolve o motivo, se for recusado."""
        with self._trava:
            return self._agenda.pular(id, pular)

    def nao_rodar(self, id, ocorrencia):
        """Não roda a ocorrência (ISO local) de um aviso. Devolve o motivo, se já começou, já passou ou deixou de valer."""
        with self._trava:
            return self._agenda.nao_rodar(id, ocorrencia)

    def conferir_agendamentos(self):
        """Avisa, roda, adia ou cancela os agendamentos. Uma thread o chama a cada segundo; nada começa depois de o app começar a fechar."""
        with self._trava:
            if not self._fechando:
                self._agenda.conferir()

    def _preparar_agendado(self, a):
        """(motivo, comecar) para a Agenda: o que impede de rodar o agendamento `a`, ou a função que começa a execução dele, com o rótulo."""
        passos, repeticao, tempo, variaveis, aviso = self._preparar(a["tipo"], a["nome"], a)
        if aviso:
            return aviso[0].lower() + aviso[1:].rstrip("."), None
        return None, lambda rotulo: self._iniciar(passos, repeticao, tempo, a["tipo"] == "fluxo", a["nome"], rotulo, variaveis=variaveis)

    def _impedimento(self, agendamento):
        """O que impede de executar agora, ou None."""
        if self._marcando:
            return "estava marcando na tela"
        if self._em_edicao(agendamento["tipo"], agendamento["nome"]):
            return "o fluxo estava aberto no editor"
        if self._dispositivo.tela_bloqueada():
            return "a tela estava bloqueada"
        if self._etapas is not None:
            return "uma gravação estava em andamento"
        if self._execucao:
            return "outra execução estava em andamento"
        if self._teste:
            return "um bloco AI estava sendo testado no editor"
        if self._sem_nome:
            return "uma gravação sem nome estava esperando"

    def janela_voltou(self):
        """Abrir o app durante a gravação a termina: os cliques nele não fazem parte da tarefa."""
        with self._trava:
            if self._etapas is not None:
                self._terminar_gravacao(pelo_app=True)

    def procurar_atualizacao(self):
        if nova := atualizacao.procurar(VERSAO, self._abrir_url):
            self._versao_nova = nova
            self._notificar("atualizacao", {"versao": nova["versao"]})

    def versao_nova(self):
        return self._versao_nova and self._versao_nova["versao"]

    def atualizar(self):
        """Baixa e instala a versão nova; o andamento chega em "atualizacao". Devolve o motivo, se não dá para atualizar agora."""
        with self._trava:
            if not self._versao_nova:
                return "Não há versão nova."
            if motivo := self._motivo_para_nao_atualizar():
                return motivo
            if not self._baixando:
                self._baixando = True
                Thread(target=self._atualizar, daemon=True).start()

    def _motivo_para_nao_atualizar(self):
        if self._etapas is not None or self._execucao:
            return "Não dá para atualizar durante uma gravação ou execução."
        if self._sem_nome:
            return f"{self._pendencia()} antes de atualizar."

    def _atualizar(self):
        arquivo = self._config.with_name("atualizacao.exe")
        try:
            atualizacao.baixar(
                self._versao_nova, arquivo, lambda p: self._notificar("atualizacao", {"progresso": p}), self._abrir_url
            )
            with self._trava:
                erro = self._motivo_para_nao_atualizar()  # começou durante o download
            if not erro and self._instalar(arquivo) is False:
                erro = "O app não pôde fechar para atualizar. Tente de novo."
        except Exception:
            erro = "Não foi possível atualizar. Verifique a internet e tente de novo."
        self._baixando = False
        if erro:
            self._notificar("atualizacao", {"erro": erro})

    def descartar(self):
        self._sem_nome = None

    def fechar(self):
        """Diz se o app pode fechar sem perder uma gravação."""
        with self._trava:
            self._fechando = True  # nenhum agendamento começa daqui em diante
            self.cancelar_teste_da_ai()
            execucao = self._execucao
            if self._marcando:
                self._terminar_marcacao({"cancelada": True})
        if execucao:
            execucao.parar()
            execucao.join()  # sem segurar a trava: a execução a pede ao terminar
        if self._registro:
            self._registro.esperar(1)  # a foto em andamento não pode segurar o fechamento
        with self._trava:
            if self._etapas is not None:
                self._terminar_gravacao(pelo_app=True)
            if self._sem_nome:
                self._notificar("aviso", "Salve ou descarte a gravação antes de fechar.")
            self._fechando = not self._sem_nome
            return self._fechando

    def _ao_atalho(self, nome):
        if nome == "gravar":
            self.gravar()
        elif nome == "executar":
            self.executar()
        elif nome == "avancar":
            self._avancar()

    def _escolhido(self, qual, atalho):
        """Roda numa thread do dispositivo: valida, aplica e salva o atalho que o usuário apertou."""
        with self._trava:
            repetido = next((k for k, a in self._atalhos.items() if k != qual and mesmo_atalho(atalho, a)), None)
            if digita(atalho):
                erro = "Teclas usadas para digitar ou editar texto precisam de Ctrl ou Alt."
            elif repetido:
                erro = f"Esse atalho já é o de {NOMES_DOS_ATALHOS[repetido]}."
            elif not self._dispositivo.atalho_livre(atalho):
                erro = "Esse atalho já é usado por outro programa."
            else:
                erro = None
                novos = self._atalhos | {qual: atalho}
                try:
                    escrever_json(self._config, ler_config(self._config) | {"atalhos": novos})
                except OSError:
                    erro = "Não foi possível salvar o atalho."
                else:
                    self._atalhos = novos
                    self._dispositivo.definir_atalhos(novos, self._ao_atalho)
            self._notificar("atalho", {"atalhos": self._atalhos, "erro": erro})

    def _tempo(self):
        return round(self._dispositivo.agora() - self._inicio, 4)

    def _terminar_gravacao(self, pelo_app=False):
        self._dispositivo.parar_captura()
        resolucao = self._dispositivo.resolucao()  # a escolhida, antes de restaurar
        if self._trocou_ao_gravar:
            self._trocou_ao_gravar = False
            with suppress(Exception):
                self._dispositivo.restaurar_resolucao()
        duracao = self._tempo()
        # um hook em andamento ainda pode acrescentar uma etapa depois do fim
        etapas, self._etapas = [etapa for etapa in self._etapas if etapa["tempo"] <= duracao], None
        etapas = arrumar(sem_ultimo_gesto(etapas) if pelo_app else etapas, duracao)
        if not etapas:
            self._notificar("fim", {"aviso": "Nada foi gravado."})
            return
        self._sem_nome = {
            "resolucao": resolucao,
            "escala": self._dispositivo.escala(),
            "duracao": duracao,
            "ajustes": {"velocidade": 1, "ciclos": None},
            "etapas": etapas,
        }
        self._notificar("fim", {"substituir": self._destino} if self._destino else {"nomear": True})

