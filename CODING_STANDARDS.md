# Regras do código que não estão escritas em outro lugar

Lido por quem revisa um ticket ou uma branch. Cada regra que uma revisão pegar e não estiver aqui entra nesta lista.

1. **Conferir tudo antes do primeiro clique ou tecla.** Uma execução confere o fluxo inteiro, inclusive os fluxos de dentro, antes de mandar qualquer clique ou tecla. Um problema descoberto no meio da execução chega depois que os blocos de fora já clicaram e digitaram.
2. **Seletor que só alcança o seu elemento.** O JS pega um elemento único pelo id (`#chave-das-fotos`), ou pela classe dentro do contêiner dele. Classes de visual são reaproveitadas em outras telas, e um `$(".classe")` solto passa a pegar o primeiro elemento da página com ela.
