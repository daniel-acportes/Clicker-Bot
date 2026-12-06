/* fluxos */
let fluxos = []; // como o App os devolveu

async function carregarFluxos(antes) {
  const { fluxos: lidos, danificados, selecionado, particoes } = await api().listar_fluxos();
  fluxos = lidos;
  $("#vazio-fluxos").hidden = lidos.length > 0;
  montarTiles("fluxo", $("#lista-fluxos"), lidos.map(({ nome, gravacoes, icone, particao }) => ({
    nome, icone, particao,
    detalhes: `${gravacoes.length} ${gravacoes.length === 1 ? "gravação" : "gravações"}`,
    aoSelecionar: async () => {
      await api().selecionar_fluxo(nome);
      marcarSelecionada("#lista-fluxos", nome);
      marcarSelecionada("#lista", null);
    },
  })), particoes, antes);
  marcarSelecionada("#lista-fluxos", selecionado);
  return danificados;
}

/** O "+" e o "Editar": o editor abre numa janela própria; só um fica aberto, e o App traz o aberto para a frente. */
async function abrirEditor(nome = null) {
  const motivo = await api().abrir_editor(nome);
  if (motivo) avisar(motivo, true);
}

$("#novo-fluxo").onclick = () => abrirEditor();
