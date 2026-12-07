# Condições e laços editáveis são achados pelo nome

Na v4.3, um fluxo de fora pode trocar a área e a imagem de uma condição de imagem, e o número de um laço, do fluxo de dentro, do mesmo jeito que ajusta as variáveis editáveis (ADR 0007): o bloco do fluxo de fora guarda só os valores próprios. Os blocos não têm identidade guardada no arquivo, então cada condição ou laço editável ganha um nome, único entre os editáveis do fluxo, e o valor próprio fica guardado por esse nome.

## Considered Options

- Um id escondido gravado em cada bloco: não dá ao fluxo de fora nada para mostrar ao usuário e não sobrevive a apagar e recriar o bloco.
- Aceitar `{variável}` no limite do laço: serve para números, mas não para área nem imagem, e deixaria dois mecanismos.

## Consequences

Valem as regras da ADR 0007: renomear leva o valor próprio junto; apagar, deixar de ser editável, trocar a condição entre "igual" e "contém" ou o limite entre voltas, segundos e para sempre descarta o valor, com aviso. Só o fluxo logo de fora ajusta.
