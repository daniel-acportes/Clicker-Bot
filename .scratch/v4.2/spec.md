# Versão 4.2: print temporário, autocompletar de variáveis e variáveis editáveis

Status: ready-for-agent

## Problema

Para saber se a tela mudou durante um fluxo (um botão que sumiu, uma página que carregou), o usuário só pode comparar uma área com uma imagem de referência tirada na hora de editar. Não há como comparar "a tela de antes" com "a tela de agora" dentro de uma mesma execução.

Para usar uma variável num texto, o usuário precisa lembrar o nome exato e digitar `{nome}` à mão.

Um fluxo usado como bloco dentro de outro roda sempre com os mesmos valores das variáveis. Para reaproveitar a mesma estrutura com outro valor (outro contador, outra data), o usuário precisa duplicar o fluxo inteiro.

## Solução

- A ação "Print guardado" ganha o modo **Print temporário**: uma foto da tela inteira, com um nome, que só existe até o fim da execução do fluxo que a tirou. A condição de imagem pode comparar uma área da tela de agora com a mesma área de um print temporário.
- Ao digitar `{` num campo que aceita variáveis, abre uma lista com as variáveis do fluxo, que filtra conforme se digita e insere `{nome}`.
- Uma variável pode ser marcada como **Variável editável**. No fluxo de fora, o painel do bloco do fluxo de dentro mostra as variáveis editáveis, e o usuário pode dar a cada uma um **Valor próprio**, que vale só para esse bloco. O fluxo de dentro não muda.

## Histórias de usuário

Print temporário

1. Como usuário, quero escolher, na ação "Print guardado", entre "Guardar na pasta" e "Temporário", para tirar uma foto que só serve para comparar durante a execução.
2. Como usuário, quero dar um nome ao print temporário, para escolhê-lo depois numa condição.
3. Como usuário, quero que o nome do print temporário seja um texto fixo, de 1 a 40 caracteres, sem `{variáveis}`, para a condição sempre achar o mesmo print.
4. Como usuário, quero que tirar um print temporário com um nome já usado troque o anterior, para comparar a cada volta de um laço com a tela da volta anterior.
5. Como usuário, quero que o print temporário fotografe a tela inteira, para escolher a área só na condição.
6. Como usuário, quero que o print temporário não apareça na pasta de prints nem no histórico, para não juntar arquivos que não pedi.
7. Como usuário, quero que o print temporário dure até o fim da execução do fluxo, inclusive entre repetições, como as variáveis.
8. Como usuário, quero que um fluxo de dentro não veja os prints temporários do de fora, nem o de fora os do de dentro, para cada fluxo funcionar igual sozinho ou como bloco.
9. Como usuário, quero que o cartão da ação mostre que o print é temporário e o nome dele, para distinguir do print guardado na pasta.
10. Como usuário, quero que os prints temporários de uma execução sumam quando ela termina, mesmo se o app fechar no meio, para não ocupar disco.

Condição com print temporário

11. Como usuário, quero escolher, na condição de imagem, "Comparar com: imagem de referência" ou "print temporário", para comparar com a tela de antes.
12. Como usuário, quero escolher o print temporário numa lista com os nomes que as ações do fluxo tiram, para não errar o nome.
13. Como usuário, quero marcar uma área e que a condição compare essa área da tela de agora com a mesma área do print temporário, usando a semelhança mínima.
14. Como usuário, quero que, com o print temporário, a condição só tenha o modo "A área é igual", e uso o "não" para saber se a tela mudou.
15. Como usuário, quero que o cartão da condição diga com qual print temporário ela compara.
16. Como usuário, quero que salvar recuse uma condição que cite um print temporário que nenhuma ação do fluxo tira, com o motivo.
17. Como usuário, quero que a execução pare com "O print temporário X ainda não foi tirado." se a condição rodar antes do print, para entender o erro.
18. Como usuário, quero que o "Testar agora" de uma condição com print temporário diga que esse print só existe durante a execução, em vez de dar verdadeiro ou falso.
19. Como usuário, quero que a condição com print temporário funcione na decisão e no "Repetir até".
20. Como usuário, quero que a condição com print temporário respeite a resolução do fluxo, como a condição com referência.

