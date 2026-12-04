# Versão 3: agendamentos, histórico, organização e instalação

Status: ready-for-agent

## Problema

O usuário precisa estar no PC para iniciar cada gravação ou fluxo, e o app para de funcionar quando a janela fecha. Quando algo dá errado, ele não tem como ver o que aconteceu na tela. Com muitas gravações e fluxos, todos com o mesmo ícone, fica difícil achar o que procura. E o app só abre com Python, pelo código-fonte, o que impede levá-lo a outros PCs.

## Solução

O app vira um programa instalado, que fica perto do relógio do Windows e executa gravações e fluxos no horário marcado, com avisos antes. Cada execução fica no histórico com fotos da tela, que também passam como vídeo. Gravações e fluxos ganham ícone e partição. Uma versão nova é instalada por um botão no próprio app.

## Histórias de usuário

### Segundo plano
1. Como usuário, quero que fechar a janela mantenha o app funcionando perto do relógio, para os agendamentos rodarem.
2. Como usuário, quero reabrir a janela ou sair de vez pelo ícone, para controlar o app.
3. Como usuário, quero que abrir o app de novo mostre a janela que já existe, para não ter duas cópias disputando os atalhos.

### Instalar e atualizar
4. Como usuário, quero instalar o app em um PC sem Python, para usá-lo em outros computadores.
5. Como usuário, quero que ele inicie com o Windows, escondido, e poder desligar isso.
6. Como usuário, quero ver um botão quando houver versão nova e atualizar por ele, sem perder dados.

### Agendar
7. Como usuário, quero agendar uma gravação ou um fluxo em dias da semana ou em uma data até um ano à frente, para não precisar iniciá-los.
8. Como usuário, quero uma tela parecida com a do despertador do celular, para usá-la sem aprender nada novo.
9. Como usuário, quero escolher quantas vezes o agendamento repete, para ele terminar sozinho.
10. Como usuário, quero desligar um agendamento só por hoje, ou só na próxima vez, para ele voltar sozinho.
11. Como usuário, quero ser avisado com a antecedência que escolhi e de novo a 30 segundos do início, para não ser pego de surpresa.
12. Como usuário, quero cancelar a próxima execução a partir do aviso, para continuar usando o PC.
13. Como usuário, quero saber quando um agendamento não rodou e por quê.

### Ver o que aconteceu
14. Como usuário, quero ver as execuções passadas com data e resultado, para achar a que deu errado.
15. Como usuário, quero percorrer as fotos de uma execução ou assisti-las como vídeo, em várias velocidades, para descobrir onde foi o erro.
16. Como usuário, quero que as fotos nunca passem de um limite de espaço, para não encher o disco.
17. Como usuário, quero desligar as fotos e apagar o histórico, porque elas mostram tudo que estava na tela.

### Organizar
18. Como usuário, quero editar nome, ícone e partição em uma só janela.
19. Como usuário, quero procurar um ícone pelo nome, em português ou inglês.
20. Como usuário, quero partições próprias para gravações e outras para fluxos, para achar cada coisa pelo que quero fazer.
21. Como usuário, quero que partições vazias fiquem minimizadas no fim da tela, para reutilizá-las.
22. Como usuário, quero pesquisar por nome e filtrar por partição ao montar um fluxo.

## Decisões de implementação

### Segundo plano
- O × esconde a janela. "Sair", no ícone, fecha o app com os cuidados de hoje: parar a execução e não perder uma gravação sem nome.
- O ícone e as notificações usam o Windows Forms, que o pywebview já carrega. Nenhuma dependência nova.
- Os atalhos continuam valendo com a janela escondida.
- Com a janela escondida, uma execução não a traz de volta. Terminar uma gravação traz, para dar o nome.

### Instalar e atualizar
- PyInstaller em pasta e Inno Setup, por usuário, sem senha de administrador (ADR 0002).
- O app instalado guarda os dados na pasta de dados do usuário no Windows, fora da pasta do programa. Pelo código-fonte, continua usando a raiz do repositório.
- As versões são publicadas como releases do GitHub, só quando o usuário manda. Um script monta e publica.
- O app consulta a última release ao abrir e uma vez por dia. Sem internet, não avisa nada.
- "Atualizar" baixa o instalador, confere o hash informado pelo GitHub, instala em silêncio e reabre o app. Não atualiza durante uma gravação, uma execução ou com gravação sem nome.

