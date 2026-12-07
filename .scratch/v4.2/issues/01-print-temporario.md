# 01: Print temporário e condição com print temporário

**What to build:** a ação "Print guardado" ganha o modo "Temporário": uma foto da tela inteira, com nome, que só existe até o fim da execução do fluxo que a tirou. A condição de imagem pode comparar uma área da tela de agora com a mesma área de um print temporário. Spec: `.scratch/v4.2/spec.md`, histórias 1 a 20 e decisões de implementação.

**Blocked by:** None (can start immediately)

**Status:** done

**Classificação:** Delegável (Sonnet, com Ponytail e tdd)

**Toca:** `clicker_bot/app.py` (validação da ação e da condição, execução, "Testar agora", pasta temporária apagada no fim da execução e na abertura do app), `clicker_bot/dispositivo.py` (comparar a área de um print de tela inteira com a mesma área da tela de agora), dispositivo falso em `tests/conftest.py`, página do editor (`clicker_bot/ui/editor.*`), `tests/`.
**Não toca:** variáveis (formulário, validação), bloco de fluxo e valores próprios, autocompletar, exportar/importar, "Clicar em".

- [x] O arquivo do fluxo aceita a ação `{"tipo": "print", "temporario": "<nome>"}`; o nome tem de 1 a 40 caracteres e não é só espaço; sem `{variáveis}` interpretadas. O print guardado de antes continua igual.
- [x] O painel da ação "Print guardado" tem a escolha "Guardar na pasta" / "Temporário"; no temporário, o campo do nome; o cartão mostra que é temporário e o nome.
- [x] Executar a ação temporária fotografa a tela inteira sem criar nada na pasta de prints nem no histórico; tirar de novo com o mesmo nome troca o anterior.
- [x] O arquivo aceita a condição de imagem com `"temporario": "<nome>"` no lugar de `referencia` (área, semelhança, "não"; sem `modo`).
- [x] O painel da condição de imagem tem "Comparar com: imagem de referência / print temporário"; no print temporário, escolhe o nome numa lista dos prints temporários que as ações do fluxo tiram, marca a área (sem tirar print de referência) e só há o modo "A área é igual". O cartão diz o print temporário.
- [x] Salvar recusa a condição que cita um print temporário que nenhuma ação do mesmo fluxo tira, com o motivo.
- [x] Na execução, a condição compara a área da tela de agora com a mesma área do print, com a semelhança mínima e o "não", na decisão e no "Repetir até", e respeita a resolução do fluxo como a condição com referência.
- [x] Se a condição roda antes de o print existir, a execução para com "O print temporário X ainda não foi tirado."
- [x] Os prints temporários duram entre as repetições da execução; cada execução de fluxo de dentro tem os seus: o de fora não vê os do de dentro, nem o de dentro os do de fora.
- [x] Os arquivos temporários somem no fim da execução (inclusive parada ou erro) e os restos de uma execução interrompida somem na abertura do app.
- [x] "Testar agora" numa condição com print temporário devolve um aviso dizendo que esse print só existe durante a execução.
- [x] O recorte no dispositivo real considera a origem da tela virtual (pode ser negativa com dois monitores).

## Comments

- Fechado no commit ad200a5 (branch 01-print-temporario, juntada na v4.2). O recorte real com origem negativa fica para o teste real do ticket 05. Teste existente ajustado: `test_tela_tempo.py` passou a usar `exact=True`, porque "Temporário" contém "Tempo".
