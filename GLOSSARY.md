# Clicker-Bot

Grava o que o usuário faz com o mouse e o teclado e reproduz depois.

## Language

**Gravação**:
Uma sequência de etapas salva com um nome.
_Avoid_: Macro, procedimento, script

**Etapa**:
Uma interação de mouse ou teclado dentro de uma gravação, com o momento em que ocorreu e, no mouse, a posição na tela.
_Avoid_: Ação (é montada no editor, não gravada), evento, passo

**Regravar**:
Gravar de novo uma gravação salva, trocando o conteúdo antigo pelo novo.
_Avoid_: Editar

**Trajeto**:
O caminho do cursor entre as etapas de uma gravação.

**Execução**:
Uma reprodução de uma gravação, com um ou mais ciclos.
_Avoid_: Playback, replay

**Ciclo**:
Uma passagem completa por todas as etapas de uma gravação.
_Avoid_: Loop, repetição

**Tempo de execução**:
Por quanto tempo uma execução continua começando ciclos novos, como alternativa a um número de ciclos ou a rodar até parar.
_Avoid_: Duração (é o tamanho de uma gravação), timer

**Fluxo**:
Um fluxograma de blocos montado no editor de fluxos e executado do primeiro ao último bloco, seguindo os ramos das decisões e as voltas dos laços. Pode conter outros fluxos, mas nunca a si mesmo, nem por outro fluxo.

**Bloco**:
Uma peça do fluxo: uma gravação, outro fluxo, uma ação, uma decisão, um laço, um bloco AI ou um "próximo valor" de uma variável.
_Avoid_: Nó, passo, item

**Ação**:
Um único comando montado no editor, sem ter sido gravado: um clique, um clique no texto ou na imagem que aparecer numa área, uma combinação de teclas, digitar um texto, esperar, rolar, tirar um print guardado ou temporário, transcrever ou calcular.
_Avoid_: Etapa (é o que se grava), comando

**Condição**:
Uma pergunta sobre a tela, o PC ou uma variável que, na hora, é verdadeira ou falsa: a cor de um ponto, se um app está aberto, se um texto aparece, se uma área da tela está igual a uma imagem de referência ou a contém em qualquer lugar, se uma área está igual à mesma área de um print temporário, ou o valor de uma variável.

**Área**:
Um retângulo marcado na tela, onde uma condição ou uma ação olha.
_Avoid_: Intervalo, região

**Decisão**:
Um bloco que testa uma ou mais condições (todas com "e" ou todas com "ou") e segue pelo ramo ENTÃO, se o teste der verdadeiro, ou pelo SENÃO.
_Avoid_: SE, if, condicional

**Laço**:
Um bloco que repete os blocos de dentro dele: um número de vezes, ou até as condições darem verdadeiro.
_Avoid_: Loop, while, ciclo (é a passagem por uma gravação)

**Variável**:
Um valor com nome e tipo, criado num fluxo, que muda segundo uma regra (fixo, progressivo, regressivo ou aleatório) e pode ser usado em condições, em contas, em textos digitados e no nome de prints. Só a de regra fixa recebe o resultado de Transcrever, Calcular ou AI, que vale até o fim da execução e não muda o fluxo salvo.

**Variável editável**:
Uma variável que um fluxo de fora pode ajustar ao usar o fluxo dela como bloco, só nos valores da regra, nunca no nome, no tipo ou na regra.

**Condição editável**:
Uma condição de imagem, com nome, cuja área e imagem de referência um fluxo de fora pode trocar ao usar o fluxo dela como bloco.

**Laço editável**:
Um laço, com nome, cujo número de vezes ou de limite um fluxo de fora pode trocar ao usar o fluxo dele como bloco, nunca o tipo do limite.

**Valor próprio**:
O valor que um fluxo de fora dá a uma variável, condição ou laço editável de um fluxo de dentro. Vale só quando esse bloco roda; o fluxo de dentro, aberto ou executado sozinho, continua com o valor dele.
_Avoid_: Sobrescrita, override, herança

**Ajuste rápido**:
O popup da engrenagem de um fluxo que muda, sem abrir o editor, os valores das variáveis, condições e laços editáveis dele. Muda o próprio fluxo, como o editor; não cria valor próprio.

**Pausa entre blocos**:
O tempo que todo fluxo espera ao fim de cada ação ou gravação, igual para todos os fluxos (padrão 1 s; 0 desliga). Não soma ao bloco "Esperar" nem ao fim de decisões, laços e fluxos de dentro.

**Seleção**:
Os blocos do editor, ou os itens de uma lista, marcados juntos para mover ou excluir de uma vez.
_Avoid_: Grupo (soa como partição)

