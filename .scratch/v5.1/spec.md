# Versão 5.1: bloco AI

Status: ready-for-agent

Depende da v5.0 inteira.

## Problema

O app lê um texto, mas não o entende. Para responder uma pergunta de múltipla escolha, transformar um enunciado em conta ou tirar dados de um texto, o usuário ainda precisa fazer a parte de interpretar.

## Solução

O bloco **AI** recebe um texto, segue um **contexto** e preenche as variáveis da **resposta**, com um modelo que roda no PC. Segue por RESPONDEU ou EM DÚVIDA. O usuário parte de um modo pronto, de um modo que salvou ou do Livre e ajusta com o botão Testar.

## Histórias de usuário

Modelos

1. Como usuário, quero escolher e baixar, na tela Inteligência artificial, o Qwen3.5 9B, o Qwen3.5 4B ou o gpt-oss-20b, vendo o tamanho de cada um.
2. Como usuário, quero ter mais de um baixado, escolher qual está em uso e apagar os outros.
3. Como usuário, quero um aviso quando o modelo for grande demais para a memória do meu PC, sem ser impedido de baixar.
4. Como usuário, quero escolher o raciocínio só entre as opções do modelo em uso: Desligado ou Ligado nos Qwen3.5; Baixo, Médio ou Alto no gpt-oss-20b.
5. Como usuário, quero que trocar de modelo não quebre meus fluxos.
6. Como usuário, quero, ao adicionar o bloco AI sem nenhum modelo baixado, um aviso pedindo para escolher e baixar um, que leve à tela.
7. Como usuário, quero que executar sem o modelo seja recusado com o motivo antes do primeiro clique, também em fluxos de dentro.
8. Como usuário, quero que a AI funcione sem internet, sem conta e sem limite de uso.

Bloco

9. Como usuário, quero adicionar um bloco chamado AI, com os ramos RESPONDEU e EM DÚVIDA, em que encaixo outros blocos.
10. Como usuário, quero escolher a variável de texto que a AI lê.
11. Como usuário, quero escrever o contexto com as minhas palavras.
12. Como usuário, quero escolher as variáveis que a AI preenche e descrever o que entra em cada uma.
13. Como usuário, quero que a resposta sempre caiba no tipo da variável: número, texto, data ou hora.
14. Como usuário, quero que o cartão mostre o que o bloco lê e o que preenche.
15. Como usuário, quero escolher o prazo, de 5 a 30 minutos, e que o bloco seguinte comece assim que a resposta chega.
16. Como usuário, quero que parar interrompa a AI na hora.
17. Como usuário, quero escrever o contexto em português e ler textos em português ou inglês.

Modos

18. Como usuário, quero começar por Múltipla escolha, Texto em cálculo, Que tela é esta? ou Livre, e editar tudo depois.
19. Como usuário, quero, na Múltipla escolha, receber a posição da opção certa (1 para a primeira), sem saber antes se a questão usa letras ou números.
20. Como usuário, quero poder receber, no lugar da posição, o número ou a letra que aparece na questão.
21. Como usuário, quero dizer quantas opções há ou deixar "Não sei".
22. Como usuário, quero, no Texto em cálculo, que a AI escreva a conta e o app a calcule.
23. Como usuário, quero que o Calcular aceite "Usar a conta da AI", escolhendo a variável em que ela está.
24. Como usuário, quero que um enunciado com incógnita siga por EM DÚVIDA.
25. Como usuário, quero, no Livre, tirar vários dados de um texto de uma vez: de um recibo, a loja, o valor e a data.
26. Como usuário, quero ver no Livre um exemplo preenchido, que some quando começo a escrever.
27. Como usuário, quero descrever no Livre só o objetivo e ganhar do app um contexto e uma resposta sugeridos, que confiro antes de aceitar.

Abreviações

28. Como usuário, quero que o app explique à AI quanto vale `1.33M`, com a opção ligada no Texto em cálculo e desligada nos outros.
29. Como usuário, quero que `5M` seja cinco milhões e `5m` fique como está.

Dúvida e teste

