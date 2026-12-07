# Procurar uma imagem dentro de uma área com numpy

A v4.1 procura um print de referência em qualquer lugar de uma área marcada: na ação "Clicar em" uma imagem e no modo "existe na área" da condição de imagem. A busca usa numpy, a primeira biblioteca de cálculo do app. Isso substitui a parte do ADR 0005 que deixava a comparação restrita a uma área fixa "até isso fazer falta".

## Considered Options

- Python puro, como a comparação de área fixa: para cada posição da área, compara todos os pixels da referência. Numa área do tamanho da tela, leva de segundos a minutos.
- OpenCV (matchTemplate): mais rápido e mais robusto, mas aumenta o instalador em 30 a 40 MB, e o app não precisa de nada além dessa busca.

## Consequences

O instalador cresce cerca de 10 MB. A busca é exata em escala: uma referência tirada com outro zoom ou outra escala do Windows não é achada.
