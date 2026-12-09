/* marcar na tela: o App esconde o editor e abre o print; a página busca o resultado a cada 100 ms, como na escolha de teclas */
let buscaDaMarcacao = null;

function mostrarPonto(b) {
  $("#ponto-clique").textContent = b.x === null || b.x === undefined ? "Nenhum ponto marcado" : `X ${b.x} · Y ${b.y}`;
}

function mostrarClicarEm(b) {
  for (const r of painel.querySelectorAll("[name=procurar]")) r.checked = r.value === b.modo;
  for (const r of painel.querySelectorAll("[name=onde-clicar]")) r.checked = r.value === b.onde;
  $("#clicar-texto").hidden = b.modo !== "texto";
  $("#clicar-imagem").hidden = b.modo !== "imagem";
  $("#area-de-procura").hidden = b.modo === "texto" && b.onde !== "area";
  $("#texto-clicar").value = b.texto ?? "";
  $("#area-clicar").textContent = b.x === null || b.x === undefined ? "Nenhuma área marcada" : `X ${b.x} · Y ${b.y} · ${b.largura}×${b.altura}`;
  $("#tirar-print-clicar .rotulo-marcar").textContent = b.referencia ? "Tirar outro print" : "Tirar o print do elemento";
  const miniatura = $("#miniatura-clicar");
  miniatura.hidden = true;
  if (b.referencia) api().imagem_da_referencia(b.referencia).then((url) => { if (url && selecionado === b.id && b.referencia) { miniatura.src = url; miniatura.hidden = false; } });
  $("#semelhanca-clicar").value = b.semelhanca ?? "";
  $("#prazo-clicar").value = b.prazo ?? "";
}

for (const r of painel.querySelectorAll("[name=procurar]")) r.onchange = () => {
  const b = bloco(selecionado);
  if (b?.tipo !== "clicar_em" || b.modo === r.value) return;
  const { id, botao, duplo, prazo } = b;
  for (const k of Object.keys(b)) delete b[k];
  Object.assign(b, r.value === "texto" ? { tipo: "clicar_em", modo: "texto", texto: null, onde: "tela" } : ACOES.clicar_em.novo(), { id, botao, duplo, prazo });
  atualizarCartao(cartaoDe(id), b);
  mostrarClicarEm(b);
};
for (const r of painel.querySelectorAll("[name=onde-clicar]")) r.onchange = () => {
  const b = bloco(selecionado);
  if (b?.tipo !== "clicar_em" || b.onde === r.value) return;
  b.onde = r.value;
  if (b.onde === "area") Object.assign(b, { x: null, y: null, largura: null, altura: null });
  else delete b.x, delete b.y, delete b.largura, delete b.altura;
  atualizarCartao(cartaoDe(b.id), b);
  mostrarClicarEm(b);
};
$("#texto-clicar").oninput = () => ajustar({ texto: $("#texto-clicar").value.trim() === "" ? null : $("#texto-clicar").value });
$("#marcar-area-clicar").onclick = () => marcarNaTela(false, (marcado) => {
  const alvo = bloco(selecionado);
  if (alvo?.tipo !== "clicar_em") return;
  if (!marcado.area) return avisar("Arraste para marcar uma área.", true);
  [alvo.x, alvo.y, alvo.largura, alvo.altura] = marcado.area;
  atualizarCartao(cartaoDe(alvo.id), alvo);
  mostrarClicarEm(alvo);
});
$("#tirar-print-clicar").onclick = () => marcarNaTela(false, (marcado) => {
  const alvo = bloco(selecionado);
  if (alvo?.tipo !== "clicar_em") return;
  alvo.referencia = marcado.referencia;
  atualizarCartao(cartaoDe(alvo.id), alvo);
  mostrarClicarEm(alvo);
}, true);
$("#semelhanca-clicar").oninput = () => {
  const n = $("#semelhanca-clicar").value === "" ? NaN : Number($("#semelhanca-clicar").value);
  if (Number.isInteger(n) && dentro($("#semelhanca-clicar"), n)) ajustar({ semelhanca: n });
};
$("#prazo-clicar").oninput = () => {
  const n = Math.round(Number($("#prazo-clicar").value) * 10) / 10;
  if ($("#prazo-clicar").value !== "" && dentro($("#prazo-clicar"), n)) ajustar({ prazo: n });
};
for (const campo of [$("#semelhanca-clicar"), $("#prazo-clicar")]) campo.onblur = () => { campo.value = bloco(selecionado)?.[campo.id === "prazo-clicar" ? "prazo" : "semelhanca"] ?? ""; };

