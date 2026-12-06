# Versão 4.0: editor de fluxos

Status: ready-for-agent

## Problema

Hoje um fluxo é só uma fila de gravações, montada num popup. O usuário não consegue fazer o fluxo reagir à tela ("se o botão ficou azul, clique aqui; senão, espere"), repetir uma parte até algo aparecer, digitar valores que mudam a cada volta (um contador, a data de hoje, o próximo item de uma lista), nem dar um clique ou um atalho de teclado sem gravar uma gravação inteira para isso. Prints importantes se perdem junto com as fotos do histórico.

## Solução

O fluxo vira um fluxograma de blocos, montado numa janela própria, o editor de fluxos, que substitui o popup. A área de montagem é infinita como um quadro do Figma, mas os blocos ficam encaixados (ADR 0004): uma fila em que a decisão abre os ramos ENTÃO e SENÃO e o laço envolve os blocos que repete. Os blocos são gravações, ações (clique, combinação de teclas, digitar texto, esperar, rolar, print guardado), decisões, laços e "próximo valor" de variáveis. As condições olham a cor de um ponto, se um app está aberto, se um texto aparece na tela (OCR do Windows, ADR 0005), se uma área está igual a uma imagem de referência, ou o valor de uma variável. Os fluxos antigos viram uma fila de blocos de gravação sem o usuário fazer nada.

## Histórias de usuário

### O fluxo antigo
1. Como usuário, quero que meus fluxos atuais continuem funcionando na v4.0, abertos no editor novo como uma fila de gravações, sem converter nada à mão.
2. Como usuário, quero que repetição, tempo de execução, ponto de parada, avançar, agendamento, exportação e importação continuem funcionando com os fluxos convertidos.
3. Como usuário, quero que renomear ou excluir uma gravação continue atualizando os fluxos que a usam, inclusive dentro de ramos e laços.

### A janela do editor
4. Como usuário, quero que o "+" da aba Fluxos e o "Editar" da gota do fluxo abram o editor numa janela própria, maximizada, no lugar do popup.
5. Como usuário, quero trocar o ícone e o nome do fluxo no cabeçalho do editor.
6. Como usuário, quero salvar ou descartar as alterações pelo menu de três tracinhos, na ponta direita do cabeçalho.
7. Como usuário, quero que fechar a janela com alterações não salvas pergunte "Salvar / Descartar / Cancelar".
8. Como usuário, quero que o editor siga o tema e a cor de destaque da janela principal, inclusive se eu trocar com ele aberto.
9. Como usuário, quero continuar usando a janela principal com o editor aberto, sem poder executar ou apagar o fluxo que estou editando.
10. Como usuário, quero um editor aberto por vez, para não editar o mesmo fluxo em dois lugares.
11. Como usuário, quero que o salvar recuse um fluxo com bloco incompleto, destacando e centralizando o primeiro problema.
12. Como usuário, quero Ctrl+S para salvar, Delete para apagar o bloco selecionado e Esc para tirar a seleção ou fechar o painel.

### A área de montagem
13. Como usuário, quero rolar a vista com a roda, dar zoom com Ctrl+roda (25% a 200%) e mover a vista arrastando o fundo, como no Figma.
14. Como usuário, quero um botão "centralizar" que enquadra o fluxo inteiro, e que o editor abra assim.
15. Como usuário, quero ver os blocos como cartões de vidro com o ícone do tipo e um resumo ("Clique esquerdo em 640, 300"), ligados por setas.
16. Como usuário, quero ver a decisão abrir os ramos ENTÃO e SENÃO lado a lado, que se juntam embaixo.
17. Como usuário, quero ver o laço como uma moldura em volta dos blocos que ele repete, com uma seta de volta.
18. Como usuário, quero ver uma área tracejada "solte um bloco aqui" em ramos e laços vazios.
19. Como usuário, quero arrastar um bloco para mudar a ordem, passar de um ramo a outro ou entrar e sair de um laço.
20. Como usuário, quero duplicar ou apagar um bloco pelo "⋯" do cartão, com confirmação ao apagar um bloco que tem outros dentro.

### Adicionar e configurar blocos
21. Como usuário, quero que o "+" abra uma torre com as categorias Decisões, Variáveis, Laços, Ações e Gravações, e que escolher uma mostre os itens dela.
22. Como usuário, quero que o bloco escolhido entre logo abaixo do bloco selecionado (no ramo selecionado), ou no fim se nada estiver selecionado.
23. Como usuário, quero configurar o bloco num painel lateral que abre ao clicar nele, vendo a mudança no fluxograma na hora.
24. Como usuário, quero ajustar velocidade e ciclos (ou "até avançar") de cada bloco de gravação, como no popup antigo.