**Desfazer**:
Voltar o fluxo aberto no editor ao estado antes da última mudança, até 10 vezes.
_Avoid_: Undo

**Próximo valor**:
O bloco que faz uma variável passar ao valor seguinte da sua regra.

**Transcrever**:
A ação que lê todo o texto de uma área, da tela inteira ou de um print temporário e o guarda numa variável de texto.
_Avoid_: OCR (é a técnica), ler texto (é o que a condição de texto faz)

**Calcular**:
A ação que resolve uma conta, escrita nela ou guardada pela AI numa variável de texto, e guarda o resultado numa variável numérica.

**Conta**:
Uma expressão com números, variáveis numéricas, soma, subtração, multiplicação, divisão, potência e parênteses. Não tem incógnita.
_Avoid_: Fórmula, equação, expressão

**Abreviação**:
Um número escrito de forma curta, como 1.33M ou 2 mil. O bloco AI pode explicá-la ao modelo, pondo o valor ao lado, sem mudar o texto guardado.

**Formato do número**:
Como uma variável numérica aparece: Número (1000000), Letras (1M), Notação científica (1 × 10⁶) ou Auto, que repete o formato em que o valor chegou.

**AI**:
O bloco em que um modelo no próprio PC lê um texto, segue um contexto e preenche uma resposta, seguindo depois pelo ramo RESPONDEU ou EM DÚVIDA. Só interpreta: nunca clica nem digita.
_Avoid_: Interpretar, IA, assistente

**Contexto**:
O texto, escrito pelo usuário ou vindo de um modo, que diz ao bloco AI o que fazer com o que lê.
_Avoid_: Prompt, instrução

**Modo**:
Um ponto de partida para o bloco AI, com contexto, resposta e opções já preenchidos e editáveis. Vem com o app (Múltipla escolha, Texto em cálculo, Que tela é esta? ou Livre, em branco) ou é salvo pelo usuário com um nome. O bloco guarda uma cópia: mudar o modo não muda os blocos que partiram dele.
_Avoid_: Modelo de contexto, harness, template, preset

**Resposta**:
As variáveis que um bloco AI preenche, cada uma com a descrição do que deve entrar nela.
_Avoid_: Output, saída

**Motivo**:
A frase em que a AI justifica a resposta antes de dá-la. Aparece no teste e no histórico; não vai para nenhuma variável.

**Em dúvida**:
O ramo do bloco AI quando a resposta não é confiável: as respostas divergiram, faltam dados, a conta é inválida ou o prazo acabou. Seguir por RESPONDEU não garante que a resposta está certa.
_Avoid_: Não entendeu, erro

**Modelo**:
Um arquivo de inteligência artificial que o usuário baixa e que roda no próprio PC: o transcritor ou um dos modelos do bloco AI.
_Avoid_: Motor (é o programa que roda o modelo)

**Raciocínio**:
Quanto um modelo pensa antes de responder, nas opções que ele próprio oferece.

**Print guardado**:
Uma foto da tela tirada por uma ação, guardada numa pasta que o app nunca limpa, ao contrário das fotos do histórico.
_Avoid_: Captura, screenshot

**Print temporário**:
Uma foto da tela inteira tirada por uma ação, com um nome, que só existe até o fim da execução do fluxo que a tirou e só serve para condições desse fluxo. Tirar outro com o mesmo nome troca o anterior.
_Avoid_: Captura, print guardado (esse fica na pasta)

**Avançar**:
Encerrar a gravação atual de um fluxo e seguir para a próxima.
_Avoid_: Pular

**Ponto de parada**:
A gravação e a repetição em que um fluxo interrompido parou, de onde ele pode continuar na próxima execução manual. Só existe em fluxos sem decisões, laços nem variáveis.
_Avoid_: Checkpoint, progresso, save

**Atalho**:
A tecla ou combinação, escolhida pelo usuário, que inicia e interrompe a gravação ou a execução, ou avança um fluxo.
_Avoid_: Hotkey

**Agendamento**:
A ordem de executar uma gravação ou um fluxo em um horário, nos dias da semana escolhidos ou em uma data.
_Avoid_: Alarme, despertador, tarefa

**Partição**:
Um grupo com nome que organiza gravações ou fluxos. Cada item fica em no máximo uma, e as das gravações são separadas das dos fluxos.
_Avoid_: Pasta, categoria, seção

**Exportação**:
Um arquivo com nome que leva gravações e fluxos para outro PC; ao importar, eles entram numa partição com esse nome.
_Avoid_: Pacote, backup

**Histórico**:
As execuções passadas, cada uma com a data, o resultado e as fotos da tela.
_Avoid_: Log, vídeo, registro