/** Abre a janela de marcar e, quando o usuário marca, chama `aoMarcar` com o resultado. `cor`: pede também a cor do pixel (só de um ponto).
 * `referencia`: só vale uma área, e o App tira o print dela (o nome vem em `referencia`). */
async function marcarNaTela(cor, aoMarcar, referencia = false, resolucao = undefined) {
  if (buscaDaMarcacao !== null) return;
  const motivo = await api().iniciar_marcacao(resolucao ?? estado.resolucao, cor, referencia);
  if (motivo) return avisar(motivo, true);
  buscaDaMarcacao = setInterval(async () => {
    const marcado = await api().marcacao();
    if (!marcado) return;
    clearInterval(buscaDaMarcacao);
    buscaDaMarcacao = null;
    if (marcado.cancelada) return marcado.motivo && avisar(marcado.motivo, true);
    if (resolucao === undefined) estado.resolucao ??= marcado.resolucao; // o primeiro ponto define a resolução do fluxo; a área própria é do fluxo de dentro
    aoMarcar(marcado);
  }, 100);
}

$("#marcar-na-tela").onclick = () => {
  const b = bloco(selecionado);
  if (b) marcarNaTela(false, (marcado) => {
    const [x, y] = marcado.ponto ?? [marcado.area[0] + Math.floor(marcado.area[2] / 2), marcado.area[1] + Math.floor(marcado.area[3] / 2)];
    const alvo = bloco(b.id);
    if (!alvo) return;
    Object.assign(alvo, { x, y });
    atualizarCartao(cartaoDe(alvo.id), alvo);
    if (selecionado === alvo.id) mostrarPonto(alvo);
  });
};

/* a combinação de teclas: o App espera o aperto e a página o busca a cada 100 ms; Esc cancela */
let buscaDeTeclas = null;
const botaoTeclas = $("#escolher-teclas");

function mostrarTeclas(b) {
  botaoTeclas.toggleAttribute("data-escolhendo", buscaDeTeclas !== null);
  botaoTeclas.querySelector(".teclas-atuais").textContent = buscaDeTeclas !== null ? "Aperte as teclas…" : b.atalho?.nome ?? "Escolher teclas";
}

function cancelarEscolhaDeTeclas() {
  if (buscaDeTeclas === null) return false;
  clearInterval(buscaDeTeclas);
  buscaDeTeclas = null;
  api().cancelar_escolha();
  return true;
}

botaoTeclas.onclick = async () => {
  const b = bloco(selecionado);
  if (!b || cancelarEscolhaDeTeclas()) return b && mostrarTeclas(b);
  const motivo = await api().escolher_teclas();
  if (motivo) return avisar(motivo, true);
  const alvo = b.id;
  buscaDeTeclas = setInterval(async () => {
    const atalho = await api().teclas_escolhidas();
    if (!atalho || buscaDeTeclas === null) return;
    clearInterval(buscaDeTeclas);
    buscaDeTeclas = null;
    const escolhido = bloco(alvo);
    if (escolhido) Object.assign(escolhido, { atalho });
    if (escolhido) atualizarCartao(cartaoDe(alvo), escolhido);
    if (selecionado === alvo) mostrarTeclas(escolhido);
  }, 100);
  mostrarTeclas(b);
};