### Ações
25. Como usuário, quero uma ação de clique (esquerdo, direito ou do meio; simples ou duplo) num ponto marcado na tela.
26. Como usuário, quero uma ação de combinação de teclas, escolhida apertando as teclas, como na escolha de atalho.
27. Como usuário, quero uma ação que digita um texto com qualquer caractere, inclusive acentos, sem depender do layout do teclado.
28. Como usuário, quero uma ação de esperar N segundos, que o atalho de avançar pode encerrar antes.
29. Como usuário, quero uma ação de rolar a roda do mouse.
30. Como usuário, quero uma ação de print guardado, salvo numa pasta de Documentos que o app nunca limpa.

### Marcar na tela
31. Como usuário, quero marcar um ponto ou uma área sobre um print congelado em tela cheia, para meu clique não cair no app de baixo.
32. Como usuário, quero uma lupa perto do cursor para acertar o pixel, e Esc para cancelar.
33. Como usuário, quero que o fluxo guarde a resolução em que os pontos foram marcados e que o app troque a resolução ao executar e ao marcar, como faz com as gravações.

### Decisões e condições
34. Como usuário, quero uma decisão que segue pelo ENTÃO quando as condições dão verdadeiro e pelo SENÃO quando dão falso.
35. Como usuário, quero juntar várias condições, todas com "e" ou todas com "ou", e negar qualquer uma.
36. Como usuário, quero a condição "app aberto / não aberto", escolhendo o app numa lista dos abertos agora.
37. Como usuário, quero a condição de cor: a cor de um ponto marcado (ou de onde o cursor estiver) comparada com um hexadecimal, com tolerância.
38. Como usuário, quero que marcar o ponto da condição de cor preencha o hexadecimal com a cor daquele pixel.
39. Como usuário, quero a condição de texto: se um texto aparece na tela inteira ou numa área marcada, sem diferenciar maiúsculas.
40. Como usuário, quero a condição de imagem: se uma área marcada está igual a um print de referência tirado no editor, com uma porcentagem mínima de semelhança.
41. Como usuário, quero comparar uma variável com um valor fixo ou com outra variável.
42. Como usuário, quero um botão "Testar agora" em cada condição, que mostra verdadeiro ou falso olhando a tela de agora.
43. Como usuário, quero ver no histórico, para cada decisão e laço, o resultado e o caminho seguido, e o motivo quando uma condição falha.
44. Como usuário, quero que a execução pare com um motivo claro quando o OCR do Windows não tem o idioma instalado.

### Laços
45. Como usuário, quero um laço "Repetir N vezes".
46. Como usuário, quero um laço "Repetir até" as condições darem verdadeiro, testadas antes de cada volta.
47. Como usuário, quero um limite opcional de voltas ou de tempo no "Repetir até", que para a execução com erro quando é atingido.
48. Como usuário, quero que um "Repetir até" vazio, usado para esperar algo aparecer, olhe a tela no máximo duas vezes por segundo.
49. Como usuário, quero que o atalho de avançar encerre o "Repetir até" em andamento, e o de parar funcione dentro de qualquer laço.
50. Como usuário, quero que um agendamento recuse um fluxo com "Repetir até" sem limite, porque ninguém estará lá para parar.

### Variáveis
51. Como usuário, quero criar variáveis no painel de variáveis do fluxo, com nome, tipo e regra.
52. Como usuário, quero os tipos int, double, String, Date (dd/mm/aa), Time (hh:mm:ss) e array de qualquer um deles.
53. Como usuário, quero uma variável fixa, com um valor definido no editor.
54. Como usuário, quero uma variável progressiva ou regressiva, com valor inicial, passo e limite opcional, que volta ao inicial ao passar do limite.
55. Como usuário, quero uma variável aleatória entre um mínimo e um máximo.
56. Como usuário, quero uma variável que percorre um array, em ordem, de trás para frente ou ao acaso, voltando ao começo no fim.
57. Como usuário, quero formar um array juntando dois ou mais arrays do mesmo tipo.
58. Como usuário, quero que Date e Time possam começar em "hoje" e "agora".
59. Como usuário, quero um bloco "Próximo valor de X" para avançar a variável onde eu quiser no fluxo.
60. Como usuário, quero usar a variável como `{nome}` no texto digitado e no nome do print guardado.
61. Como usuário, quero que as variáveis recomecem a cada execução e continuem entre as repetições do fluxo.
62. Como usuário, quero que apagar uma variável em uso seja recusado, dizendo onde ela está, e que renomeá-la troque o nome em todo lugar.