30. Como usuário, quero que a AI responda três vezes e só siga por RESPONDEU se as três forem iguais.
31. Como usuário, quero desligar essa conferência num bloco, para ganhar tempo.
32. Como usuário, quero que, em EM DÚVIDA, as variáveis fiquem como estavam.
33. Como usuário, quero testar o bloco no editor com um texto colado ou uma área da tela, sem clicar em nada, vendo as respostas, os motivos e o ramo.
34. Como usuário, quero ver no histórico a resposta, o motivo e o ramo de cada bloco AI.
35. Como usuário, quero que a tela diga que RESPONDEU não garante acerto.
36. Como usuário, quero escolher no bloco, para quando houver dúvida, entre seguir por EM DÚVIDA (o padrão) e usar a resposta mais votada, para o fluxo sempre responder.

Telas que mudam

37. Como usuário, quero limitar uma variável da resposta a uma lista de valores (`questão`, `pede valor`, `terminou`, `outra`), para testá-la numa decisão sem surpresas.
38. Como usuário, quero um modo "Que tela é esta?", com essa lista já preenchida e editável.
39. Como usuário, quero receber na Múltipla escolha também o texto da opção escolhida.
40. Como usuário, quero que o "Clicar em" um texto aceite `{variável}`, para clicar na opção que a AI escolheu, onde ela estiver.
41. Como usuário, quero dizer em cada bloco se ele usa raciocínio, começando ligado no Texto em cálculo e desligado nos outros.

Torre de blocos

42. Como usuário, quero que Ações, Laços e Fluxos tenham na torre o mesmo estilo de Gravações: busca no topo, até 6 opções visíveis e rolagem a partir daí.
43. Como usuário, quero que Decisão seja um item direto da torre, sem a aba Decisões.
44. Como usuário, quero achar o bloco AI na torre logo abaixo de Gravações, também como item direto.

Modos salvos

45. Como usuário, quero salvar com um nome a configuração de um bloco AI como modo, partindo de qualquer modo, para usá-la em outros blocos e fluxos.
46. Como usuário, quero que mudar um modo salvo não altere os blocos que já o usam.
47. Como usuário, quero, ao usar um modo num fluxo sem as variáveis da resposta dele, ver quais faltam e criá-las ao confirmar; as de mesmo nome e tipo são aproveitadas.
48. Como usuário, quero ver os modos salvos na mesma lista dos modos do app, no painel do bloco, com um menu ⋯ para renomear e apagar, e confirmar antes de apagar.
49. Como usuário, quero que salvar com o nome de um modo salvo pergunte se é para substituí-lo, e que os nomes dos modos do app sejam recusados.
50. Como usuário, quero que a tela de download indique o Qwen3.5 9B como recomendado e diga que o 4B é mais leve, mas acerta menos.

## Decisões de implementação

