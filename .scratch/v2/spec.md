# Versão 2: fluxos e regravar

Status: ready-for-agent

## Problema

O usuário tem gravações que precisa rodar em sequência, cada uma com a própria velocidade e o próprio número de ciclos, e hoje as inicia uma a uma. Quando uma gravação sai errada ou a tarefa muda, ele precisa excluí-la e gravar outra com o mesmo nome.

## Solução

Uma aba de fluxos, em que o usuário monta uma sequência de gravações salvas e a executa de uma vez. Uma barra lateral alterna entre as abas. No menu de cada gravação, "Regravar" troca o conteúdo dela sem mexer no nome nem nos ajustes.

## Histórias de usuário

### Navegar
1. Como usuário, quero uma barra lateral com as abas de gravações e fluxos, para alternar entre elas.
2. Como usuário, quero ver o nome da aba ao passar o mouse ou focar pelo teclado, para saber aonde o ícone leva.

### Montar fluxos
3. Como usuário, quero criar um fluxo com nome e gravações em ordem, para executá-las em sequência.
4. Como usuário, quero colocar a mesma gravação mais de uma vez no fluxo, para repeti-la em pontos diferentes.
5. Como usuário, quero arrastar as gravações para mudar a ordem, para ajustar a sequência.
6. Como usuário, quero que cada gravação entre com velocidade 1× e 1 ciclo, para montar o fluxo rápido.
7. Como usuário, quero mudar a velocidade e os ciclos de uma gravação só naquele ponto do fluxo, para não afetar a gravação original.
8. Como usuário, quero que uma gravação do fluxo repita até eu mandar avançar, para decidir na hora quando seguir.
9. Como usuário, quero editar e renomear um fluxo na mesma janela em que o criei, para corrigi-lo.
10. Como usuário, quero confirmar antes de excluir um fluxo, para não apagá-lo por engano.
11. Como usuário, quero que um nome repetido ou inválido seja recusado com explicação, para não perder outro fluxo.

### Executar fluxos
12. Como usuário, quero selecionar um fluxo e executá-lo com o mesmo atalho das gravações, para não decorar outro.
13. Como usuário, quero escolher quantas vezes o fluxo inteiro se repete, de 1 a 99 ou até parar, para controlar a repetição.
14. Como usuário, quero que o atalho de executar pare o fluxo inteiro na hora, para retomar o controle do computador.
15. Como usuário, quero um atalho que encerre só a gravação atual e siga para a próxima, para sair de uma repetição sem fim.
16. Como usuário, quero trocar esse atalho na tela de atalhos, para evitar conflito com outros programas.
17. Como usuário, quero ser avisado antes de começar se alguma gravação do fluxo não puder rodar, para o fluxo não parar no meio.

### Manter gravações
18. Como usuário, quero regravar uma gravação por cima da antiga, para corrigi-la sem refazer fluxos e ajustes.
19. Como usuário, quero confirmar a troca depois de regravar, para ficar com a antiga se a nova sair errada.
20. Como usuário, quero que renomear uma gravação valha nos fluxos, para eles continuarem funcionando.
21. Como usuário, quero saber quais fluxos usam uma gravação antes de excluí-la, para não os alterar sem querer.

## Decisões de implementação

- O `App` continua sendo o único módulo que a interface chama. Fluxos entram nele.
- Cada fluxo é um arquivo JSON em `fluxos/`, fora do git, com o nome do fluxo como nome do arquivo. Ele guarda a repetição do fluxo (nulo para "até parar") e a lista ordenada de gravações: nome, velocidade e ciclos (nulo para "até avançar").
- O fluxo aponta para a gravação pelo nome. Renomear a gravação atualiza os fluxos.
- Velocidade de 0,2× a 4× em passos de 0,1. Ciclos de 1 a 99 ou nulo. São as mesmas regras das gravações.
- Há uma só seleção no app: a última gravação ou o último fluxo selecionado. O botão e o atalho de executar agem sobre ela.
- O botão de executar abre um popup. Para um fluxo, ele mostra só a repetição, que começa em 1 e fica salva no fluxo. O título mostra o nome do que vai rodar, porque a seleção pode estar na outra aba. O atalho começa direto.
- Não há pausa extra entre as gravações nem entre as repetições.
- Antes de começar, o fluxo confere todas as gravações: existir, ser legível e ter a resolução atual. Se uma falhar, nada roda, e o aviso diz qual é.
- O atalho de avançar é inicialmente `Ctrl+Shift+F9`. Ele interrompe a gravação atual na hora, solta teclas e botões presos e segue para a próxima, mesmo com um número fixo de ciclos. Na última, segue para a próxima repetição ou termina. Fora de um fluxo, não faz nada.
- A gravação seguinte só começa depois que o usuário solta as teclas do atalho de avançar. Sem isso, os primeiros cliques sairiam com `Ctrl` e `Shift` apertados.
- Um `config.json` da v1, com dois atalhos, continua valendo: o terceiro entra com o valor inicial.
- "Regravar" usa a mesma captura de uma gravação nova. Ao terminar, pergunta se substitui. Até a confirmação, o arquivo antigo fica intacto. Nome, velocidade e ciclos são mantidos; etapas, duração e resolução são trocadas.
- Excluir uma gravação a tira de todos os fluxos, depois de uma confirmação que os lista. Um fluxo que ficar vazio continua salvo, mas não executa.
- A barra lateral é uma pílula vertical à esquerda, adaptação da navegação em trilha do `DESIGN.md`. O app abre em "Gravações".
- Na aba de fluxos, o botão "+" fica no lugar do botão de gravar. O atalho de gravar funciona nas duas abas, e salvar uma gravação leva à aba dela.

## Decisões de teste

- Os pontos de teste são os da v1: o `App` com dispositivo falso e pasta temporária, e a tela com Playwright sobre o mesmo `App`. Nenhum ponto novo.
- Um bom teste verifica o que o usuário observa: o arquivo salvo, o que foi enviado ao dispositivo, o que aparece na tela.
- O dispositivo real fica fora da suíte. Os tickets que o alteram terminam com um teste real, avisado antes.

## Fora do escopo

- Alterar, adicionar ou reordenar etapas de uma gravação.
- Fluxos dentro de fluxos, condições e pausas entre gravações.
- O .exe, que fica para quando o app for a outros computadores.

## Observações

- Segurar botão ou tecla já funciona. Conferido em 2026-12-04 com entradas reais do Windows: 2,02 s de tecla e 1,5 s de botão foram repetidos com o mesmo tempo.
- As melhorias da retro da v1 entram como um ticket pequeno, antes dos outros: guardar no projeto os testes reais (estão em `testes-reais/`, nesta pasta), rodar os testes a cada commit, barrar cores fixas com um teste e anotar no `CLAUDE.md` como abrir e testar o app.
- Trabalhar na branch `v2`, um ticket por vez, porque quase todos mexem na mesma tela.
- O repositório no GitHub é público.

## Implantação

- A divisão em tickets e a classificação foram aprovadas pelo usuário em 2026-12-04. Não é preciso perguntar de novo.
- **A implantação espera o usuário mandar começar.**
- Única obrigação do usuário: deixar o PC livre no teste real do ticket 05.