## Decisões de implementação

### Formato e conversão (ADR 0004)
- O arquivo do fluxo ganha um número de versão e guarda uma árvore de blocos: uma fila, em que a decisão tem as filas ENTÃO e SENÃO e o laço tem a fila de dentro. Guarda também as variáveis, a resolução dos pontos marcados (quando houver) e, como hoje, repetição e tempo.
- Um arquivo sem versão é o formato antigo e é lido como uma fila de blocos de gravação, com a mesma velocidade e os mesmos ciclos. Ele só é reescrito no formato novo quando o usuário salva no editor. A v3.1 não lê o formato novo.
- A exportação leva o formato novo e as imagens de referência; a importação aceita o antigo e o novo.
- Imagens de referência ficam numa pasta com o nome do fluxo, ao lado do arquivo dele, e são renomeadas, apagadas e exportadas com ele.
- Trocar o nome de uma gravação ou excluí-la percorre a árvore inteira. Um ramo ou laço que fica vazio depois de excluir a gravação continua válido no arquivo, mas o editor não deixa salvar assim (o usuário é avisado como hoje).

### Execução
- A execução percorre a árvore e pede tudo ao dispositivo: enviar etapas, clicar, apertar teclas, digitar texto (Unicode, independente do layout), rolar, ler a cor de um ponto, recortar uma área da tela, ler texto de uma área (OCR do Windows) e listar os executáveis abertos. O dispositivo falso dos testes simula cada um.
- Ações rodam uma após a outra sem pausa automática. O "Repetir até" olha a tela no máximo duas vezes por segundo.
- Avançar encerra a gravação, o esperar ou o "Repetir até" em andamento; nos outros blocos, não faz nada.
- Ponto de parada só em fluxos sem decisão, laço nem variável. Ele guarda o bloco da fila e a repetição; o popup diz "Continuar do bloco N de M" (ou "da gravação N de M" quando todos os blocos são gravações, como hoje).
- Variáveis começam no valor inicial a cada execução, continuam entre as repetições do fluxo, e só mudam no bloco "Próximo valor". "Hoje" e "agora" são lidos no início da execução pelo relógio do dispositivo.
- O histórico ganha uma linha por decisão e por volta de "Repetir até" que falha ou passa, e o motivo de uma condição que não pôde ser avaliada.
- Prints guardados vão para `Documentos\Clicker-Bot\Prints\<fluxo>\`, com o nome `AAAA-MM-DD HH-MM-SS.png` ou o nome dado pelo usuário com variáveis. O app nunca apaga essa pasta.
- Resolução: o primeiro ponto marcado define a resolução do fluxo pela escolha "Gravar em"; ao marcar de novo e ao executar, o app troca para ela, com as mesmas regras do ADR 0003. As gravações do fluxo continuam trocando para a resolução delas.
- O agendamento recusa um fluxo com gravação "até avançar" (como hoje) ou com "Repetir até" sem limite.

### Condições
- Uma decisão ou um "Repetir até" tem uma lista de condições ligadas todas por "e" ou todas por "ou"; cada condição pode ser negada.
- Cor: ponto marcado ou "onde o cursor estiver"; hexadecimal; tolerância por canal de 0 a 50, padrão 10.
- App aberto: nome do executável, escolhido de uma lista dos abertos no momento; vale minimizado.
- Texto: OCR do Windows (ADR 0005), na tela inteira ou numa área; "contém", sem diferenciar maiúsculas. Sem idioma do OCR instalado, a condição falha com motivo e a execução para.
- Imagem: área marcada e print de referência dessa área tirado no editor; verdadeira se pelo menos X% dos pixels (padrão 95%) estiverem dentro de uma pequena tolerância.
- Variável: com um valor fixo ou outra variável do mesmo tipo. Números, Date e Time: `= ≠ < > ≤ ≥`. String: igual, diferente, contém.
- "Testar agora" esconde o editor, avalia a condição na tela atual e mostra verdadeiro ou falso.

### Variáveis
- Nome: começa com letra, só letras, números e `_`, sem diferenciar maiúsculas, único no fluxo.
- int e double: fixo; progressivo e regressivo (inicial, passo, limite opcional; passou do limite, volta ao inicial); aleatório (mínimo e máximo incluídos; double com 2 casas).
- String: fixo ou percorrer array.
- Date: fixo, "hoje", progressivo e regressivo em dias, aleatório entre duas datas. Time: fixo, "agora", progressivo e regressivo em segundos, minutos ou horas (passa de 23:59:59 para 00:00:00), aleatório entre duas horas.
- Array: lista digitada no editor ou junção, em ordem, de dois ou mais arrays do mesmo tipo, guardada como referência (muda se os originais mudarem). Não muda durante a execução e não tem "Próximo valor".
- Percorrer array: progressivo, regressivo (volta ao fim/começo) ou aleatório (pode repetir).
- Formatos no texto: Date `dd/mm/aa`, Time `hh:mm:ss`, double com vírgula e 2 casas.
- `{nome}` de variável que não existe impede salvar. Apagar variável em uso é recusado, com a lista dos lugares; renomear troca em todos.

### Editor
- Janela própria do pywebview, uma por vez, maximizada, com a mesma ponte para o `App` da janela principal. O popup antigo de fluxo é apagado.
- Cabeçalho: ícone (o seletor de ícones que já existe) e nome; na ponta direita, o ☰ revela Salvar e Descartar. A partição sai do editor: fluxo novo nasce sem partição.
- Blocos encaixados (ADR 0004): o app calcula o desenho; o usuário só escolhe o lugar na fila ou o ramo. Os tipos se distinguem pelo ícone, todos na cor de destaque (DESIGN.md §2.3).
- Painel lateral de vidro à direita para configurar o bloco selecionado e para as variáveis.
- "Marcar na tela": print congelado em tela cheia por cima de tudo, clique para ponto ou arraste para área, lupa perto do cursor, Esc cancela.

## Decisões de teste

- Os pontos de teste são os mesmos da v3.1: o `App` com o dispositivo falso e uma pasta temporária, e a tela com Playwright sobre o mesmo `App`, agora também para a página do editor. Cor de um ponto, recorte da tela, OCR, apps abertos, digitar texto e rolar entram pelo dispositivo falso, como a hora e a resolução.
- Um bom teste verifica o que o usuário observa: o que foi enviado ao dispositivo, o arquivo salvo, o que aparece na tela, a linha no histórico. Nada de olhar a forma interna da árvore além do que o arquivo salvo mostra.
- Exemplos a seguir: `test_executar_fluxo.py`, `test_avancar.py` e `test_ponto_de_parada.py` para a execução; `test_fluxos.py` e `test_tela_fluxos.py` para o editor; `test_tela_arrastar.py` para arrastar.
- A janela do editor e o "Marcar na tela" entram em `tests/capturas.py` (listas `TELAS` e `JANELAS`).
- OCR real, cor real, troca de resolução e o "Marcar na tela" de verdade ficam fora da suíte e terminam com testes reais, avisados antes.

## Fora do escopo

- Setas livres, "ir para" e ramos que se juntam fora de ordem (ADR 0004).
- Procurar uma imagem em qualquer lugar da tela.
- Desfazer e refazer no editor.
- Variáveis que guardam o valor entre execuções, ou compartilhadas entre fluxos.
- Variável em coordenada de clique e nos ciclos de uma gravação.
- Mistura de "e" e "ou" numa mesma decisão, e parênteses.
- Escolher outra pasta para o print guardado.
- Pausa automática entre blocos.
- Partição dentro do editor.
- Ponto de parada em fluxos com decisão, laço ou variável.

## Observações

- Trabalhar na branch `v4.0`, criada da `main`.
- O repositório no GitHub é público; prints guardados e imagens de referência do usuário não vão para o git.
- O `EXEMPLO-JANELA.png` é referência de estrutura (cabeçalho, cartões em fila, ramos lado a lado, "+" no canto); a alma visual é a do `DESIGN.md`.

## Implantação

- A divisão em tickets (01 a 14), a classificação e as dependências foram publicadas a pedido do usuário em 2026-12-06. A implantação só começa quando o usuário der o sinal.
- Só 07, 08 e 09 podem rodar em paralelo (depois de 05 e 06), cada um na própria worktree; o resto em sequência.
- Obrigações do usuário: deixar o PC livre nos testes reais dos tickets 05, 09 e 14 (avisado antes de cada um) e no `v2.py`/`segundo_plano.py` antes de cada merge; olhar as capturas do editor depois do 02 e do 06 (não bloqueia); conferir o OCR e a execução no PC da mãe depois da v4.0 pronta (não bloqueia); mandar fazer merge, push e release.