- **Modo salvo**: guarda contexto, variáveis da resposta (nome, tipo, descrição e lista de valores), raciocínio, conferência, o que fazer na dúvida, abreviações, prazo e o modo do app de que partiu, porque a Múltipla escolha e o Texto em cálculo têm regras próprias. Não guarda a variável que a AI lê. O bloco copia tudo isso, então exportar um fluxo não depende dos modos salvos.
- **Catálogo**: Qwen3.5 9B (Q4_K_M, 6,2 GB), Qwen3.5 4B (Q4_K_M) e gpt-oss-20b (MXFP4, 12,1 GB), no mesmo catálogo da v5.0, cada um com a sua lista de raciocínio e como pedi-la ao motor. A lista é fixa porque os modelos também são. O modelo em uso é um ajuste do app, não do fluxo, e o nível do raciocínio também. O bloco só guarda se usa raciocínio, para o fluxo valer com qualquer modelo.
- **Raciocínio** começa ligado no Texto em cálculo e desligado nos outros modos. Sem raciocínio, o gpt-oss-20b usa o Baixo, porque não tem Desligado. Todo raciocínio tem um teto de tokens, para caber no prazo: sem teto, o protótipo passou de 40 s sem responder. Antes de fixar o ligado do Texto em cálculo, medir se ele melhora a conta escrita: até agora só se mediu que melhora o valor dito no motivo.
- **Mais votada**: vale a resposta dada por pelo menos duas das três, mesmo marcada com dados faltando. Três respostas diferentes, prazo esgotado ou conta inválida continuam em EM DÚVIDA.
- **Lista de valores**: entra no esquema como as únicas respostas possíveis. Só para variáveis de texto, de 2 a 10 valores.
- **"Clicar em" com variável**: usa a lista do `{` que já existe. O texto montado vazio ou com mais de 200 caracteres para a execução com o motivo. A procura continua com o OCR do Windows e o prazo de hoje.
- **Um modelo na memória por vez**: o 9B e o transcritor não cabem juntos em 8 GB. Num laço com Transcrever e AI, há duas trocas por volta.
- **Forma da resposta**: o app monta um esquema JSON a partir das variáveis e o motor obriga o modelo a segui-lo. A ordem importa e veio do protótipo: `motivo` primeiro, depois as respostas, e `faltam_dados` no fim. Com a resposta antes do motivo, só 1 de 5 prints foi respondido.
- **Conta da AI**: o esquema só aceita algarismos, ponto, `+ - * / ( )` e espaço; depois passa pelo leitor de contas da v5.0. Sem essa trava, o protótipo recebeu textos como `faltam_dados = True`.
- **Conferência**: ADR 0013. As três perguntas vão juntas ao motor. Números são comparados pelo valor, contas pelo resultado, textos sem diferenciar maiúsculas nem espaços extras. Várias variáveis: todas precisam bater.
- **EM DÚVIDA** também recebe prazo esgotado, resposta fora do esquema e conta inválida. Falha do motor (não abre, fecha no meio) é erro e para a execução.
- **Abreviações**: o app troca `1.33M` por `1.33M (= 1330000)` no texto lido, com a leitura de sufixos da v5.0. Letras só valem coladas ao número e com a maiúscula certa; `mil`, `mi`, `bi` e `tri` valem com espaço. O separador é decidido pelo número: `1.152,00` é mil cento e cinquenta e dois.
- **Múltipla escolha**: o modelo nunca conta posições. Ele copia as opções e o texto da escolhida; o app acha cada opção no texto lido, ordena por onde aparecem e calcula a posição. Só vale como opção o que aparece em pelo menos duas das três listas: juntando as três, uma frase da carta ou um nome incompleto entrava como opção e mudava a posição (nos dois modelos). A conferência compara a opção escolhida, não a lista. Uma opção que não está no texto lido, ou que aparece em mais de um lugar como opção, segue por EM DÚVIDA. Motivo: pedindo o número, o protótipo com raciocínio respondeu "2" três vezes num print em que escolhia a opção 1; pedindo a lista na ordem, ela veio trocada em parte das vezes. Com número ou letra "que aparece", um rótulo que não está no texto lido segue por EM DÚVIDA.
- **Contexto da Múltipla escolha**, a partir do que funcionou no protótipo: escolher o que atende ao que é pedido, e não o que só repete as palavras do enunciado; marcar que faltam dados se o texto não disser o que é pedido ou se duas opções servirem igualmente.
- **Texto lido não é ordem**: o contexto vai como instrução e a transcrição como dado, separados. A resposta só preenche variáveis; a AI nunca escolhe blocos.
- **Bloco com ramos**: guarda dois ramos, como a decisão, e entra em tudo que percorre a fila (mover, desfazer, seleção, exportar, renomear).
- **Datas e horas**: o modelo copia a data ou a hora como aparece no texto, e o app a converte; a que não está no texto ou não dá para converter segue por EM DÚVIDA. Obrigado a escrever dd/mm/aa, o protótipo leu 12/11/2026 e respondeu 20/11/20, sem avisar dúvida.
- **Sugestão do Livre**: o próprio modelo em uso propõe contexto e variáveis a partir do objetivo; nada é criado sem o usuário aceitar. Ele também pode devolver uma pergunta, que é só uma dica: no protótipo, perguntou até quando o objetivo já bastava, então ela nunca impede de aceitar. O contexto sugerido não fala de tipos nem de `null`: a forma da resposta é do app.

## Decisões de teste

- Os mesmos pontos da v5.0, com o motor falso devolvendo respostas iguais, divergentes, fora do esquema e atrasadas.
- Um teste real novo roda os modos com o motor de verdade e mostra o acerto; não reprova por uma resposta errada, só por falha.
- Antes de publicar: medir com prints que não foram usados para ajustar o contexto, e rodar o Qwen3.5 4B e o gpt-oss-20b ao menos uma vez.
- Capturas: a tela com os modelos, o painel do bloco em cada modo, o teste com os dois resultados e o aviso sem modelo.

## Fora do escopo

