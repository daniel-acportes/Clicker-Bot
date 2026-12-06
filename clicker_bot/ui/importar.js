/* importar: abre um .clicker; nomes que já existem pedem um sim ou não só */
const modalSubstituirImportacao = $("#substituir-importacao");

/** Lista os `conflitos` ({ tipo, nome }) e devolve se o usuário aceitou substituí-los. */
async function perguntarImportacao(conflitos) {
  modalSubstituirImportacao.querySelector(".conflitos").replaceChildren(...conflitos.map(({ tipo, nome }) => {
    const item = document.createElement("li");
    item.textContent = `${tipo === "fluxo" ? "Fluxo" : "Gravação"}: ${nome}`;
    return item;
  }));
  return await abrir(modalSubstituirImportacao) === "ok";
}

async function importar() {
  let resposta = await api().importar();
  if (resposta.conflitos) {
    if (await perguntarImportacao(resposta.conflitos)) resposta = await api().confirmar_importacao();
    else return api().cancelar_importacao();
  }
  if (resposta.erro) return avisar(resposta.erro, true);
  if (!resposta.importado) return; // o usuário cancelou a janela de abrir
  const { particao, gravacoes, fluxos } = resposta.importado;
  await Promise.all([carregar(), carregarFluxos(), carregarAgendamentos()]);
  const partes = [gravacoes && `${gravacoes} ${gravacoes === 1 ? "gravação" : "gravações"}`, fluxos && `${fluxos} ${fluxos === 1 ? "fluxo" : "fluxos"}`];
  avisar(`Importado na partição ${particao}: ${partes.filter(Boolean).join(" e ")}.`);
}

$("#abrir-importar").onclick = importar;
$("#substituir-importacao form").onsubmit = (evento) => {
  evento.preventDefault();
  modalSubstituirImportacao.close("ok");
};
