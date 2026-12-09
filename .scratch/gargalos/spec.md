# Gargalos do code review de 2026-12-09

Status: ready-for-agent

## Problema

O code review de 2026-12-09 apontou três gargalos de manutenção:

1. **A fila de blocos é percorrida de muitos jeitos.** Os blocos são dicionários, e cada função que lê ou muda a árvore reescreve a descida pelas filas (`entao`, `senao`, `blocos`). O fluxo salvo é montado com a mesma expressão em três lugares. Esquecer um desses pontos ao mudar o formato apaga um campo sem aviso.
2. **A `App` faz tudo, num arquivo só.** `app.py` tem 3571 linhas, e a `App` tem 158 métodos e uns 40 campos: gravar, executar, agendar, editar, importar, organizar e atualizar dividem uma trava e um arquivo. O executor e os agendamentos quase não dependem do resto e continuam dentro dela.
3. **As regras do editor estão escritas duas vezes.** Os limites (999 vezes, 99999 voltas, 86400 segundos, 3600 s) e a regra de "o fluxo tem pontos marcados" estão no Python e de novo no JS, sem nada que confira as duas cópias. O `editor.js` tem 2126 linhas num arquivo só.

## Solução

Três tickets, nesta ordem: o 01 junta a descida pela árvore antes de o 02 mover o código. Senão, a bagunça só muda de arquivo.

- **01:** um jeito só de ler a árvore (`com_caminhos`), um de transformá-la (`mapear`) e um de montar o fluxo salvo (`dados_do_fluxo`).
- **02:** as funções soltas vão para `regras.py`, o executor vira a classe `Execucao` (`execucao.py`) e a máquina dos agendamentos vira a classe `Agenda` (`agendamentos.py`). A `App` continua sendo o objeto que o pywebview vê e passa as chamadas a elas. Isso resolve o item 3 da auditoria, e o 4 entra como comentário.
- **03:** o Python é a fonte dos limites. As cópias do editor são conferidas por um teste de contrato, e o `editor.js` se divide por partes, como os scripts da janela principal.

## Decisões

- **O comportamento não muda.** Nenhuma mensagem, arquivo, tela ou método público da `App` muda. O critério é a suíte inteira passar sem que um teste mude de sentido. Só mudam imports e o lugar onde um teste injeta uma falha.
- **Teste de contrato no lugar de entregar os limites em tempo de execução.** As páginas abrem por `file://`, então o JS não lê um JSON do disco. Para a `App` entregar os limites ao editor, seria preciso código novo dos dois lados, só para ter a mesma garantia. Um teste que abre o editor e compara as cópias com o Python pega a divergência com menos código.

## Fora do escopo

- **Juntar `bloco_valido` e `App._recusar_blocos`.** São dois validadores da mesma árvore: um diz só sim ou não ao ler o arquivo, o outro dá a mensagem ao salvar e também confere se os arquivos existem. Juntá-los muda a ordem em que os problemas são apontados. Fica para um ticket próprio, com testes de mensagem.
- **Tirar o estado global do editor (módulos ES).** A divisão do 03 segue o padrão da janela principal: scripts comuns que dividem as globais. Encapsular esse estado é reescrever a interface do editor.