- Equações e incógnitas, e usar `{variáveis}` no contexto para dar valor a elas.
- A AI ler a imagem direto, sem transcrever: fica para a v5.2, decidido em 2026-12-26 (ver "Para a v5.2" nas observações).
- Outros modelos, modelos do usuário e serviços pela internet. Usar uma chave de API no lugar da IA local fica para uma versão bem posterior.
- A AI clicar, digitar ou montar fluxos.
- Exportar a lista de modos salvos: o bloco exportado já leva a cópia.
- Testes em NVIDIA e Intel.

## Observações

Protótipo de 2026-12-25 na RX 6600, com 5 prints reais de um jogo em inglês:

- Qwen3.5 9B sem raciocínio: 3 a 5 s pelas três respostas; carregar levou 7 a 12 s.
- O mesmo contexto em português e em inglês respondeu 4 de 5. O quinto deu 2 a 1 e foi para EM DÚVIDA.
- `1.33M` numa conta falhou em todas as tentativas, por isso as abreviações são do app.
- O contexto foi ajustado olhando estes mesmos prints: o acerto com outros pode ser menor.
- Com raciocínio (teto de 1.500 palavras do modelo): 57 a 62 s pelas três respostas. No print que ficava 2 a 1, copiando o texto, as três acertaram. Testado em 2 prints e na carta vaga, então não dá para dizer que acerta mais no geral.
- Copiando o texto da opção, sem raciocínio: 4 de 5 escolhidas igual nas três respostas e certas, 1 em dúvida. A regra das duas listas foi aplicada por um script a essas respostas e deu a posição certa nas 4.

### Qwen3.5 4B nos mesmos testes (2026-12-25)

| Teste, sem raciocínio | 9B | 4B |
|---|---|---|
| Só a resposta | 1 de 5 prints | 1 de 5 |
| Motivo antes | 3 de 5 | 2 de 5 (3 de 5 repetindo com a trava da conta) |
| Motivo e contexto melhor, em português | 4 de 5 | 2 de 5 |
| O mesmo, em inglês | 4 de 5 | 3 de 5 |
| Copiar a opção, posição pelo app | 4 de 5 | 4 de 5 |
| Contas, com motivo | 4 de 6 | 2 de 6 (3 de 6 com a trava) |

- Sem raciocínio, o 4B não deu nenhuma resposta errada como certa: o que ele não acerta vai para EM DÚVIDA.
- Três respostas: 2 a 4 s, fora a primeira. Carregar: 5,4 s. Arquivo: 3,0 GB, que somado ao transcritor (1,8 GB) talvez caiba junto em 8 GB; não foi medido.
- Com raciocínio longo: 38 a 43 s pelas três respostas.

### Problema em aberto: a posição da opção

No print 1, a transcrição traz "1 more waiting at the desk" logo antes das opções. O 4B com raciocínio copiou a opção certa nas três respostas, mas listou essa frase como primeira opção nas três: a posição saiu 2, errada e sem dúvida. A regra das duas listas não pega esse caso.

Decidido em 2026-12-25: a Múltipla escolha também devolve o **texto** da opção, e o "Clicar em" aceita variável (histórias 39 e 40). Assim o fluxo clica na opção sem contar nada. O OCR do Windows, que o "Clicar em" usa, leu certo as três opções nos 6 prints. A posição continua disponível para quem aperta teclas.

### Print "boss": conta e escolha juntas (2026-12-25)

Carta com preço de US$ 10,25 crescendo 0,1% ao dia por 4 meses; opções "A jump rope", "11 Dollars" e "Other Value". Certo: 10,25 × 1,001¹²⁰ = 11,56, "Other Value". O contexto usado explicava quando escolher "outro valor".

| Três respostas | 9B | 4B |
|---|---|---|
| Direto | Other Value 3 de 3, uma com faltam_dados | 11 Dollars 3 de 3 (errado sem dúvida) |
| Com raciocínio (9B 65 s, 4B 44 s) | Other Value 2 de 3 | 11 Dollars 2 de 3 |
| Com o valor 11,56 dado | Other Value 3 de 3, uma com faltam_dados | 11 Dollars 2 de 3 |
| Conta em Python, sem raciocínio | certa em 1 de 3 | 0 de 3 |

