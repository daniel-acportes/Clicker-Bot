# Versão 4.3: seleção por caixa, desfazer, condições e laços editáveis

Status: ready-for-agent

## Problema

Para mover ou excluir vários blocos no editor, ou vários itens nas abas de gravações e fluxos, o usuário repete o gesto item por item.

Um engano no editor (um bloco apagado, um arrasto errado, um campo mudado) só se corrige refazendo à mão, ou fechando sem salvar e perdendo tudo.

Um fluxo usado como bloco dentro de outro só deixa ajustar variáveis. Para reaproveitar o mesmo fluxo procurando outra imagem em outra área, ou repetindo por outro tempo ou número de voltas, o usuário precisa duplicar o fluxo inteiro.

## Solução

- **Seleção por caixa**: arrastar com o botão direito desenha uma caixa transparente com contorno tracejado. O que ela toca entra na **Seleção**, que se move ou exclui de uma vez. Vale no editor e nas abas de gravações e fluxos.
- **Desfazer**: Ctrl+Z no editor volta o fluxo aberto à mudança anterior, até 10 vezes.
- **Condição editável** e **Laço editável**: no fluxo de dentro, uma condição de imagem ou um laço pode ser marcado como "Editável por fora", com um nome. No fluxo de fora, o painel do bloco desse fluxo mostra os editáveis, e o usuário dá a cada um um **Valor próprio**: outra área e outra imagem, ou outro número de vezes ou de limite. O fluxo de dentro não muda (ADR 0007 e 0008).

## Histórias de usuário

Seleção por caixa no editor

1. Como usuário, quero arrastar com o botão direito sobre o fundo do editor e ver uma caixa transparente com contorno tracejado, para marcar vários blocos de uma vez.
2. Como usuário, quero que a caixa só apareça depois de mover mais de 10 px, como os outros arrastos do app.
3. Como usuário, quero que entrem na seleção os cartões que a caixa toca, mesmo em parte.
4. Como usuário, quero ver os blocos selecionados destacados enquanto a caixa cresce e depois de soltar.
5. Como usuário, quero, com Ctrl apertado, somar à seleção que já existe em vez de trocá-la.
6. Como usuário, quero que um clique com o botão direito sem arrastar não faça nada nem abra o menu do navegador.
7. Como usuário, quero que Esc durante a caixa cancele sem mudar a seleção.
8. Como usuário, quero que a vista role sozinha quando a caixa chega à borda, como no arrastar de cartões.
9. Como usuário, quero que, com mais de um bloco selecionado, o painel lateral feche.
10. Como usuário, quero que um clique simples num bloco ou no fundo volte à seleção de um bloco só, ou de nenhum, como hoje.
11. Como usuário, quero arrastar um dos selecionados e levar todos juntos para a posição solta, como uma fila contínua, na ordem em que aparecem no fluxo, mesmo que antes estivessem em ramos diferentes.
12. Como usuário, quero que uma decisão ou um laço selecionado leve os blocos de dentro dele.
13. Como usuário, quero que um bloco selecionado dentro de um laço também selecionado vá dentro do laço, sem duplicar.
14. Como usuário, quero que não seja possível soltar a seleção dentro de um bloco que faz parte dela.
15. Como usuário, quero apagar todos os selecionados com a tecla Delete, sem confirmação, porque posso desfazer.
16. Como usuário, quero que o leitor de tela anuncie quantos blocos estão selecionados.

Seleção por caixa nas abas de gravações e fluxos

17. Como usuário, quero arrastar com o botão direito na lista de gravações ou de fluxos e ver a mesma caixa, para selecionar vários itens.
18. Como usuário, quero que um clique com o botão direito num item, sem arrastar, continue abrindo o menu dele.
19. Como usuário, quero que a caixa pegue itens de várias partições ao mesmo tempo.
20. Como usuário, quero, com Ctrl apertado, somar à seleção.
21. Como usuário, quero ver uma barra com quantos itens estão selecionados, um botão "Excluir" e um jeito de limpar a seleção.
22. Como usuário, quero arrastar um dos selecionados e levar todos para a partição e a posição soltas, na ordem atual.
23. Como usuário, quero excluir os selecionados com o botão ou com Delete, com uma única confirmação que diga quantos são.
24. Como usuário, quero que a exclusão em lote siga as mesmas regras e avisos da exclusão de um item, como o aviso de gravação usada em fluxos.
25. Como usuário, quero que Esc ou um clique fora limpe a seleção.
26. Como usuário, quero que trocar de aba limpe a seleção.

Desfazer

