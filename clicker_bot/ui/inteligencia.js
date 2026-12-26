/* a aba Inteligência artificial: o estado do transcritor, o download e o apagar */
const painelModelo = document.getElementById("aba-ia").querySelector(".painel-modelo"), modalApagarTranscritor = $("#apagar-transcritor");
const NOMES_DO_ESTADO = { nao_baixado: "Não baixado", baixando: "Baixando", pronto: "Pronto", erro: "Com erro" };
let transcritor = null;
const tamanhoEmDisco = (bytes) => (bytes >= 1e9 ? `${(bytes / 1e9).toFixed(1).replace(".", ",")} GB` : `${Math.max(1, Math.round(bytes / 1e6))} MB`);

function mostrarModelos(d) {
  transcritor = d;
  const { estado, progresso, tamanho, ocupa, erro } = d, q = (s) => painelModelo.querySelector(s);
  q(".estado").textContent = estado === "baixando" ? `Baixando ${progresso}%` : NOMES_DO_ESTADO[estado];
  q(".tamanho").textContent = estado === "pronto" ? `Ocupa ${tamanhoEmDisco(ocupa)} no disco.` : `Download de ${tamanhoEmDisco(tamanho)} (motor e transcritor).`;
  q("progress").hidden = estado !== "baixando";
  q("progress").value = progresso;
  q(".erro").hidden = !erro || estado !== "erro";
  q(".erro").textContent = erro;
  q(".baixar-modelo").hidden = estado === "baixando" || estado === "pronto";
  q(".cancelar-download").hidden = estado !== "baixando";
  q(".apagar-modelo").hidden = estado === "baixando" || !ocupa; // também o que ficou de um download pela metade
}

async function carregarModelos() {
  mostrarModelos(await api().inteligencia_artificial());
}

painelModelo.querySelector(".baixar-modelo").onclick = async () => {
  const motivo = await api().baixar_transcritor();
  if (motivo) avisar(motivo, true);
};
painelModelo.querySelector(".cancelar-download").onclick = () => api().cancelar_download();
painelModelo.querySelector(".apagar-modelo").onclick = async () => {
  const liberado = tamanhoEmDisco(transcritor.ocupa);
  modalApagarTranscritor.querySelector(".liberado").textContent = liberado;
  if (await abrir(modalApagarTranscritor) !== "ok") return;
  const motivo = await api().apagar_transcritor();
  avisar(motivo ?? `Transcritor apagado: ${liberado} liberados.`, Boolean(motivo));
  carregarModelos();
};
modalApagarTranscritor.querySelector("form").onsubmit = (evento) => { evento.preventDefault(); modalApagarTranscritor.close("ok"); };
