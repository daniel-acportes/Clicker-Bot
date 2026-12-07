# 01: Bloco Fluxo (fluxo dentro de fluxo)

**What to build:** o editor ganha o bloco Fluxo, que roda outro fluxo salvo uma vez e segue. Nenhum fluxo pode conter a si mesmo, direta ou indiretamente. Spec: `.scratch/v4.1/spec.md`, histórias 23 a 30 e 35 a 38.

**Blocked by:** None (can start immediately)

**Status:** done

**Classificação:** Delegável (Sonnet, com Ponytail e tdd)

**Toca:** `clicker_bot/app.py` (validação do bloco, ciclos, execução, histórico, ponto de parada, agendamento), página do editor (`clicker_bot/ui/editor.*`), dispositivo falso se precisar, `tests/`.
**Não toca:** `clicker_bot/dispositivo.py`, exportar/importar, renomear/apagar fluxo (ticket 02), janela de exportar.

- [x] O arquivo do fluxo aceita o bloco `{"tipo": "fluxo", "nome": <nome do fluxo>}`, em qualquer fila (ramos e laços). Sem velocidade nem ciclos.
- [x] A torre do editor oferece o bloco Fluxo, com a lista dos fluxos salvos, sem o próprio fluxo e sem os fluxos que já o contêm, direta ou indiretamente.
- [x] Salvar recusa um fluxo que forma ciclo, com o caminho no motivo (ex.: "A › B › A"), e recusa um bloco Fluxo cujo fluxo não existe mais.
- [x] Executar roda o fluxo de dentro do primeiro ao último bloco, uma vez, e segue para o próximo bloco do de fora.
- [x] O fluxo de dentro tem as próprias variáveis, começando do valor inicial a cada vez que roda; as do de fora não mudam.
- [x] Interromper para tudo e solta as teclas presas; avançar funciona nas gravações de dentro.
- [x] Um erro dentro do fluxo de dentro (inclusive um ciclo vindo de arquivos editados fora do app, ou o fluxo apagado) para a execução com o motivo, dizendo o fluxo.
- [x] O histórico mostra uma linha "Fluxo X" e as linhas do fluxo de dentro recuadas abaixo dela.
- [x] Um fluxo com bloco Fluxo não tem ponto de parada.
- [x] O agendamento de um fluxo recusa como hoje se algum fluxo de dentro, em qualquer profundidade, tiver gravação "até avançar" ou "Repetir até" sem limite.
- [x] O cartão do bloco mostra o nome do fluxo de dentro.

## Comments

- Fechado no commit "Fecha o ticket 01" (Sonnet na branch 01-bloco-fluxo, fdf5c25, junta na v4.1 por squash; conferido pelo Opus). Bloco `{"tipo":"fluxo","nome"}` em qualquer fila. `App.fluxos_para_o_bloco(nome)` dá a lista do editor sem o próprio fluxo e sem os que o alcançam (grafo lido dos arquivos). Salvar recusa fluxo inexistente (com o caminho do bloco) e ciclo ("Um fluxo não pode conter a si mesmo, nem por outro fluxo: A › B › A."). `_fluxo` lê o arquivo na hora, cria as variáveis do zero e detecta ciclo pela pilha; um erro lá dentro vira `No fluxo "X": …`. Histórico: linha "Fluxo X" (`ramo` "fluxo") e as de dentro com `recuo`. Agendamento olha os de dentro em qualquer profundidade. Testes: `tests/test_fluxo_dentro.py` (23), `tests/test_tela_editor_fluxo.py` (3), um em `test_tela_historico.py`; `test_tela_editor.py` passou a esperar a sexta categoria da torre.
- Dívida: a lista do editor lê todos os fluxos a cada abertura da torre.
