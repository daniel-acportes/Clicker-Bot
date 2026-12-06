# Versão 3.1: outra resolução, ponto de parada, tempo de execução e organização à mão

Status: ready-for-agent

## Problema

O usuário grava num monitor 2560×1080 e quer executar as gravações no PC da mãe, que tem outra tela. Hoje a execução é recusada quando a resolução muda, e não há como levar gravações de um PC a outro. Um fluxo muito longo que precisa ser interrompido recomeça do zero. A organização em partições é feita só pela janela "Editar", os itens ficam em ordem alfabética, e não dá para criar uma partição vazia. Para rodar algo por um tempo, só há um número de ciclos ou "até parar".

## Solução

O app troca a resolução do Windows temporariamente: ao executar, para a da gravação; ao gravar, para uma escolhida pelo usuário, o que permite montar no PC dele gravações para o PC da mãe (ADR 0003). Gravações e fluxos são levados a outro PC por uma exportação com nome. Um fluxo interrompido guarda um ponto de parada e oferece continuar dali. Itens e partições são reorganizados arrastando, e um botão "+" cria partições. Execuções ganham a opção de tempo de execução.

## Histórias de usuário

### Outra resolução
1. Como usuário, quero que uma gravação feita em outra resolução rode no meu PC, desde que o monitor aceite aquela resolução, para não precisar regravar.
2. Como usuário, quero que a resolução original volte quando a execução termina, para, dá erro ou o app fecha, para não ficar com a tela errada.
3. Como usuário, quero ser avisado no início de que a tela vai mudar, para não me assustar com a piscada.
4. Como usuário, quero que um agendamento troque a resolução sozinho, porque ninguém está na frente do PC.
5. Como usuário, quero saber qual resolução a gravação precisa quando o monitor não aceita, para entender por que não rodou.
6. Como usuário, quero escolher em qual resolução gravar, para montar no meu PC gravações para um PC de outra tela.
7. Como usuário, quero que essa escolha valha também para o atalho de gravar.
8. Como usuário, quero ser avisado quando a escala do Windows for diferente da gravada, porque os cliques podem errar.
9. Como usuário com dois monitores, quero que gravações feitas com os dois continuem funcionando como hoje.

### Levar a outro PC
10. Como usuário, quero escolher gravações e fluxos e exportá-los num arquivo com o nome que eu der.
11. Como usuário, quero que exportar um fluxo leve junto as gravações dele.
12. Como usuário, quero importar o arquivo no outro PC e encontrar tudo numa partição com o nome da exportação.
13. Como usuário, quero que os fluxos importados usem as gravações que vieram com eles.
14. Como usuário, quero decidir se o que já existe com o mesmo nome é substituído, num aviso só, e poder cancelar a importação inteira.
15. Como usuário, quero que fluxos e agendamentos que usavam um item substituído passem a usar o importado.

### Ponto de parada
16. Como usuário, quero que um fluxo interrompido (pelo atalho, por erro, pela tela bloqueada ou com o PC desligado) lembre em qual gravação e repetição parou.
17. Como usuário, quero escolher entre "Continuar da gravação 5 de 12" e "Do começo" ao executar esse fluxo de novo.
18. Como usuário, quero que a retomada comece no início da gravação interrompida, porque no meio dela não se sabe o que já foi feito.
19. Como usuário, quero que o ponto de parada suma quando o fluxo termina, quando é editado ou quando escolho "Do começo".
20. Como usuário, quero que um agendamento sempre comece do começo, sem perguntar, mantendo o ponto de parada para a execução à mão.

### Tempo de execução
21. Como usuário, quero executar uma gravação por um tempo (até 23:59:59), além de um número de ciclos ou até parar.
22. Como usuário, quero o mesmo na repetição do fluxo e nas repetições do agendamento.
23. Como usuário, quero que, acabado o tempo, o ciclo em andamento termine antes de parar, para não deixar uma mensagem pela metade.

### Organizar à mão
24. Como usuário, quero arrastar gravações e fluxos para dentro de uma partição, entre partições ou para fora delas.
25. Como usuário, quero reordenar os itens dentro de uma partição como eu quiser, e que a ordem continue ao reabrir.
26. Como usuário, quero arrastar as partições para mudar a ordem delas.
27. Como usuário, quero soltar um item numa partição vazia minimizada.
28. Como usuário, quero um botão "+" nas abas Gravações e Fluxos para criar uma partição vazia.

## Decisões de implementação

### Resolução (ADR 0003)
- Tudo que fala com a tela passa pelo dispositivo: modos que o monitor aceita, quantos monitores estão ligados, a escala do Windows, trocar a resolução e restaurar. O dispositivo falso dos testes simula esses pontos.
- A troca é temporária (não grava no registro), para o Windows desfazer se o app morrer. O app restaura ao terminar, ao parar, ao dar erro e ao sair.
- Só com um monitor ligado. Com vários, se a área total for diferente da gravada, a execução é recusada como hoje, com o motivo.
- Monitor que não aceita o modo: recusa com "A gravação precisa da tela em L×A, que este monitor não aceita."
- Num fluxo com gravações de resoluções diferentes, a troca acontece entre uma gravação e outra; tudo é conferido antes de começar.
- O aviso de início diz a resolução para a qual a tela vai mudar. A execução segue sem confirmação.
- Gravações passam a guardar a escala do Windows. Escala diferente avisa no início e executa mesmo assim; gravações antigas, sem escala, não avisam.
- "Gravar em" é uma escolha salva, com "Resolução atual" como padrão e só os modos que o monitor aceita. Vale para o botão e para o atalho. A gravação guarda a resolução escolhida.

