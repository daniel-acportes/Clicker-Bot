# Versão 4.1: achar na tela, fluxos dentro de fluxos e exportar tudo

Status: ready-for-agent

## Problema

Na v4.0, um clique do fluxo só vai a um ponto fixo da tela. Se o botão muda de lugar (outra janela, outra rolagem, uma lista que cresceu), o clique erra. A condição de imagem só confere se uma área fixa está igual à referência, sem dizer se a imagem aparece em algum lugar dentro dela. Um pedaço de fluxo usado em vários fluxos precisa ser montado de novo em cada um. E exportar tudo obriga a marcar gravação por gravação e fluxo por fluxo.

## Solução

- Uma ação nova, **"Clicar em"**, procura um texto (com o OCR do Windows, ADR 0005) ou uma imagem de referência (com numpy, ADR 0006) dentro de uma área marcada e clica no centro do que achou. Se ainda não achou, ela continua procurando por um tempo, e depois a execução para com o motivo.
- A condição de imagem ganha o modo **"existe na área"**, além do modo de hoje, **"a área é igual"**.
- Um bloco novo, **Fluxo**, roda outro fluxo salvo. Nenhum fluxo pode conter a si mesmo, nem por meio de outro fluxo.
- Na janela de exportar, cada grupo (Gravações e Fluxos) tem uma caixinha que marca ou desmarca todos os itens visíveis.

## Histórias de usuário

### Clicar em
1. Como usuário, quero adicionar pela torre de ações do editor uma ação "Clicar em", com ícone próprio, ao lado do Clique.
2. Como usuário, quero escolher se a ação procura um texto ou uma imagem.
3. Como usuário, quero, no modo texto, digitar o texto procurado e escolher entre ler a tela inteira e uma área marcada.
4. Como usuário, quero, no modo imagem, marcar uma área e tirar o print de referência do elemento, como na condição de imagem, mas sabendo que o elemento será procurado em qualquer lugar da área.
5. Como usuário, quero, no modo imagem, informar a semelhança mínima (1 a 100 %, padrão igual ao da condição de imagem).
6. Como usuário, quero escolher o botão (esquerdo, direito ou do meio) e o clique simples ou duplo, como no Clique.
7. Como usuário, quero que o clique caia no centro do texto ou da imagem achada.
8. Como usuário, quero que a ação continue procurando por até N segundos (0 a 3600, padrão 10), para que um elemento que demora a aparecer ainda seja clicado.
9. Como usuário, quero que, se não achar no prazo, a execução pare com o motivo "não achou …" no histórico e na notificação.
10. Como usuário, quero que, com várias ocorrências do texto, o clique vá na primeira em ordem de leitura (de cima para baixo, da esquerda para a direita).
11. Como usuário, quero que, com várias ocorrências da imagem, o clique vá na mais parecida e, no empate, na primeira em ordem de leitura.
12. Como usuário, quero que o texto seja comparado sem diferenciar maiúsculas nem espaços extras, numa linha só da tela.
13. Como usuário, quero ver no cartão do bloco um resumo como "Clicar em "Salvar" na área em 100, 200" ou "Clicar na imagem na área em 100, 200".
14. Como usuário, quero que o histórico registre onde clicou, como no Clique.
15. Como usuário, quero que o salvar recuse um "Clicar em" incompleto, com o motivo, como nos outros blocos.
16. Como usuário, quero que a área do "Clicar em" siga a resolução do fluxo, como o ponto do Clique.
17. Como usuário, quero que, sem o idioma do OCR, um "Clicar em" texto pare a execução com o motivo, como a condição de texto.

### Existe na área
18. Como usuário, quero escolher na condição de imagem entre "a área é igual" (como hoje) e "existe na área".
19. Como usuário, quero que "existe na área" seja verdadeira se a referência aparecer em qualquer lugar da área com a semelhança mínima.
20. Como usuário, quero que o "não" (negar) e o "Testar agora" funcionem nos dois modos.
21. Como usuário, quero que minhas condições de imagem antigas continuem no modo "a área é igual", sem eu fazer nada.
22. Como usuário, quero ver no cartão da decisão e no histórico qual dos dois modos a condição usa.