- Sem raciocínio, o 9B escolheu certo com cálculo errado num dos motivos (12,40). Com raciocínio, os dois chegaram a cerca de 11,55 nas respostas que citaram o valor.
- "Que tela é esta?" com 7 textos inventados: os dois modelos acertaram 6 com as três iguais e o outro por 2 a 1, em cerca de 2 s cada.

### Uso previsto para telas que mudam

O app sabe que a AI terminou quando a resposta chega. Saber se a tarefa terminou é trabalho do fluxo: um "Repetir até" que transcreve a tela, pergunta que tela é e decide (questão: responder e clicar; pede valor: digitar; outra: tirar print e parar). O valor precisa ser guardado na volta da questão.

Limite conhecido: o transcritor não diz onde as coisas estão, então um campo vazio, sem texto, em lugar e aparência variáveis não é achado. O fluxo pode digitar no campo que já abre com o cursor, clicar num texto próximo e usar Tab, ou procurar a imagem do campo; depois, transcrever de novo e conferir. O laço completo não foi testado.

### Imagens 6 a 16 (2026-12-26)

Onze imagens novas do usuário em `TESTE-PARA-AI-OCR/`, não usadas para ajustar o contexto: transcritas e perguntadas três vezes, com um contexto genérico de múltipla escolha. O gabarito foi lido nas imagens por quem mediu.

| Três respostas iguais, sem raciocínio | 9B | 4B |
|---|---|---|
| Certas, de 10 com resposta no texto | 7 | 1 |
| Em dúvida | 3 (8, 10 e 14) | 9 |
| Erradas dadas como certas | 0 | 0 |
| Imagem 15 (Calvin, opções em desenho) | em dúvida, como devia | em dúvida, como devia |

- O 9B levou de 9 a 14 s pelas três respostas; o 4B, de 4 a 7 s. A transcrição levou de 6 a 20 s por imagem.
- Com raciocínio, o 9B levou cerca de 155 s: resolveu a 14 e manteve a dúvida na 8 e na 10.
- **O transcritor pula opções.** Na 7, de tela inteira, faltou "Brighter shoes", e a posição sairia 1 em vez de 2, sem dúvida. Recortada a área da questão, vieram as três. Na 8, faltou "Ração cara" mesmo recortada. A posição não é confiável; o texto da opção com o "Clicar em" é.
- O modelo copia o rótulo de formas diferentes entre as respostas (`b) 12`, `B Pedro Álvares Cabral`, `d`): por isso o ticket 08 separa o rótulo do texto.

### Para a v5.2: a AI ver a imagem

O Qwen3.5 9B é um modelo de visão; falta só baixar um arquivo complementar de 0,9 GB. Pedido do usuário: questões com desenho no meio de uma sequência (50 questões, por exemplo), sem saber antes quais nem quantas são. Portanto, o fluxo não pode depender de o usuário dizer qual questão tem desenho. Olhar a imagem só em caso de dúvida também não basta: uma opção pulada na leitura não gera dúvida. A ideia a avaliar é o bloco ler a imagem em todas as questões, sozinha ou junto com a transcrição.

Teste de 2026-12-26 na RX 6600, com o complemento de visão (f16, 918 MB, de `bartowski/Qwen_Qwen3.5-9B-GGUF`), sem raciocínio, três respostas por imagem:

| Imagem | Pelo texto transcrito | Vendo a imagem |
|---|---|---|
| 7 (tênis, tela inteira) | certa, mas sem uma das opções | certa, com as três opções |
| 8 (cachorro, tela inteira) | em dúvida, sem uma das opções | certa, com as três opções |
| 14 ("em que vive", só texto) | em dúvida | certa, se `e` valer como o rótulo de "em que" |
| 16 (Turma da Mônica) | certa | certa, se `d` valer como o rótulo de "II e III" |
| 10 ("Lia é...") | em dúvida | em dúvida, distraído pelo desenho do homem bravo |
| 15 (Calvin) | em dúvida, como devia | **errada sem dúvida**: D três vezes, esperada A |

- O modelo reconheceu as setas, mas só considerou a força normal e ignorou o atrito. A resposta A foi deduzida por quem mediu, não vem de gabarito oficial.
- Tempo das três respostas: 34 a 46 s nas imagens pequenas e cerca de 90 s nas de tela inteira. Quase tudo é ler a imagem na primeira; as outras duas levam de 5 a 8 s cada. Memória de vídeo não medida. Falta ver se reduzir ou recortar a imagem acelera sem perder opções.
