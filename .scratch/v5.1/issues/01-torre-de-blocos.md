# 01: Torre de blocos

**What to build:** Ações, Laços e Fluxos ficam na torre iguais a Gravações, e Decisão vira um item direto. Spec: `.scratch/v5.1/spec.md`, histórias 42 e 43.

**Blocked by:** None (can start immediately)

**Status:** ready-for-agent

**Marca:** design

**Toca:** a torre no `editor.html`, `editor.css` e `editor_comandos.js`; a tela `editor-torre-decisoes` e o passo dela em `tests/capturas.py`; testes que passam pela categoria Decisões.
**Não toca:** Variáveis, os painéis dos blocos, o arquivo do fluxo.
**Testes do ticket:** `test_tela_editor.py`, `test_tela_editor_acoes.py`, `test_tela_editor_lacos.py`, `test_tela_editor_fluxo.py`, `test_tela_editor_decisao.py`

- [ ] Ações, Laços e Fluxos usam o mesmo estilo de campo de busca, botões e lista de Gravações; Variáveis continua como está.
- [ ] Com mais de 6 opções, 6 aparecem inteiras e o resto rola na vertical; numa janela baixa, a lista encolhe em vez de sair da tela.
- [ ] Abrir uma categoria põe o foco na busca, vazia; buscar ignora acentos e maiúsculas; Enter adiciona a primeira opção à vista.
- [ ] Busca sem resultado mostra um aviso; sem fluxos ou gravações, a busca some e fica o convite de hoje.
- [ ] Decisão fica no lugar da antiga aba, adiciona o bloco direto e abre o painel dele; a aba Decisões não existe mais.
- [ ] O estilo da lista e da busca é um só, sem uma cópia por categoria.
- [ ] Capturas novas da torre e das categorias, no escuro e no claro, passam pelo checklist do §5 do DESIGN.md.