### Exportação
- Um botão "Exportar" no topo das abas abre uma janela com caixas de marcar, pesquisa e filtro por partição (como o montador de fluxo) e um campo de nome. O resultado é um arquivo `<nome>.clicker`, salvo onde o usuário escolher.
- O arquivo é um zip com as gravações e os fluxos, sem ícone, partição nem histórico. Um fluxo leva as gravações dele.
- "Importar", no topo das abas, abre o arquivo. As gravações entram numa partição com o nome da exportação na aba Gravações; os fluxos, numa da aba Fluxos. Se a partição já existe, os itens se juntam a ela.
- Os nomes continuam únicos no app inteiro. Nomes que já existem geram um aviso só, listando todos: "Sim" apaga os antigos, coloca os importados na partição da importação e troca as referências de fluxos e agendamentos; "Cancelar" não importa nada. O histórico dos antigos fica.
- Um arquivo danificado ou de versão desconhecida é recusado sem importar nada.

### Ponto de parada
- Fica num arquivo próprio, um por fluxo: gravação do fluxo e repetição. É escrito ao começar cada gravação do fluxo, para sobreviver ao PC desligado.
- Some quando o fluxo termina (inclusive pelo tempo de execução), quando é salvo de novo, renomeado ou excluído, e ao escolher "Do começo".
- Ao executar à mão um fluxo com ponto de parada, um popup oferece "Continuar da gravação N de M" e "Do começo". Agendamento começa do começo e não apaga o ponto de parada.
- Só em fluxos. Gravação avulsa recomeça do começo.

### Tempo de execução
- Uma terceira opção, junto de "Até mandar parar" e "1–99": horas, minutos e segundos, de 00:00:01 a 23:59:59.
- Vale no popup da gravação, na repetição do fluxo e no agendamento. Não no ciclo de cada gravação dentro do fluxo.
- Acabado o tempo, nenhum ciclo novo começa; o ciclo em andamento termina. Isso conta como "terminou".
- O tempo conta a partir do início da execução, pelo relógio do dispositivo.

### Organização
- A ordem dos itens de cada partição (e dos sem partição) passa a ser guardada no arquivo de organização. Itens que ainda não têm posição vêm em ordem alfabética, depois dos que têm; um item novo entra no fim.
- Arrastar um item muda a partição e a posição; arrastar o título de uma partição muda a ordem delas. "Sem partição" fica fixo no topo e as vazias continuam minimizadas no fim, mas recebem itens.
- O campo de partição em "Editar" continua.
- O "+" cria uma partição vazia, aberta logo abaixo das outras, com o nome em edição. Sem nome, é descartada; nome repetido é recusado como no renomear.

## Decisões de teste

- Os pontos de teste são os mesmos da v3: o `App` com dispositivo falso e pasta temporária, e a tela com Playwright sobre o mesmo `App`. Resolução, modos aceitos, monitores e escala entram pelo dispositivo falso, como a hora e a tela de bloqueio.
- Um bom teste verifica o que o usuário observa: o que foi enviado ao dispositivo (incluindo trocar e restaurar a resolução), o arquivo salvo, o que aparece na tela.
- Exemplos a seguir: `test_executar_fluxo.py` e `test_avancar.py` para ponto de parada e tempo; `test_particoes.py` e `test_tela_particoes.py` para a organização.
- A troca real de resolução e os diálogos de abrir e salvar arquivo ficam fora da suíte e terminam com um teste real, avisado antes.

## Fora do escopo

- Nome único por partição (itens de mesmo nome em partições diferentes). Fica para depois: exige uma identidade interna para cada item e converter os dados.
- Escalar coordenadas ou procurar imagens na tela.
- Trocar a escala do Windows ou o zoom do navegador.
- Trocar a resolução com mais de um monitor ligado.
- Ponto de parada em gravação avulsa e retomada no meio de uma gravação.
- Tempo de execução no ciclo de cada gravação dentro do fluxo.
- Condicionais em fluxos, que ficam para a v4.

## Observações

- Trabalhar na branch `v3.1`, um ticket por vez onde a tela é a mesma.
- O repositório no GitHub é público; exportações e gravações do usuário não vão para o git.

## Implantação

- A divisão em tickets (01 a 08), a classificação, as dependências e a ordem foram aprovadas pelo usuário em 2026-12-05. A implantação só começa quando o usuário der o sinal.
- 01 e 03 podem rodar em paralelo, cada um na própria worktree; o resto em sequência.
- Obrigações do usuário: deixar o PC livre nos testes reais dos tickets 05, 06 e 08, avisado antes de cada um, e no `v2.py`/`segundo_plano.py` antes do merge; conferir a importação e a execução no PC da mãe depois da v3.1 pronta (não bloqueia tickets); mandar fazer merge, push e release.