Autocompletar de variáveis

21. Como usuário, quero que, ao digitar `{` no "Digitar texto" ou no nome do print guardado, abra uma lista com as variáveis do fluxo aberto.
22. Como usuário, quero que continuar digitando filtre a lista pelo começo do nome, sem diferenciar maiúsculas.
23. Como usuário, quero escolher com as setas e inserir com Enter ou Tab, ou com um clique, para que o campo fique com `{nome}` e o cursor logo depois.
24. Como usuário, quero fechar a lista com Esc, ou digitando algo que não bate com nenhuma variável, sem perder o que digitei.
25. Como usuário, quero que a lista só mostre as variáveis que o campo aceita (sem os arrays), para não inserir algo que o salvar recusaria.
26. Como usuário, quero que, sem variáveis no fluxo, a lista não abra.
27. Como usuário, quero que a lista funcione só com o teclado e seja lida por leitor de tela.

Variável editável e valor próprio

28. Como usuário, quero marcar, no formulário da variável, "Editável por outro fluxo", desligado por padrão.
29. Como usuário, quero que a opção não apareça nas regras junção e percorrer, porque nelas o que se mexe é o array.
30. Como usuário, quero que a lista de variáveis do fluxo mostre quais são editáveis.
31. Como usuário, quero clicar no bloco de um fluxo de dentro e ver, no painel, as variáveis editáveis dele, com o valor do próprio fluxo à vista.
32. Como usuário, quero escolher, para cada variável editável, "Usar o do fluxo" ou "Valor próprio".
33. Como usuário, quero, no valor próprio, mudar só os valores da regra: o valor (fixa), o inicial, o passo e o limite (progressiva e regressiva), o mínimo e o máximo (aleatória), os itens (lista). Nunca o nome, o tipo, a regra nem a opção de editável.
34. Como usuário, quero digitar os valores à mão, nos mesmos formatos do formulário da variável (data, hora, número, texto).
35. Como usuário, quero que o painel diga "Esse fluxo não tem variáveis editáveis." quando não houver nenhuma.
36. Como usuário, quero que salvar recuse um valor próprio inválido (formato errado, limite antes do inicial, mínimo acima do máximo), dizendo o bloco e a variável.
37. Como usuário, quero que, ao executar, o fluxo de dentro rode com os valores próprios desse bloco e, nos demais, com os dele.
38. Como usuário, quero que dois blocos do mesmo fluxo de dentro tenham valores próprios independentes.
39. Como usuário, quero que o fluxo de dentro, aberto ou executado sozinho, continue com os valores dele.
40. Como usuário, quero que quem usa "Usar o do fluxo" acompanhe quando o fluxo de dentro muda o valor.
41. Como usuário, quero que o cartão do bloco do fluxo de dentro indique quando ele tem valores próprios.
42. Como usuário, quero que só o fluxo logo de fora ajuste: A, que contém B, que contém C, ajusta só as variáveis de B.

Quando o fluxo de dentro muda

43. Como usuário, quero que renomear uma variável editável leve o valor próprio junto nos fluxos que a usam.
44. Como usuário, quero que apagar a variável, desmarcar "Editável", trocar o tipo ou a regra, ou deixar um valor próprio inválido descarte esse valor nos fluxos que a usam.
45. Como usuário, quero um aviso dizendo quais fluxos perderam valores próprios, como os avisos de quando uma gravação muda de nome.
46. Como usuário, quero que, se o fluxo de dentro foi mudado fora do app e um valor próprio ficou inválido, a execução pare com o motivo, dizendo o fluxo.

Arquivos e outros PCs

47. Como usuário, quero que fluxos com print temporário, variáveis editáveis e valores próprios sejam exportados e importados como os outros.
48. Como usuário, quero que fluxos antigos abram e rodem igual.

