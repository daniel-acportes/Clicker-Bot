# 05: Condição editável

**What to build:** uma condição de imagem com imagem de referência ("igual" ou "contém") pode ser marcada "Editável por fora", com um nome; no fluxo de fora, o painel do bloco do fluxo de dentro deixa remarcar a área e tirar outra imagem como valor próprio. Spec: `.scratch/v4.3/spec.md`, histórias 44 a 50, 62 e 63, e 51 a 61 para condições; ADR 0007 e 0008.

**Blocked by:** 04 (reaproveita a parte comum dos editáveis).

**Status:** ready-for-agent

**Classificação:** Delegável (Sonnet, com Ponytail e tdd).

**Toca:** `clicker_bot/app.py` (validação da condição e do bloco de fluxo, execução, atualização ao salvar o de dentro, limpeza de imagens e exportação), página do editor, `tests/`.
**Não toca:** `clicker_bot/dispositivo.py` (a comparação de imagem não muda), as listas.

- [ ] A condição de imagem com referência aceita `"editavel": "<nome>"`, em decisões e em "Repetir até", com o nome único entre os editáveis do fluxo; a condição com print temporário recusa.
- [ ] O painel da condição tem "Editável por fora" e o nome; o cartão mostra que é editável.
- [ ] O painel do bloco do fluxo de dentro lista as condições editáveis pelo nome, com a miniatura do fluxo de dentro; o valor próprio é marcado com os mesmos controles e regras do painel da condição (área na tela e imagem de referência); "Voltar ao do fluxo" apaga o valor.
- [ ] Salvar recusa valor próprio inválido (passa pela mesma validação da condição), dizendo o bloco e a condição.
- [ ] Executar usa a área e a imagem do valor próprio, respeitando a resolução como a condição do fluxo de dentro; o fluxo sozinho usa as dele.
- [ ] Salvar o fluxo de dentro: renomear leva o valor junto; apagar, desmarcar ou trocar entre "igual" e "contém" descarta, com aviso.
- [ ] A imagem de um valor próprio conta como em uso na limpeza e entra na exportação; importar traz a imagem.
