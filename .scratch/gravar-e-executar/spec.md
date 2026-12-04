# Gravar e executar interações de mouse e teclado

Status: ready-for-agent

## Problema

O usuário repete à mão as mesmas sequências de cliques, scroll e digitação. Ele quer fazer a sequência uma vez e deixar o computador repeti-la, no mesmo ritmo e nos mesmos pontos da tela.

## Solução

Um app de Windows que grava o que o usuário faz com o mouse e o teclado, salva cada gravação com um nome e a executa quando ele pedir, na velocidade e no número de ciclos escolhidos. Gravar e executar funcionam por atalho, mesmo com o app minimizado.

## Histórias de usuário

### Gravar
1. Como usuário, quero iniciar e parar a gravação com um atalho, para não precisar voltar ao app.
2. Como usuário, quero iniciar a gravação por um botão na tela, para não depender de lembrar o atalho.
3. Como usuário, quero que cliques de qualquer botão, scroll e teclas sejam gravados, para reproduzir a tarefa inteira.
4. Como usuário, quero que apertar e soltar sejam etapas separadas, para que segurar um botão e arrastar em linha reta funcionem.
5. Como usuário, quero que combinações de teclas e letras acentuadas sejam reproduzidas como digitei, para que textos em português saiam certos.
6. Como usuário, quero que cada etapa guarde o momento em que ocorreu, para manter o ritmo original.
7. Como usuário, quero que as pausas antes da primeira etapa e depois da última contem, para que os ciclos se repitam no mesmo ritmo.
8. Como usuário, quero que o atalho não entre na gravação, para que a execução não o dispare.
9. Como usuário, quero que o app minimize ao começar e volte ao terminar, para não cobrir o que vou clicar.
10. Como usuário, quero ouvir um som curto no início e no fim, para saber o que está acontecendo com o app minimizado.
11. Como usuário, quero ser avisado de que tudo que eu digitar, inclusive senhas, fica em texto legível, para evitar gravá-las.

### Salvar e gerenciar
12. Como usuário, quero dar um nome à gravação ao parar, para encontrá-la depois.
13. Como usuário, quero que um nome repetido ou inválido seja recusado com explicação, para não perder outra gravação.
14. Como usuário, quero confirmar antes de descartar uma gravação sem nome, para não perdê-la por engano.
15. Como usuário, quero cada gravação em um arquivo JSON dentro da pasta do sistema, para poder copiá-la ou lê-la fora do app.
16. Como usuário, quero ver as gravações salvas ao abrir o app, para escolher uma.
17. Como usuário, quero renomear uma gravação, para corrigir o nome.
18. Como usuário, quero confirmar antes de excluir uma gravação, para não apagá-la por engano.
19. Como usuário, quero que um arquivo danificado não impeça o app de abrir, para continuar usando as outras gravações.

### Executar
20. Como usuário, quero iniciar e parar a execução da gravação selecionada com um atalho, para usá-la sem abrir o app.
21. Como usuário, quero que a gravação recém-salva já fique selecionada, para executá-la em seguida.
22. Como usuário, quero que o botão de executar abra um popup de ajustes, para conferi-los antes de começar.
23. Como usuário, quero escolher a velocidade de 0,2× a 4×, para acelerar ou desacelerar.
24. Como usuário, quero escolher entre rodar até parar e um número de ciclos de 1 a 99, para controlar a repetição.
25. Como usuário, quero que cada gravação guarde os próprios ajustes, para não reconfigurar a cada troca.
26. Como usuário, quero o botão "Restaurar", para voltar os campos a 1× e rodar até parar.
27. Como usuário, quero que parar tenha efeito imediato e solte teclas e botões pressionados, para retomar o controle do computador.
28. Como usuário, quero que o app avise e não execute se a resolução da tela mudou, para não clicar no lugar errado.

### Personalizar
29. Como usuário, quero escolher a tecla ou combinação de cada atalho, para evitar conflito com outros programas.
30. Como usuário, quero que atalhos repetidos, já usados por outro programa ou que atrapalhem a digitação sejam recusados, para nunca ficar sem como parar uma execução.
31. Como usuário, quero escolher tema claro, escuro ou do sistema e uma cor de destaque, para adequar o visual.

