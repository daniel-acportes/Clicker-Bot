# Clicker-Bot

Grava o que o usuário faz com o mouse e o teclado e reproduz depois.

## Language

**Gravação**:
Uma sequência de etapas salva com um nome.
_Avoid_: Macro, procedimento, script

**Etapa**:
Uma interação de mouse ou teclado dentro de uma gravação, com o momento em que ocorreu e, no mouse, a posição na tela.
_Avoid_: Ação, evento, passo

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
Uma sequência ordenada de gravações já salvas, executadas uma após a outra.

**Avançar**:
Encerrar a gravação atual de um fluxo e seguir para a próxima.
_Avoid_: Pular

**Ponto de parada**:
A gravação e a repetição em que um fluxo interrompido parou, de onde ele pode continuar na próxima execução manual.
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