### Agendamentos
- Ficam em um só arquivo JSON, fora do git. Cada um tem: horário; dias da semana ou data; gravação ou fluxo; repetições de 1 a 99 (inicialmente 1); antecedência do aviso de 0 a 60 minutos (inicialmente 5); ligado; ocorrência a não rodar.
- A gravação usa a velocidade salva nela. As repetições do agendamento valem no lugar dos ciclos dela ou da repetição do fluxo.
- Um fluxo com item "até avançar" é recusado ao agendar e, se mudar depois, na hora de rodar.
- Se o PC estiver desligado, suspenso ou bloqueado, ou o app estiver gravando ou executando, o agendamento espera até 10 minutos. Depois disso é cancelado com aviso. Dois no mesmo horário rodam em sequência, pela mesma regra.
- Um agendamento atrasado avisa e espera 30 segundos antes de assumir o mouse, a menos que o aviso esteja desligado.
- O aviso de 30 segundos é em maiúsculas. Antecedência 0 desliga os dois avisos.
- Ao rodar, a janela do app sai da frente e não volta. No fim, só há notificação se algo deu errado.
- Renomear o que está agendado atualiza o agendamento. Excluir pede confirmação, lista os agendamentos e os exclui junto.
- O de data única fica desligado depois de rodar.

### Histórico
- Uma foto por segundo e uma a cada clique, em JPEG e na metade da resolução. No máximo 5 fotos por segundo: cliques mais rápidos são marcados na foto mais próxima.
- Fotografar nunca atrasa a execução.
- Limite de 1 GB e das 200 execuções mais recentes. As mais antigas saem primeiro. Se uma só execução passar do limite, saem as fotos mais antigas dela.
- O vídeo é a troca das fotos na tela, sem arquivo de vídeo.
- Tudo fica no PC, fora do git.

### Organização
- Ícones e partições ficam em um só arquivo, separado das gravações e dos fluxos: renomear uma partição é uma única escrita, e regravar não mexe neles.
- O menu de cada item tem "Excluir" em cima e "Editar" embaixo. Regravar fica dentro de "Editar gravação".
- Ícones só do Material Symbols, que já está no app.
- A seção de cada partição segue o `design-ref/01`, com a trilha no topo quando houver partições. Itens sem partição vêm primeiro.
- Uma partição é criada ao digitar o nome em "Editar" e renomeada pelo título da seção. Vazia, fica minimizada no fim e pode ser excluída.

## Decisões de teste

- Os pontos de teste são os mesmos: o `App` com dispositivo falso e pasta temporária, e a tela com Playwright sobre o mesmo `App`. A hora, a tela de bloqueio e a foto entram pelo dispositivo, como os atalhos.
- Um bom teste verifica o que o usuário observa: o que foi enviado ao dispositivo, o arquivo salvo, o que aparece na tela.
- Ícone perto do relógio, notificações, foto real e instalador ficam fora da suíte e terminam com um teste real, avisado antes.

## Fora do escopo

- Condicionais em fluxos, que ficam para a v4.
- Logotipos de marcas como ícone.
- Acordar o PC ou desbloquear a tela para rodar um agendamento.
- Assinatura digital do .exe.
- Levar gravações para uma tela de outra resolução.

## Observações

- Verificado em 2026-12-04, em pasta temporária: PyInstaller 6.22.3 com Python 3.14 empacota o app (27 MB), as bibliotecas carregam dentro do .exe e o Defender não acusa a pasta. O app completo ainda não foi aberto como .exe.
- Tamanho medido de uma foto de página com texto em 1280×540: 108 KB. 1 GB guarda cerca de 2,5 horas.
- Trabalhar na branch `v3`, um ticket por vez, porque quase todos mexem na mesma tela.
- O repositório no GitHub é público.

## Implantação

- A divisão em tickets, a classificação e a ordem (01 a 11) foram aprovadas pelo usuário em 2026-12-04, junto com a ordem de começar. Não é preciso perguntar de novo.
- O usuário sabe que, com o app sempre aberto, o F9 deixa de funcionar nos outros programas, e aprovou manter os atalhos valendo.
- Obrigações do usuário: deixar o PC livre nos testes reais dos tickets 01, 02, 07, 09 e 10, avisado antes de cada um; mandar publicar a primeira versão, o que só bloqueia o teste real do ticket 03.