27. Como usuário, quero desfazer com Ctrl+Z a última mudança no fluxo aberto: adicionar, mover, apagar, mudar um campo, variáveis, editáveis e valores próprios.
28. Como usuário, quero desfazer até 10 mudanças seguidas.
29. Como usuário, quero que uma digitação seguida num mesmo campo conte como uma mudança só.
30. Como usuário, quero que mover a seleção inteira ou apagá-la conte como uma mudança só.
31. Como usuário, quero que selecionar, mover a vista e dar zoom não contem como mudança.
32. Como usuário, quero que Ctrl+Z com o cursor num campo do painel também desfaça a mudança do fluxo, sem dois desfazeres brigando.
33. Como usuário, quero que o histórico continue depois de salvar e se apague ao fechar o editor.
34. Como usuário, quero que desfazer só mude o fluxo na tela, e que eu ainda precise salvar para gravar.
35. Como usuário, quero que o painel aberto mostre os valores desfeitos, ou feche se o bloco dele sumiu.
36. Como usuário, quero que Ctrl+Z sem nada para desfazer não faça nada.

Laço editável

37. Como usuário, quero marcar, no painel de um laço ("Repetir N vezes" ou "Repetir até"), "Editável por fora", desligado por padrão.
38. Como usuário, quero dar um nome ao laço editável, obrigatório e único entre os editáveis do fluxo, para reconhecê-lo no fluxo de fora.
39. Como usuário, quero que o "Repetir até" sem limite (para sempre) não ofereça a opção, porque não há número para mudar.
40. Como usuário, quero que o cartão do laço mostre que ele é editável e o nome.
41. Como usuário, quero ver, no painel do bloco do fluxo de dentro, os laços editáveis pelo nome, com o número do fluxo de dentro à vista.
42. Como usuário, quero escolher, para cada laço, "Usar o do fluxo" ou "Valor próprio", e no valor próprio mudar só o número: as vezes do "Repetir N vezes", ou as voltas ou os segundos do limite do "Repetir até", nunca o tipo do limite.
43. Como usuário, quero que o valor próprio tenha os mesmos limites do painel do laço (1 a 999 vezes, 1 a 99999 voltas, 1 a 86400 segundos).

Condição editável

44. Como usuário, quero marcar, numa condição de imagem com imagem de referência ("igual" ou "contém"), "Editável por fora", com um nome obrigatório e único entre os editáveis do fluxo.
45. Como usuário, quero que a condição com print temporário não ofereça a opção.
46. Como usuário, quero marcar condições editáveis em decisões e em "Repetir até".
47. Como usuário, quero que o cartão mostre que a condição é editável.
48. Como usuário, quero ver, no painel do bloco do fluxo de dentro, as condições editáveis pelo nome, com a miniatura da imagem do fluxo de dentro.
49. Como usuário, quero, no valor próprio de uma condição, marcar outra área e tirar outra imagem de referência com os mesmos controles e as mesmas regras do painel da condição.
50. Como usuário, quero "Voltar ao do fluxo", que apaga o valor próprio.

Valores próprios dos editáveis

51. Como usuário, quero que, ao executar, o fluxo de dentro rode com os valores próprios desse bloco e, nos demais blocos, com os dele.
52. Como usuário, quero que dois blocos do mesmo fluxo de dentro tenham valores próprios independentes.
53. Como usuário, quero que o fluxo de dentro, aberto ou executado sozinho, continue com os valores dele.
54. Como usuário, quero que quem usa "Usar o do fluxo" acompanhe quando o fluxo de dentro muda.
55. Como usuário, quero que o cartão do bloco do fluxo de dentro indique quando ele tem valores próprios, como já faz com as variáveis.
56. Como usuário, quero que só o fluxo logo de fora ajuste: A, que contém B, que contém C, ajusta só os editáveis de B.
57. Como usuário, quero que salvar recuse um valor próprio inválido, dizendo o bloco e o editável.
58. Como usuário, quero que o painel diga "Esse fluxo não tem nada editável." quando não houver variável, condição nem laço editável.

Quando o fluxo de dentro muda

59. Como usuário, quero que renomear um editável leve o valor próprio junto nos fluxos que o usam.
60. Como usuário, quero que o valor próprio seja descartado, com aviso, quando o editável é apagado ou deixa de ser editável, quando a condição troca entre "igual" e "contém", e quando o limite do "Repetir até" troca entre voltas, segundos e para sempre.
61. Como usuário, quero que, se o fluxo de dentro foi mudado fora do app e um valor próprio ficou inválido, a execução pare com o motivo, dizendo o fluxo.

