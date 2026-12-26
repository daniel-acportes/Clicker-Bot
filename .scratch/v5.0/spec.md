# Versão 5.0: Transcrever, Calcular e números com formato

Status: ready-for-agent

Base da v5.1 (bloco AI). Já é útil sozinha.

## Problema

O app só procura textos que o usuário já conhece: não há como ler um texto qualquer da tela e guardá-lo. As variáveis só mudam pela própria regra, então nenhum bloco entrega um resultado para o bloco seguinte. Não há contas. E números grandes de jogos (1.33M, 2B, 5Qa) não cabem em variável nenhuma.

## Solução

- A ação **Transcrever** lê o texto de uma área, da tela inteira ou de um print temporário e o guarda numa variável de texto.
- A ação **Calcular** resolve uma conta escrita com botões e variáveis e guarda o resultado numa variável numérica.
- As variáveis numéricas ganham **Formato do número** e, nas decimais, casas decimais de 0 a 5.
- A tela **Inteligência artificial** baixa, mostra e apaga o motor e o transcritor. A v5.1 põe nela os modelos do bloco AI.

## Histórias de usuário

Transcrever

1. Como usuário, quero adicionar a ação Transcrever pelo editor, como as outras ações.
2. Como usuário, quero escolher o que ler: a tela inteira, uma área marcada ou um print temporário do fluxo.
3. Como usuário, quero marcar a área na tela do mesmo jeito das outras ações.
4. Como usuário, quero, com um print temporário, ler ele inteiro ou só uma área dele.
5. Como usuário, quero que salvar recuse um print temporário que nenhuma ação do fluxo tira.
6. Como usuário, quero escolher a variável de texto que recebe a transcrição numa lista só com as que servem.
7. Como usuário, quero que o texto venha com as quebras de linha e sem códigos de formatação: `5²`, nunca `\(5^{2}\)`.
8. Como usuário, quero transcrever textos em português e em inglês sem escolher o idioma.
9. Como usuário, quero escolher o prazo, de 5 minutos no começo até 30 minutos.
10. Como usuário, quero que o próximo bloco comece assim que o texto chega, sem esperar o resto do prazo.
11. Como usuário, quero que a execução pare com o motivo se o prazo acabar.
12. Como usuário, quero que parar interrompa a leitura na hora, e que avançar a encerre e siga, com a variável como estava.
13. Como usuário, quero que uma área sem texto deixe a variável vazia, para testar isso numa decisão.
14. Como usuário, quero que o cartão mostre o que é lido e em qual variável fica.
15. Como usuário, quero ver no histórico o começo do texto transcrito.
16. Como usuário, quero que a área respeite a resolução do fluxo, como a condição de texto.

Tela Inteligência artificial

17. Como usuário, quero uma tela para baixar o transcritor, vendo o tamanho antes e o progresso durante.
18. Como usuário, quero cancelar um download e continuar depois de onde parou, inclusive se a internet cair.
19. Como usuário, quero que o app confira o arquivo baixado e recuse um corrompido.
20. Como usuário, quero ser avisado quando faltar espaço em disco, antes de começar.
21. Como usuário, quero apagar o transcritor e ver quanto espaço ele usa.
22. Como usuário, quero, ao adicionar Transcrever sem o transcritor baixado, um aviso que leve à tela de download, sem perder o fluxo aberto.
23. Como usuário, quero que executar um fluxo com Transcrever, inclusive num fluxo de dentro, sem o transcritor, seja recusado com o motivo antes do primeiro clique.
24. Como usuário, quero que um agendamento recusado por isso avise como os outros.
25. Como usuário sem placa compatível, quero que o transcritor funcione pelo processador.
26. Como usuário, quero que o modelo saia da memória ao fim da execução.
27. Como usuário, quero que nada do que é lido saia do meu PC.
28. Como usuário, quero que desinstalar o app apague o motor e os modelos.

Calcular

29. Como usuário, quero montar a conta num campo visual, com botões para + − × ÷, potência e parênteses.
30. Como usuário, quero inserir variáveis numéricas digitando `{` ou por um botão.
31. Como usuário, quero digitar a conta pelo teclado: `*` vira ×, `/` vira ÷ e `^` abre o expoente.
32. Como usuário, quero escrever números com vírgula ou ponto decimal e com letras (`1,5M`).
33. Como usuário, quero ver o erro da conta enquanto escrevo, com o lugar dele.
34. Como usuário, quero que a conta siga a prioridade: parênteses, potência, × e ÷, + e −.
35. Como usuário, quero escolher a variável numérica que recebe o resultado, inclusive uma que está na própria conta.
36. Como usuário, quero que o resultado seja arredondado só no fim, nas casas decimais da variável.
37. Como usuário, quero que a execução pare com o motivo em divisão por zero, em resultado acima do limite, em potência sem resultado real e em resultado quebrado numa variável inteira.
38. Como usuário, quero que o cartão mostre a conta como a escrevi e a variável que recebe.
39. Como usuário, quero ver no histórico a conta com os valores e o resultado.

Variáveis

