# Valores próprios ficam no bloco do fluxo de fora

Na v4.2, um fluxo de fora pode dar valores próprios às variáveis editáveis de um fluxo de dentro. O bloco do fluxo de dentro guarda só esses valores, por nome da variável; o resto vem do fluxo de dentro, lido na hora de executar. Assim, quem não mudou um valor acompanha as mudanças do fluxo de dentro, e o fluxo de dentro nunca é copiado nem alterado.

## Considered Options

- Copiar o fluxo de dentro para dentro do de fora: uma mudança no fluxo de dentro não chegaria a quem o usa.
- Passar variáveis do fluxo de fora como valores (como parâmetros de função): exige conferir tipos na hora de executar; fica para depois.

## Consequences

Ao salvar o fluxo de dentro, os fluxos que o usam se atualizam: renomear a variável leva o valor próprio junto; apagá-la, torná-la não editável, trocar o tipo ou a regra, ou deixar o valor próprio inválido descarta esse valor, com aviso. Só o fluxo logo de fora ajusta: A não alcança as variáveis de C dentro de B.