### Fluxo dentro de fluxo
23. Como usuário, quero adicionar pela torre do editor um bloco Fluxo e escolher numa lista um dos fluxos salvos, como escolho uma gravação.
24. Como usuário, quero que a lista não ofereça o próprio fluxo nem os fluxos que, direta ou indiretamente, já o contêm.
25. Como usuário, quero que salvar recuse um fluxo que contenha a si mesmo por outro caminho, mostrando o caminho (ex.: "A › B › A").
26. Como usuário, quero que o bloco Fluxo rode o fluxo de dentro uma vez, do primeiro ao último bloco, e depois siga para o próximo bloco; para repetir, uso um laço.
27. Como usuário, quero que o fluxo de dentro tenha as próprias variáveis, que começam do valor inicial a cada vez que ele roda, sem ver nem mudar as do fluxo de fora.
28. Como usuário, quero que interromper pelo atalho pare tudo, de dentro e de fora, e que avançar funcione nas gravações de dentro como nas de fora.
29. Como usuário, quero que o histórico mostre uma linha "Fluxo X" com os blocos do fluxo de dentro recuados abaixo dela.
30. Como usuário, quero que um erro dentro do fluxo de dentro pare a execução inteira com o motivo, dizendo em qual fluxo foi.
31. Como usuário, quero que renomear um fluxo atualize os blocos Fluxo que o usam, em qualquer profundidade.
32. Como usuário, quero que apagar um fluxo usado em outros me avise quais são e tire os blocos dele, como acontece com as gravações.
33. Como usuário, quero que exportar um fluxo leve junto, em qualquer profundidade, os fluxos que ele usa, com as gravações e as imagens de referência deles.
34. Como usuário, quero que importar traga esses fluxos com as regras de nome repetido de hoje, mantendo os blocos Fluxo apontando para os nomes certos.
35. Como usuário, quero que um fluxo com bloco Fluxo não tenha ponto de parada, como os com decisões, laços ou variáveis.
36. Como usuário, quero que agendar um fluxo considere os de dentro: se algum tiver gravação "até avançar" ou "Repetir até" sem limite, o agendamento é recusado como hoje.
37. Como usuário, quero não poder executar nem apagar, pela janela principal, um fluxo que o editor aberto está editando, como hoje.
38. Como usuário, quero ver no cartão o nome do fluxo de dentro e saber se ele não existe mais (apagado fora do app), com o salvar recusando.

### Exportar tudo
39. Como usuário, quero uma caixinha no título dos grupos "Gravações" e "Fluxos" da janela de exportar que marca ou desmarca todos os itens do grupo.
40. Como usuário, quero que essa caixinha fique no estado intermediário quando só parte do grupo estiver marcada.
41. Como usuário, quero que, com busca ou filtro de partição, ela marque e desmarque só os itens visíveis.
42. Como usuário, quero usá-la pelo teclado e que o leitor de tela anuncie o estado dela.

## Decisões de implementação

### Achar na tela
- O dispositivo ganha duas capacidades novas, simuladas pelo dispositivo falso: **procurar uma imagem numa área** (devolve a posição e a semelhança da melhor ocorrência, ou nada) e **ler as linhas de texto de uma área com a posição de cada palavra** (o OCR do Windows já devolve as palavras com o retângulo delas; o script do PowerShell passa a devolvê-las).
- A busca de imagem usa numpy (ADR 0006), com a mesma semelhança da condição de imagem de hoje: a fração dos pixels dentro da tolerância por canal. A escala é exata.
- numpy entra no `requirements.txt` e no instalador; o instalador gerado precisa rodar a busca.
- O "Clicar em" texto acha a primeira linha, em ordem de leitura, que contém o texto (comparação sem maiúsculas nem espaços extras) e clica no centro do retângulo que junta as palavras que formam o trecho achado.
- O "Clicar em" repete a procura enquanto não achar, até o prazo, no máximo duas vezes por segundo, como o "Repetir até". O atalho de interromper e o avançar interrompem a espera. Prazo 0: procura uma vez.
- A área do "Clicar em" entra na resolução do fluxo como o ponto do Clique e a área das condições, e a imagem de referência dele segue as regras das imagens de referência (pasta do fluxo, renomeada, apagada e exportada com ele).
- A condição de imagem ganha o campo do modo; um arquivo sem o campo é o modo "a área é igual".

