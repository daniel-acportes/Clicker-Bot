# Versão 4.4: ajuste rápido na engrenagem do fluxo

Status: ready-for-agent

## Problema

Para trocar o valor de uma variável, a imagem de uma condição ou o número de um laço de um fluxo, o usuário abre o editor, acha o bloco ou a variável, muda e salva. Para quem só quer rodar o mesmo fluxo com outro valor, é caminho demais.

## Solução

O menu da engrenagem de um fluxo ganha "Ajuste rápido", quando o fluxo tem algo marcado como editável (variável, condição ou laço). Ele abre um popup com uma trilha de pílulas no topo, uma por editável, com o nome dele, e abaixo uma seção por editável, com o nome como cabeçalho e os campos do valor. Salvar muda o próprio fluxo, como o editor (ADR 0009). A pausa entre blocos, feita no fim da v4.3, entra no glossário.

## Histórias de usuário

1. Como usuário, quero um item "Ajuste rápido" no menu da engrenagem de um fluxo, para mudar valores sem abrir o editor.
2. Como usuário, quero que o item só apareça quando o fluxo tem variável, condição ou laço editável, para não abrir um popup vazio.
3. Como usuário, quero ver no topo do popup uma trilha de pílulas com o nome de cada editável, como a trilha das partições, para saltar até ele.
4. Como usuário, quero que a pílula do editável que está à vista fique marcada enquanto rolo o popup.
5. Como usuário, quero que a trilha que não cabe tenha fade nas pontas e setas com o contador, como a das partições.
6. Como usuário, quero, abaixo da trilha, uma seção por editável com o nome dele como cabeçalho e um resumo do tipo.
7. Como usuário, quero as seções na ordem: variáveis, depois condições, depois laços, cada grupo na ordem do fluxo.
8. Como usuário, quero, numa variável editável, os campos da regra dela (valor; ou inicial, passo e limite; ou mínimo e máximo; ou os itens da lista), já com o valor de agora.
9. Como usuário, quero, num laço editável, o número de vezes ou do limite (voltas ou segundos), já com o valor de agora, sem trocar o tipo do limite.
10. Como usuário, quero, numa condição editável, ver a imagem de referência e a área de agora, e um botão para marcar outra área na tela e tirar o print dela.
11. Como usuário, quero que marcar na tela pelo popup esconda a janela principal e a traga de volta ao fim, como o editor faz.
12. Como usuário, quero que a área seja marcada na resolução do fluxo, como no editor.
13. Como usuário, quero salvar todas as mudanças de uma vez, e cancelar sem mudar nada.
14. Como usuário, quero que um valor inválido seja recusado com o motivo acima dos botões, com o balanço do modal, sem fechar o popup.
15. Como usuário, quero que o ajuste não abra para um fluxo aberto no editor, com o motivo, para não haver duas versões do mesmo fluxo.
16. Como usuário, quero que marcar na tela pelo popup seja recusado com o editor aberto, com o motivo.
17. Como usuário, quero que os fluxos que usam este como bloco acompanhem a mudança, como quando salvo pelo editor.
18. Como usuário, quero que a imagem de referência antiga, que nada mais usa, seja apagada ao salvar.
19. Como usuário, quero que Esc, ×, clique fora e Cancelar fechem o popup, com animação de entrada e saída.

## Decisões de implementação

- O App ganha a leitura do ajuste (as variáveis, condições e laços editáveis do fluxo, com a forma que o painel do bloco do fluxo de dentro já usa) e `salvar_ajuste(nome, valores, imagens, lacos)`. Este aplica os valores com as mesmas funções dos valores próprios (variáveis, laços e condições, mas sem trocar o caminho da imagem) sobre o próprio fluxo e salva pelo `_salvar_fluxo` com o nome original, o ícone e a resolução de agora. Recusa o fluxo em edição.
- Os valores passam pelas mesmas validações dos valores próprios (`motivo_dos_valores`, `motivo_dos_lacos`, `motivo_das_condicoes`) antes de salvar.
- Marcar na tela ganha a janela principal: o App recebe um gerente da janela principal (como recebe o do editor) e o usa para esconder e mostrar quando a marcação vem do popup. Só com o editor fechado. A imagem nova vai para o rascunho do editor e o salvar a move para a pasta do fluxo.
- O popup é um `dialog` da página principal, no padrão dos modais (DESIGN.md §2.10), com a trilha das partições reaproveitada (a função que monta a trilha recebe os rótulos das setas).

## Testes

- Testam o comportamento pelo App (`tests/test_ajuste_rapido.py`) e pela página (`tests/test_tela_ajuste_rapido.py`), como os testes dos valores próprios (`test_lacos_editaveis.py`, `test_condicoes_editaveis.py`) e da tela (`test_tela_fluxos.py`).
- Capturas do popup no escuro e no claro; teste real `testes_reais/v44.py`.

## Fora do escopo

- Valores só para a próxima execução.
- Mostrar o que não é editável.
- Estender o autocompletar de `{` a outros campos.
