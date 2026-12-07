# 04: Ação "Clicar em" imagem

**What to build:** a ação "Clicar em", no modo imagem, procura um print de referência numa área marcada e clica no centro do que achou, esperando até o prazo. Spec: histórias 1, 2, 4 a 11, 13 a 16.

**Blocked by:** 03

**Status:** done

**Classificação:** Delegável (Sonnet, com Ponytail e tdd)

**Toca:** `clicker_bot/app.py` (ação, execução, resolução, imagens de referência), página do editor (torre de ações e painel), `tests/`.
**Não toca:** `clicker_bot/dispositivo.py` (a busca já existe pelo ticket 03), OCR, bloco Fluxo, exportação além de levar a imagem de referência da ação.

- [x] A torre de ações oferece "Clicar em", com ícone próprio, ao lado do Clique; o painel escolhe texto ou imagem (o texto chega no ticket 05).
- [x] No modo imagem: área marcada, print de referência tirado no editor, semelhança mínima (1 a 100 %, mesmo padrão da condição de imagem), botão (esquerdo, direito, meio), simples ou duplo, prazo de 0 a 3600 s (padrão 10).
- [x] Executar clica no centro da melhor ocorrência, com o botão e o duplo escolhidos, e registra o clique no histórico.
- [x] Sem achar, a ação procura de novo no máximo duas vezes por segundo até o prazo; prazo 0 procura uma vez; interromper e avançar cortam a espera.
- [x] Sem achar no prazo, a execução para com o motivo "não achou …" no histórico e na notificação.
- [x] A área entra na resolução do fluxo como o ponto do Clique; a imagem de referência segue as regras das outras (pasta do fluxo, renomeada, apagada e exportada com ele).
- [x] Salvar recusa a ação incompleta, com o motivo; o cartão mostra "Clicar na imagem na área em X, Y".

## Comments

- Fechado no commit "Fecha o ticket 04" (Sonnet na branch 04-clicar-em-imagem, 10a9c92, junta na v4.1 por squash; conferido pelo Opus). Bloco `{"tipo":"clicar_em","modo":"imagem","x","y","largura","altura","referencia","semelhanca","botao","duplo","prazo"}`: `x/y/largura/altura` é a área de procura, `semelhanca` inteiro de 1 a 100, `prazo` de 0 a 3600 (padrão 10). O ticket 05 estende `clicar_em_valido` com as chaves do modo texto, sem trocar o tipo.
- Marcação em duas etapas, sem mudar `iniciar_marcacao`: "Marcar a área de procura" (marcação normal) e "Tirar o print do elemento" (`referencia=True`; a área dessa etapa é descartada). O tamanho da referência vem do cabeçalho do PNG; o centro é o canto achado mais a metade dele. `_acao_clicar_em` procura até o prazo a cada `ESPERA_DO_LACO`, reusa `_acao_clique` com o centro (histórico igual ao do Clique), e sem achar levanta `RuntimeError("não achou a imagem na área em X, Y em N s")`, que vira o motivo no histórico e na notificação. `com_ponto_de`, `referencias_de` e `com_dados` incluem `clicar_em`: resolução do fluxo e imagem na pasta do fluxo (renomear, apagar, exportar, importar). Salvar recusa referência inexistente.
- Painel: chips "Procurar texto" (desabilitado até o ticket 05) e "Procurar imagem"; botão e duplo reaproveitam o painel do Clique (`data-tipo="clique clicar_em"`); ícone `touch_app`; cartão "Clicar na imagem na área em X, Y" ou "Marque a área e tire o print". Tela `editor-clicar-em` em `tests/capturas.py`.
- Testes: `tests/test_clicar_em.py` (30), `tests/test_tela_editor_clicar_em.py` (6); `test_tela_editor_acoes.py` passou a esperar sete ações. Suíte 2107 passed; `v2.py` sem falhas.