Arquivos e outros PCs

62. Como usuário, quero que fluxos com editáveis e valores próprios, inclusive as imagens dos valores próprios, sejam exportados e importados como os outros.
63. Como usuário, quero que a imagem de um valor próprio nunca seja apagada como sobra enquanto algum fluxo a usar.
64. Como usuário, quero que fluxos antigos abram e rodem igual.

## Decisões de implementação

- **Arquivo do fluxo** (campos opcionais, para os antigos continuarem válidos):
  - Laço ou condição de imagem editável: `"editavel": "<nome>"`, só quando marcado. O nome segue a regra de nome das variáveis e é único entre os laços e condições editáveis do fluxo (ADR 0008).
  - Bloco de fluxo: os valores próprios dos editáveis entram junto dos das variáveis, separados por espécie, guardados pelo nome do editável. Laço: o número (`vezes`, ou `voltas`/`segundos` do limite). Condição: os campos da área e a `referencia`. Só os campos alterados, e só quando há algum.
- **Validação** (App): um valor próprio é conferido juntando-o ao editável do fluxo de dentro e passando o resultado pela mesma validação do laço ou da condição. Campos permitidos: só os de número (laço) e os de área e referência (condição).
- **Execução**: o fluxo de dentro é montado a partir do dele com os valores próprios do bloco por cima, como já acontece com as variáveis. O resto do processo não muda. A área de um valor próprio respeita a resolução do mesmo jeito que a da condição no fluxo de dentro.
- **Imagens**: as referências usadas por valores próprios contam como em uso na limpeza de imagens e entram na exportação.
- **Quando o fluxo de dentro é salvo**: o mecanismo da v4.2 que atualiza os valores próprios das variáveis passa a cobrir os editáveis, conforme as histórias 59 e 60, e entra na mesma lista de avisos.
- **Editor**:
  - A seleção vira um conjunto de ids de blocos. Com um só, o comportamento de hoje continua.
  - Mover a seleção tira os blocos (os de cima, sem os que estão dentro de outro selecionado), na ordem do fluxo, e os põe juntos no alvo, reaproveitando o alvo e o contorno do arrastar de hoje.
  - O desfazer guarda uma cópia do fluxo antes de cada mudança, até 10 cópias. Toda mudança passa por um ponto só, de modo que os editáveis e os valores próprios entram sem código à parte. Uma digitação seguida no mesmo campo só guarda a cópia do começo.
- **Listas**: a seleção por caixa e a barra da seleção ficam num componente comum às abas de gravações e fluxos. Mover em lote reaproveita o mover item. Excluir em lote reaproveita a exclusão de item, com uma única confirmação.
- A caixa, o destaque da seleção e a barra seguem o DESIGN.md, com os tokens que já existem.
- Nenhuma dependência nova.

## Decisões de teste

- Um bom teste olha só o comportamento visível: o que o App aceita ou recusa ao salvar, o que a execução faz no dispositivo falso, o que a página mostra e grava. Não olha detalhes internos.
- Pontos de teste, os mesmos de sempre:
  - a API do App com o dispositivo falso (exemplos: os testes de valores próprios e de atualizar valores próprios da v4.2, e os de laços e de condição de imagem);
  - as páginas no Edge sem janela (exemplos: os testes do editor, do arrastar e das listas). Os gestos de botão direito, Ctrl e Delete são simulados com eventos de ponteiro e teclado.
- O arrastar real com o botão direito, o Ctrl+Z real e a execução com valores próprios de condição só são conferidos num teste real novo em `testes_reais/`.
- As capturas ganham as telas novas: a caixa de seleção no editor e na lista, a barra da seleção nas listas, o painel do laço e da condição com "Editável por fora", e o painel do bloco de fluxo com laço e condição editáveis.

## Fora do escopo

- Refazer (Ctrl+Y).
- Desfazer nas listas, nos ajustes e nos agendamentos.
- Copiar, colar e duplicar a seleção.
- Selecionar com Shift+clique ou Ctrl+clique.
- Editar por fora a condição com print temporário, outras condições (cor, texto, app aberto, variável) e outros campos (semelhança, "não", modo).
- Mudar por fora o tipo do limite do "Repetir até".
- Passar uma variável do fluxo de fora como valor próprio (ADR 0007).
- Um fluxo de fora ajustar editáveis de um fluxo dois níveis abaixo.

## Observações

- Termos novos no glossário: Condição editável, Laço editável, Seleção, Desfazer. Valor próprio agora vale para os três editáveis.
- ADR 0008: condições e laços editáveis são achados pelo nome.
