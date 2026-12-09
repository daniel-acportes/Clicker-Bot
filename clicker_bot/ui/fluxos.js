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

/* a pausa ao fim de cada bloco */
const campoDaPausa = $(".painel-pausa input");
let pausaSalva = null;

function mostrarPausa(segundos) {
  pausaSalva = segundos;
  campoDaPausa.value = segundos;
}

campoDaPausa.onchange = async () => {
  const motivo = campoDaPausa.value === "" ? "A pausa vai de 0 a 60 segundos." : await api().salvar_pausa(campoDaPausa.valueAsNumber);
  if (motivo) {
    campoDaPausa.value = pausaSalva;
    avisar(motivo, true);
  } else mostrarPausa(await api().pausa()); // o App arredonda
};
