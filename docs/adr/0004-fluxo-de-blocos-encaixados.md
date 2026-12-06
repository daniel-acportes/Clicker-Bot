# Fluxo de blocos encaixados, não de setas livres

O fluxo da v4.0 tem decisões e laços, e o editor parece um quadro do Figma (vista infinita, arrastar e zoom). Mesmo assim, os blocos ficam encaixados numa árvore: uma fila de blocos em que a decisão abre dois ramos (ENTÃO e SENÃO) que voltam a se juntar, e o laço envolve os blocos que repete. O app desenha as setas; arrastar só muda o lugar do bloco na fila ou o ramo em que ele está. O arquivo do fluxo guarda essa árvore, não um grafo.

## Considered Options

- Setas livres, cada bloco onde for solto (como no FigJam): permite fluxos sem fim, blocos que nunca rodam e saltos para trás que não são laços, e exige validar e desenhar um grafo qualquer.

## Consequences

Todo fluxo montado é válido por construção, e os fluxos antigos viram uma fila de blocos de gravação. Não há "ir para" nem dois ramos que se juntam fora de ordem; um laço é a única forma de voltar.
