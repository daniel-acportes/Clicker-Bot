# Auditoria do repo — 2026-12-09

Feita na `main` em a726ae0, com a v4.2–v4.4 já juntas. Leia antes de adicionar algo novo ou consertar algo que já existe. Risque cada item quando ele for resolvido.

**O que o repo faz:** é um app de Windows (pywebview mais Python) que grava e repete cliques e teclas. Ele também monta fluxos com decisões, laços e variáveis, roda tudo em horários agendados e se atualiza pelas releases do GitHub. Considerei o uso real: uma pessoa num PC, com uma cópia do app aberta e uma execução por vez.

## Must fix

### ~~1. Uma queda de energia pode zerar uma gravação salva (`clicker_bot/app.py:122-133`)~~ (feito: issues/01)
- **O que é:** `escrever_json` salva todo arquivo do app (gravações, fluxos, agendamentos, config) num `.tmp` e depois o troca pelo arquivo de verdade.
- **Problema:** os dados não são forçados para o disco antes da troca. O NTFS (o sistema de arquivos do Windows) pode registrar a troca antes dos dados. Se a luz cair segundos depois de salvar, o arquivo volta do tamanho certo, mas cheio de bytes zero, e o app passa a dizer que a gravação está danificada.
- **Correção:** antes do `os.replace`, ainda dentro do `with`, acrescente `saida.flush(); os.fsync(saida.fileno())`. São duas linhas. O custo é de poucos ms por escrita. O ponto de parada é gravado a cada bloco, e com pausa 0 isso pesa um pouco. Se pesar, passe um `sincronizar=False` só nessa chamada.
- **Se não corrigir:** é raro, mas quando acontece a gravação se perde sem aviso. Só os agendamentos têm cópia e alerta para arquivo danificado.

## Should fix

### ~~2. "Iniciar com o Windows" mente depois que o Gerenciador de Tarefas desativa o app (`clicker_bot/__main__.py:65-77`)~~ (feito: issues/01)
- **O que é:** o item do menu da bandeja liga e desliga o valor `Clicker-Bot` em `...\CurrentVersion\Run`.
- **Problema:** quando o usuário desativa o app na aba "Inicializar" do Gerenciador de Tarefas, o Windows grava um "desativado" à parte, em `...\Explorer\StartupApproved\Run`. O valor em `Run` continua lá. O menu segue marcado e o app não abre com o Windows, e desmarcar e marcar de novo não resolve. Há um segundo caso: o valor foi apagado por fora com o menu já aberto. Aí `DeleteValue` lança `FileNotFoundError` dentro do callback do .NET.
- **Correção:** ao ligar, apague também o valor `Clicker-Bot` em `StartupApproved\Run`, dentro de `suppress(FileNotFoundError)`. Ao desligar, envolva o `DeleteValue` no mesmo `suppress`. São umas 4 linhas.
- **Se não corrigir:** quem já usou o Gerenciador de Tarefas acha que o app abre com o Windows, e ele não abre.

### ~~3. A classe `App` faz trabalho demais (`clicker_bot/app.py:1182-3568`)~~ (feito: gargalos/issues/02)
- **O que é:** uma classe só, com uns 2.400 linhas e cerca de 40 campos, cuida de gravar, executar, editar, importar e exportar, organizar partições e agendar.
- **Problema:** para mexer nos agendamentos é preciso entender campos e uma trava que a execução e o editor também usam. Exemplo: `_impedimento` lê `_marcando`, `_etapas`, `_execucao` e `_sem_nome`. Esse é o tipo de lugar onde um ajuste num canto quebra outro.
- **Correção:** mova a máquina de estados dos agendamentos (`_esperas`, `_motivos`, `_avisados`, `conferir_agendamentos`, `_avisar*`, `_tratar` e `_esquecer`, uns 230 linhas) para `agendamentos.py`, que já guarda as regras puras deles. A `App` passaria só o `_impedimento` e o `_iniciar`. Não é urgente: faça na próxima vez que mexer em agendamentos.
- **Se não corrigir:** cada mudança custa mais leitura, e a chance de efeito colateral cresce.

## Nice to have

### ~~4. Agendamento na hora pulada do horário de verão não roda e culpa o PC desligado (`clicker_bot/app.py:2946-2947`)~~ (documentado com `shortcut:`: gargalos/issues/02)
- **O que é:** as horas são locais e sem fuso (de propósito), e um atrasado só roda se o atraso for de até 10 minutos.
- **Problema:** num país com horário de verão (Portugal, por exemplo), um agendamento numa hora que não existe naquele dia só é visto quando o relógio já pulou além dela. O atraso passa de 10 minutos, e o aviso diz "o PC ou o app estava desligado". No Brasil, sem horário de verão desde 2019, nada disso acontece.
- **Correção:** basta documentar a limitação com um `shortcut:` em `agendamentos.JANELA`. Se aparecer usuário fora do Brasil, trate o pulo do relógio.
- **Se não corrigir:** uma vez por ano, um agendamento falha com a explicação errada.

### ~~5. Código repetido para trazer uma janela para a frente (`clicker_bot/__main__.py:89-97` e `207-212`)~~ (feito: issues/01)
- **O que é:** `abrir()` e o caso `"trazer"`/`"mostrar"` de `gerir_editor` fazem a mesma sequência: mostrar, restaurar com `SC_RESTORE` e chamar `SetForegroundWindow`.
- **Problema:** um conserto num dos dois (como o do WebView2 em branco) pode ficar fora do outro.
- **Correção:** faça `abrir(j=None)` usar `alca(j)` e só chamar `app.janela_voltou()` quando for a janela principal. Depois, `gerir_editor` chama `abrir(editor)`.
- **Se não corrigir:** pouco acontece. São só duas cópias.

---

**Verdict:** o código está saudável. É cuidadoso com erros, travas e validação, e tem testes para quase tudo que é arriscado. O que mais vale corrigir é o item 1 (duas linhas).

**Lean:** dá para tirar umas 5 linhas e nenhuma dependência.

**Not checked:** não li o JavaScript da interface (`editor.js`, `agendamentos.js`, `comum.js` e os outros), nem `dispositivo.py` além de entrada, resolução e hooks (o OCR e a busca de imagem ficaram de fora). Também não li as funções de validação dos blocos e variáveis (`app.py:206-1180`) linha a linha, nem os testes reais. Não rodei nada. Os números de linha são os de a726ae0 e podem ter mudado.