## Decisões de implementação

- **Arquivo do fluxo** (campos opcionais, para os antigos continuarem válidos):
  - Ação de print temporário: `{"tipo": "print", "temporario": "<nome>"}`. Não tem `nome`: o print guardado continua como está.
  - Condição de imagem com print temporário: os campos da área, `"temporario": "<nome>"` no lugar de `referencia`, a semelhança e o "não". Sem `modo`.
  - Variável editável: `"editavel": true`, só quando verdadeiro e só nas regras fixa, progressiva, regressiva, aleatória e lista.
  - Bloco de fluxo com valores próprios: `"valores": {"<variável>": {"<campo>": <valor>}}`, só com os campos alterados e só quando há algum. Valor próprio guardado por bloco (ADR 0007).
- **Validação** (App): o nome do print temporário tem de 1 a 40 caracteres e não é só espaço. Uma condição com print temporário precisa de uma ação do mesmo fluxo que tira esse nome. Um valor próprio é conferido juntando-o à variável do fluxo de dentro e passando o resultado pela mesma validação de variável; os campos permitidos são os de valor da regra, nunca `nome`, `tipo`, `regra` nem `editavel`.
- **Execução**: cada execução de fluxo (inclusive a de um fluxo de dentro) tem seus prints temporários, assim como tem suas variáveis. O print é guardado num arquivo numa pasta temporária do app, apagada no fim da execução e na abertura do app (restos de uma execução interrompida). Para o fluxo de dentro, as variáveis são montadas a partir das dele com os valores próprios do bloco por cima; o resto do processo não muda.
- **Dispositivo**: a comparação ganha um jeito de recortar o print temporário (tela inteira) na mesma área antes de comparar com a área da tela de agora. A área está em coordenadas da tela, e o print começa na origem da tela virtual (com dois monitores, pode ser negativa). O dispositivo falso dos testes ganha o mesmo.
- **"Testar agora"** de uma condição com print temporário devolve o aviso de que esse print só existe durante a execução.
- **Quando o fluxo de dentro é salvo**: o mesmo mecanismo que hoje atualiza os fluxos quando uma gravação ou um fluxo muda de nome atualiza os valores próprios nos fluxos que usam esse fluxo, conforme as histórias 43 a 45, e devolve a lista de fluxos que perderam valores para o aviso.
- **Editor**: o autocompletar é um único componente ligado aos campos que aceitam `{nome}`. O painel do bloco de fluxo pede ao App as variáveis editáveis do fluxo de dentro, com os valores atuais. A interface segue o DESIGN.md.
- Nenhuma dependência nova.

## Decisões de teste

- Um bom teste olha só o comportamento visível: o que o App aceita ou recusa ao salvar, o que a execução faz no dispositivo falso, o que a página do editor mostra e grava. Não olha detalhes internos.
- Pontos de teste, os mesmos de sempre:
  - a API do App com o dispositivo falso (exemplos: os testes de condição de imagem, de executar fluxo, de fluxo dentro de fluxo e de variáveis);
  - a página do editor no Edge sem janela (exemplos: os testes do editor e das telas).
- O recorte real do print temporário e a comparação com a tela só são conferidos num teste real novo em `testes_reais/`.
- As capturas ganham as telas novas: o painel do print temporário, a condição com print temporário, a lista do autocompletar e o painel do bloco de fluxo com variáveis editáveis.

## Fora do escopo

- Passar uma variável do fluxo de fora como valor próprio (`{contador}` do fluxo de fora). Fica para depois (ADR 0007).
- Autocompletar nos campos de valor próprio.
- O modo "Existe na área" com print temporário.
- Print temporário na ação "Clicar em".
- Um fluxo de fora ajustar variáveis de um fluxo dois níveis abaixo.
- Print temporário com nome que usa variáveis.
- Ver ou salvar um print temporário depois da execução.

## Observações

- Termos novos no glossário: Print temporário, Variável editável, Valor próprio.
- ADR 0007: valores próprios ficam no bloco do fluxo de fora.