## Decisões de implementação

- Python 3.14 no Windows, com a interface em pywebview (ADR-0001). Captura e reprodução de mouse e teclado com pynput.
- **Um módulo central, `App`**, oferece tudo que a interface pode pedir: listar, gravar, salvar, executar, parar, renomear, excluir e configurar. A interface só chama o `App`.
- O `App` recebe de fora o **dispositivo** (captura e envio de mouse e teclado, atalhos e resolução) e a pasta de dados. O dispositivo real fica em um módulo próprio e fino.
- O trajeto do cursor é gravado e reproduzido, porque alguns jogos ignoram o clique de um cursor que salta até o botão. Ele não conta como etapa na tela.
- Posições são coordenadas absolutas da tela, em pixels físicos.
- Teclas são gravadas pela tecla física, não pelo caractere, para preservar acentos e combinações.
- Teclas do próprio atalho não viram etapas. Isso inclui o soltar de `Ctrl` logo após iniciar e o apertar de `Ctrl` logo antes de parar.
- O atalho não chega ao programa em foco, e entradas geradas por uma execução não disparam atalhos.
- Gravar e executar são exclusivos: durante um, o atalho do outro é ignorado.
- Uma gravação sem etapas não é salva, e o app avisa.
- Abrir a janela do app durante uma gravação a termina, e o clique que a trouxe de volta não vira etapa. Sem isso, a execução repetiria os cliques feitos no próprio app.
- O nome da gravação é o nome do arquivo JSON, em `gravacoes/`. O arquivo contém resolução, duração total, ajustes (velocidade; ciclos, com nulo para "até parar") e a lista de etapas com tempo em segundos desde o início.
- Os ajustes padrão são velocidade 1× e rodar até parar. A velocidade varia em passos de 0,1 e divide todos os intervalos.
- O popup aparece ao executar pelo botão. O atalho começa direto, com os ajustes salvos.
- Os atalhos iniciais são `Ctrl+F9` para gravar e `F9` para executar. Letras, números e espaço só são aceitos com `Ctrl` ou `Alt`.
- Atalhos e tema ficam em um arquivo de configuração. Ele e `gravacoes/` ficam fora do git.
- O visual segue o `DESIGN.md`. O nome da gravação fica sempre visível no tile, porque identifica a peça; a informação secundária aparece no hover. As fontes são empacotadas com o app, para funcionar sem internet.

## Decisões de teste

- Um bom teste verifica o que o usuário observa: o arquivo salvo, o que foi enviado ao dispositivo, a resposta do app. Não verifica funções internas.
- **Um único ponto de teste: o `App`**, com um dispositivo falso e uma pasta temporária, em pytest.
- Os fluxos de tela são testados com Playwright no Edge já instalado. A página conversa com o mesmo `App` e o mesmo dispositivo falso.
- O dispositivo real não entra na suíte, porque moveria o mouse do usuário. Ele é conferido manualmente nos tickets que o alteram.
- Não há testes anteriores no repositório.

## Fora do escopo

- Editor de etapas (próxima versão).
- Cliques relativos a uma janela ou a uma imagem na tela.
- Exportar para outra pasta ou formato.
- Criptografia das gravações.
- Instalador, outros sistemas operacionais e jogos com anti-cheat.

## Observações

- O app não exige administrador, porque pode rodar em computadores de quem não tem esse acesso. Para gravar e clicar em programas abertos como administrador, quem usa precisa abrir o app assim também.

## Implantação (aprovada pelo usuário em 2026-12-03)

- A divisão em tickets, a classificação e o plano de testes estão aprovados. Não é preciso perguntar de novo.
- Os tickets são feitos um por vez, em ordem numérica, porque quase todos mexem na mesma tela. Trabalhar na branch `gravar-e-executar`, criada a partir de `main`.
- Ticket concluído recebe `Status: resolved`.
- Os tickets 02, 03 e 06 terminam com um teste real no PC do usuário, que move o cursor e digita por alguns segundos. Avisar o usuário antes de cada um.
- A skill `frontend-design` não estava instalada no planejamento. Nos tickets de design, o guia é o `DESIGN.md` com as imagens de `design-ref/`.
- O ticket 08 foi cancelado pelo usuário.
