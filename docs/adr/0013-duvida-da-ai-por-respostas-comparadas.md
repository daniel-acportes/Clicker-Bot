---
status: accepted (provisório: o usuário quer rever a forma de detectar a dúvida)
---

# A dúvida da AI vem de comparar três respostas

Um modelo não sabe dizer com segurança se entendeu. O bloco AI faz a mesma pergunta três vezes e só segue por RESPONDEU se as três respostas forem iguais e nenhuma disser que faltam dados; senão, segue por EM DÚVIDA. Antes de cada resposta o modelo escreve o motivo em uma frase. A conferência vem ligada e pode ser desligada no bloco.

Teste de 2026-12-25 com o Qwen3.5 9B e 5 prints reais: sem raciocínio, nenhum print teve uma resposta errada dada como certa. Só com a resposta, 1 de 5 foi respondido; com o motivo antes, 3; com o motivo e um contexto melhor, 4.

## Considered Options

- Perguntar se ele entendeu: no teste, marcou "faltam dados" em prints que respondeu certo e não marcou numa carta vaga.
- Probabilidade de cada palavra da resposta: não foi testada; estudos a mostram mal calibrada nesses modelos.

## Consequences

Detecta dúvida, não garante acerto. Com raciocínio, um print teve três respostas iguais e erradas, porque o modelo contou mal a posição da opção; por isso ele copia o texto dela e o app calcula a posição. E numa carta sem resposta possível e com um contexto mal escrito, as três respostas foram iguais e erradas. A qualidade do contexto pesa mais que a conferência, por isso o bloco tem o "Testar".