### Fluxo dentro de fluxo
- Bloco novo do tipo fluxo, só com o nome do fluxo de dentro (sem velocidade nem ciclos).
- Ciclos: o app monta o grafo "fluxo usa fluxo" a partir dos arquivos salvos; a lista do editor tira o próprio fluxo e todo fluxo que o alcança; salvar recusa um ciclo com o caminho.
- Execução: o bloco lê o arquivo do fluxo de dentro na hora, valida, cria as variáveis dele do zero e percorre a árvore dele com a mesma execução (mesmo histórico, mesmas teclas presas, mesmo interromper). Um ciclo vindo de arquivos editados fora do app é detectado na execução e para com o motivo.
- Renomear e apagar fluxo percorrem as árvores de todos os fluxos, como hoje se faz com gravações.
- A exportação fecha o conjunto: fluxos marcados, mais os fluxos de dentro em qualquer profundidade, mais as gravações e as imagens de todos. A importação renomeia os repetidos e atualiza os blocos Fluxo dos importados.
- Ponto de parada: um fluxo com bloco Fluxo é tratado como os com decisão, laço ou variável.
- Agendamento: a recusa por "até avançar" e por "Repetir até" sem limite olha também os fluxos de dentro.

### Exportar tudo
- Só a página: uma caixinha no `legend` de cada grupo, com estado intermediário, agindo sobre os itens visíveis. O `App.exportar` não muda.

### Editor
- "Clicar em" entra na torre de ações; Fluxo entra na torre como tipo novo, com a lista dos fluxos salvos. Visual pelo DESIGN.md e pelas referências de `design-ref/`.

## Decisões de teste

- Os mesmos pontos de teste da v4.0: o `App` com o dispositivo falso e uma pasta temporária, e a página com Playwright sobre o mesmo `App` (janela principal e editor). A busca de imagem e as palavras do OCR entram pelo dispositivo falso.
- A busca de imagem com numpy ganha testes próprios com imagens pequenas montadas no teste (achou, não achou, mais de uma ocorrência, semelhança no limite).
- Um bom teste verifica o que o usuário observa: o que foi enviado ao dispositivo (onde clicou), o arquivo salvo, o que a página mostra, a linha no histórico.
- Exemplos a seguir: `test_executar_fluxo.py` e `test_avancar.py` para a execução; `test_fluxos.py` e `test_tela_fluxos.py` para o editor; `test_imagem.py` para a condição de imagem; `test_exportar.py` e `test_importar.py` para exportar e importar.
- As telas novas do editor entram em `tests/capturas.py`.
- OCR real, busca de imagem real e o clique de verdade ficam fora da suíte e terminam com testes reais.

## Fora do escopo

- Procurar imagem com outra escala ou rotação.
- Texto quebrado em mais de uma linha da tela.
- Variáveis compartilhadas entre o fluxo de fora e o de dentro, ou passadas como parâmetro.
- Opções no bloco Fluxo (velocidade, repetições).
- Ponto de parada dentro do fluxo de dentro.
- Clicar em um ponto relativo ao que foi achado (deslocamento).
- Marcar todos por partição na exportação.

## Observações

- Trabalhar na branch `v4.1`, criada da `main`.
- O repositório no GitHub é público: prints e imagens de referência do usuário não vão para o git.
