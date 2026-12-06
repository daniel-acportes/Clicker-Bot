# Trocar a resolução do Windows para gravar e executar

As etapas guardam a posição do mouse em pixels absolutos, então uma gravação só acerta os cliques na mesma resolução em que foi feita. Para levar gravações a outro PC, o app troca temporariamente a resolução do Windows (sem gravar no registro, para o Windows desfazer se o app morrer) ao executar, e deixa escolher a resolução ao gravar, já que um monitor 21:9 não aceita o modo de um 16:9, mas o contrário costuma valer. Só com um monitor ligado; com vários, a gravação continua recusada se a área total mudou.

## Considered Options

- Escalar as coordenadas na proporção das telas: erra em quase todo app, cujos botões têm tamanho fixo ou ficam presos aos cantos.
- Procurar na tela a imagem do lugar clicado: aguenta janelas em outro lugar, mas é muito maior, mais lenta e falha quando a escala do Windows muda.

## Consequences

A escala do Windows, o zoom do navegador e a posição das janelas continuam precisando ser iguais; a escala passa a ser gravada só para avisar.