40. Como usuário, quero que só variáveis de regra fixa recebam resultados, para não brigar com a regra.
41. Como usuário, quero que o resultado valha até o fim da execução, inclusive entre repetições, sem mudar o fluxo salvo.
42. Como usuário, quero que renomear uma variável a renomeie em Transcrever e em Calcular, e que apagar uma em uso seja tratado como nas outras ações.
43. Como usuário, quero escolher de 0 a 5 casas decimais em cada variável decimal, começando em 2.
44. Como usuário, quero escolher o formato de cada variável numérica: Número, Letras, Notação científica ou Auto, começando em Número.
45. Como usuário, quero que Número vá até 1 bilhão, e os outros até 10³⁶.
46. Como usuário, quero digitar `1M`, `1,5B`, `2 × 10^6` ou `2e6` nos campos de valor e nas condições de uma variável que não está em Número.
47. Como usuário, quero que `M` seja milhão e que `m` minúsculo colado ao número seja recusado, com a explicação.
48. Como usuário, quero que as comparações usem o valor: `1000K` é igual a `1M`.
49. Como usuário, quero que o Auto mostre o valor no formato em que ele chegou.
50. Como usuário, quero que `{variavel}` num texto saia no formato escolhido.
51. Como usuário, quero que valores próprios e ajuste rápido aceitem o formato da variável.
52. Como usuário, quero que fluxos antigos abram, rodem e mostrem os números como antes.
53. Como usuário, quero exportar e importar fluxos com as ações novas.

## Decisões de implementação

- **Motor e transcritor**: ADR 0010 e 0011. O catálogo (endereço com revisão fixa, tamanho, SHA-256) fica no código. O download reaproveita a leitura em blocos com conferência da atualização do app e passa a continuar um arquivo parcial. Os arquivos ficam na pasta de dados do app, numa subpasta de modelos, fora do git.
- **Módulo do motor**: um módulo novo com uma interface pequena: abrir um modelo, perguntar com prazo e interrupção, fechar. Esconde o processo, a porta, a chave e o HTTP (biblioteca padrão). Um modelo por vez; abrir outro fecha o anterior. O processo morre junto com o app, mesmo se ele travar.
- **Conferência antes do primeiro clique** (CODING_STANDARDS, regra 1): a existência do transcritor é conferida na mesma passagem que confere o fluxo inteiro e os de dentro.
- **Arquivo do fluxo**: ações novas `transcrever` (o que ler, a área ou o print temporário, a variável, o prazo) e `calcular` (a conta, a variável). Variável com `casas` e `formato` opcionais: ausentes valem 2 casas e Número. Fora do formato Número, os valores são texto (ADR 0012).
- **Limpeza da transcrição**: o modelo devolve potências, × e ÷ em LaTeX (`\(5^{2} \times 3\)`). A saída vira texto comum com expoentes Unicode.
- **Limite do texto recebido**: 20.000 caracteres; o que passar é cortado, com aviso no histórico. O texto digitado pelo usuário continua em 1.000.
- **Leitor de contas**: próprio, sem `eval`. Aceita as duas escritas (`5²` e `5**2`), porque a v5.1 recebe contas da AI em Python; a tela só mostra e explica a visual. `-5²` é −25 e potências encadeadas agrupam à direita. Limita o tamanho da conta e do expoente, para uma conta não travar o app.
- **Exatidão**: a conta usa número decimal exato, não ponto flutuante. Arredonda metade para longe do zero.
- **Letras**: K, M, B, T, Qa, Qi, Sx, Sp, Oc, No, Dc (10³ a 10³³, de mil em mil). A leitura de sufixos é uma função só, usada também pela v5.1. `K` aceita minúscula; as outras, não. Mostra vírgula decimal, como as variáveis de hoje.
- **Auto**: decidido pelo app, não pela AI. A variável repete o formato em que o valor chegou. No resultado de uma conta: se algum operando está em notação científica, usa ela; senão, se algum está em letras, usa letras; senão, número, e acima de 1 bilhão, letras.
- **Editor**: segue o DESIGN.md. A lista do `{` é o componente que já existe.
- Nenhuma dependência nova no Python.

## Decisões de teste

- Os mesmos pontos de sempre: a API do App com o dispositivo falso e a página do editor no Edge sem janela.
- Um ponto novo: um motor falso no lugar do módulo do motor, com respostas, demora e falhas combinadas. O módulo de verdade é testado contra um servidor HTTP local de mentira (download interrompido, hash errado, prazo).
- Contas e formatos têm uma tabela de casos (entrada, resultado ou erro), conferida também na página, como o contrato das regras do editor.
- Um teste real novo em `testes_reais/` transcreve uma imagem conhecida com o motor de verdade.
- Capturas: a tela Inteligência artificial (vazia, baixando, pronta), os painéis das duas ações e o formulário de variável numérica.

## Fora do escopo

- O bloco AI e os modelos dele (v5.1).
- Equações e incógnitas (`2x + 4 = 9`).
- Transcrever direto para uma variável numérica.
- Trocar o OCR do Windows na condição de texto e no "Clicar em".
- Raiz, porcentagem, resto e funções.
- Pacote CUDA.

## Observações

- Testado só na RX 6600: 2,6 a 19,3 s por imagem; carregar levou cerca de 4 s.
- O modelo pode pular textos soltos e pequenos (ADR 0011).

## Implantação

- A divisão em 8 tickets foi aprovada pelo usuário em 2026-12-25. Não é preciso perguntar de novo.
- **A implantação espera o usuário mandar começar.**
- Única obrigação do usuário: deixar o PC livre no ticket 08.
