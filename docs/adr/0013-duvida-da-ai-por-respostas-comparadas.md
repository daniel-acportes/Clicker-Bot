---
status: accepted
---

# A dúvida da AI vem de comparar três respostas

Um modelo não sabe dizer com segurança se entendeu. O bloco AI faz a mesma pergunta três vezes e só segue por RESPONDEU se as três respostas forem iguais e nenhuma disser que faltam dados; senão, segue por EM DÚVIDA. Antes de cada resposta o modelo escreve o motivo em uma frase. A conferência vem ligada e pode ser desligada no bloco.

Teste de 2026-12-25 com o Qwen3.5 9B e 5 prints reais: sem raciocínio, nenhum print teve uma resposta errada dada como certa. Só com a resposta, 1 de 5 foi respondido; com o motivo antes, 3; com o motivo e um contexto melhor, 4.

## Considered Options

- Perguntar se ele entendeu: no teste, marcou "faltam dados" em prints que respondeu certo e não marcou numa carta vaga.
- Probabilidade da resposta, dada pelo motor: numa resposta só, com mínimo de 95%, foi bem no 9B (18 certas, 0 erradas, 2 dúvidas à toa) e mal no 4B, em que 2 respostas erradas passaram, com mais de 99%. Pedi-la deixou o motor bem mais lento.
- Embaralhar as opções a cada pergunta: criou mais dúvidas à toa nos dois modelos e não evitou nenhum erro.
- Exigir um trecho do texto que justifique a resposta, conferido pelo app: de 8 respostas erradas dos dois modelos, não barrou nenhuma. O modelo copia uma frase verdadeira e erra o raciocínio.

Medição de 2026-12-26 na RX 6600, sem raciocínio, com 26 questões (6 prints e 20 inventadas, 6 delas sem resposta possível) e uma rodada por questão. Com as três respostas iguais, o 9B deu 16 certas, 0 erradas e 4 dúvidas à toa; o 4B, 8, 1 e 11. As 6 sem resposta foram para a dúvida nos dois.

## Consequences

Detecta dúvida, não garante acerto. Com raciocínio, um print teve três respostas iguais e erradas, porque o modelo contou mal a posição da opção; por isso ele copia o texto dela e o app calcula a posição. E numa carta sem resposta possível e com um contexto mal escrito, as três respostas foram iguais e erradas. A qualidade do contexto pesa mais que a conferência, por isso o bloco tem o "Testar".
