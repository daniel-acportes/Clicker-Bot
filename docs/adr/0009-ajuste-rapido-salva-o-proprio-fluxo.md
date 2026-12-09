# O ajuste rápido salva o próprio fluxo

Na v4.4, a engrenagem de um fluxo ganha o "Ajuste rápido": um popup que muda os valores das variáveis, condições e laços editáveis do fluxo sem abrir o editor. O popup muda o próprio fluxo e salva pelo mesmo caminho do editor, com as mesmas validações, a limpeza das imagens de referência e a atualização dos fluxos que o usam.

## Considered Options

- Valores só para a próxima execução: exigiria um terceiro lugar para valores, além do fluxo e do valor próprio (ADR 0007), e eles sumiriam sem o usuário perceber.
- Mostrar todas as variáveis, condições e laços: condições e laços comuns não têm nome (ADR 0008), e o popup precisa de um cabeçalho por item.

## Consequences

Só o que está marcado como editável aparece; o nome do editável é o cabeçalho e a pílula da trilha. Marcar uma área pelo popup esconde a janela principal, como o editor se esconde, e só vale com o editor fechado, porque as imagens novas esperam o salvar na mesma pasta de rascunho do editor.
