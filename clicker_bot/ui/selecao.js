/* a Seleção das abas de gravações e fluxos: arrastar com o botão direito desenha a caixa; os itens que ela toca, em qualquer partição, entram.
   Ctrl soma (com a caixa ou com o clique); Esc, um clique fora, o × da barra ou trocar de aba limpam. Uma lista de cada vez. */
const caixaSelecao = $("#caixa-selecao"), barraSelecao = $("#barra-selecao");
const LISTA_DO_TIPO = { gravacao: "#lista", fluxo: "#lista-fluxos" };
let selecao = { tipo: null, nomes: new Set() };
let caixa = null; // { tipo, base, nomes, x0, y0, x, y, rolagem0, ativo, quadro }
let ignorarMenu = false; // o menu de contexto que chega depois de soltar a caixa não abre

const tipoDaAba = () => ({ gravacoes: "gravacao", fluxos: "fluxo" })[abaAtual];
const itensDaLista = (tipo) => [...document.querySelectorAll(`${LISTA_DO_TIPO[tipo]} .gravacao`)];

function pintar(tipo, nomes) {
  for (const t of Object.keys(LISTA_DO_TIPO)) {
    for (const item of itensDaLista(t)) item.classList.toggle("marcado", t === tipo && nomes.has(item.dataset.nome));
  }
}

/** Depois de remontar uma lista: quem sumiu sai da Seleção. */
function marcarItens() {
  const existem = new Set(selecao.tipo ? itensDaLista(selecao.tipo).map(porNome) : []);
  selecao.nomes = new Set([...selecao.nomes].filter((n) => existem.has(n)));
  pintar(selecao.tipo, selecao.nomes);
  const n = selecao.nomes.size;
  barraSelecao.classList.toggle("visivel", n > 0);
  barraSelecao.inert = !n;
  if (n) barraSelecao.querySelector(".contagem").textContent = `${n} ${n === 1 ? "selecionado" : "selecionados"}`;
}

function definirSelecao(tipo, nomes) {
  selecao = { tipo, nomes };
  marcarItens();
}

const limparSelecao = () => definirSelecao(null, new Set());

/** Os nomes da Seleção na ordem atual da lista. */
const nomesSelecionados = () => (selecao.tipo ? itensDaLista(selecao.tipo).map(porNome).filter((n) => selecao.nomes.has(n)) : []);

function alternarNaSelecao(item) {
  const tipo = item.dataset.tipo, nomes = new Set(selecao.tipo === tipo ? selecao.nomes : []);
  if (!nomes.delete(item.dataset.nome)) nomes.add(item.dataset.nome);
  definirSelecao(tipo, nomes);
}

function excluirSelecao() {
  const nomes = nomesSelecionados();
  if (nomes.length) excluir(nomes, selecao.tipo);
}

barraSelecao.querySelector(".excluir-selecao").onclick = excluirSelecao;
barraSelecao.querySelector(".fechar").onclick = limparSelecao;

document.addEventListener("pointerdown", (evento) => {
  ignorarMenu = false;
  if (evento.button === 0) {
    const dentro = evento.target.closest(".marcado, #barra-selecao, dialog, #menu, #aviso") || evento.ctrlKey && evento.target.closest(".gravacao");
    if (selecao.nomes.size && !dentro) limparSelecao();
    return;
  }
  const tipo = tipoDaAba();
  if (evento.button !== 2 || caixa || arrasto || !tipo || !evento.target.closest("main") || document.querySelector("dialog[open]")) return;
  const base = evento.ctrlKey && selecao.tipo === tipo ? new Set(selecao.nomes) : new Set();
  caixa = { tipo, base, nomes: base, x0: evento.clientX, y0: evento.clientY, x: evento.clientX, y: evento.clientY, rolagem0: scrollY, ativo: false };
  document.addEventListener("pointermove", moverCaixa);
  document.addEventListener("pointerup", soltarCaixa);
  document.addEventListener("pointercancel", soltarCaixa);
}, true);

document.addEventListener("contextmenu", (evento) => {
  if (!ignorarMenu && !caixa?.ativo) return;
  ignorarMenu = false;
  evento.preventDefault();
  evento.stopPropagation();
}, true);

function moverCaixa(evento) {
  caixa.x = evento.clientX;
  caixa.y = evento.clientY;
  if (!caixa.ativo) {
    if (Math.hypot(caixa.x - caixa.x0, caixa.y - caixa.y0) <= 10) return;
    caixa.ativo = true;
    fecharMenu();
    caixaSelecao.classList.add("visivel");
    caixa.quadro = requestAnimationFrame(() => rolarNasBordas(caixa, atualizarCaixa));
  }
  atualizarCaixa();
}

function atualizarCaixa() {
  const c = caixa, ay = c.y0 + c.rolagem0 - scrollY; // o começo fica preso à página quando ela rola
  const esq = Math.min(c.x0, c.x), dir = Math.max(c.x0, c.x), topo = Math.min(ay, c.y), baixo = Math.max(ay, c.y);
  Object.assign(caixaSelecao.style, { left: `${esq}px`, top: `${topo}px`, width: `${dir - esq}px`, height: `${baixo - topo}px` });
  c.nomes = new Set(c.base);
  for (const item of itensDaLista(c.tipo)) {
    const k = item.querySelector(".tile").getBoundingClientRect();
    if (k.right >= esq && k.left <= dir && k.bottom >= topo && k.top <= baixo) c.nomes.add(item.dataset.nome);
  }
  pintar(c.tipo, c.nomes);
}

function soltarCaixa(evento, cancelar = false) {
  const c = caixa;
  caixa = null;
  document.removeEventListener("pointermove", moverCaixa);
  document.removeEventListener("pointerup", soltarCaixa);
  document.removeEventListener("pointercancel", soltarCaixa);
  if (!c.ativo) return;
  cancelAnimationFrame(c.quadro);
  caixaSelecao.classList.remove("visivel");
  ignorarMenu = !cancelar;
  if (cancelar || evento?.type === "pointercancel") return marcarItens();
  definirSelecao(c.tipo, c.nomes);
}

document.addEventListener("keydown", (evento) => {
  if (evento.key === "Escape" && caixa?.ativo) {
    evento.preventDefault();
    evento.stopPropagation();
    return soltarCaixa(null, true);
  }
  if (evento.defaultPrevented || !selecao.nomes.size || document.querySelector("dialog[open]") || itemDoMenu || arrasto?.ativo) return;
  if (evento.key === "Escape") limparSelecao();
  else if (evento.key === "Delete" && !evento.target.closest("input, textarea, select, [contenteditable]")) {
    evento.preventDefault();
    excluirSelecao();
  }
}, true);
