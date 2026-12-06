/* marcar na tela: o print congelado em tela cheia. Clique devolve um ponto; arrastar, uma área; Esc cancela. Os números saem em pixels da tela. */
const $ = (seletor) => document.querySelector(seletor);
const api = () => window.pywebview.api;
const raiz = $("#marcar"), tela = $("#tela"), lupa = $("#lupa"), selecao = $("#selecao"), dica = $("#dica");
const canvas = lupa.querySelector("canvas"), contexto = canvas.getContext("2d");
const LADO = 15, AMPLIACAO = 10; // a lupa mostra LADO×LADO pixels, cada um com AMPLIACAO px
const ARRASTO_MINIMO = 4; // abaixo disto o arrasto vale como clique
let area = null; // [x, y, largura, altura] da tela que o print cobre
let comCor = false; // o App pediu a cor do pixel marcado: só vale um ponto
let soArea = false; // o App pediu o print de uma área: um clique sem arrastar não marca nada
let inicio = null; // onde o botão foi apertado: { x, y } em px da janela
let arrastando = false;
let concluido = false;

/** O print inteiro na janela, sem entortar: do tamanho da janela quando as proporções são as mesmas. */
function encaixar() {
  if (!tela.naturalWidth) return;
  const escala = Math.min(innerWidth / tela.naturalWidth, innerHeight / tela.naturalHeight);
  const [largura, altura] = [tela.naturalWidth * escala, tela.naturalHeight * escala];
  Object.assign(tela.style, { width: `${largura}px`, height: `${altura}px`, left: `${(innerWidth - largura) / 2}px`, top: `${(innerHeight - altura) / 2}px` });
}

/** Onde um ponto da janela cai no print: fração (u, v) e o pixel da tela. Fora do print vale a borda. */
function naTela(cx, cy) {
  const r = tela.getBoundingClientRect();
  const u = Math.min(Math.max((cx - r.left) / r.width, 0), 0.999999), v = Math.min(Math.max((cy - r.top) / r.height, 0), 0.999999);
  return { u, v, x: area[0] + Math.floor(u * area[2]), y: area[1] + Math.floor(v * area[3]) };
}

function mostrarLupa(cx, cy) {
  const { u, v, x, y } = naTela(cx, cy);
  const meio = (LADO - 1) / 2;
  contexto.imageSmoothingEnabled = false;
  contexto.clearRect(0, 0, canvas.width, canvas.height);
  contexto.drawImage(tela, Math.floor(u * tela.naturalWidth) - meio, Math.floor(v * tela.naturalHeight) - meio, LADO, LADO, 0, 0, LADO * AMPLIACAO, LADO * AMPLIACAO);
  lupa.querySelector("output").textContent = `${x}, ${y}`;
  lupa.hidden = false;
  const folga = 28, [w, h] = [lupa.offsetWidth, lupa.offsetHeight];
  const esquerda = cx + folga + w > innerWidth - 8 ? cx - folga - w : cx + folga, topo = cy + folga + h > innerHeight - 8 ? cy - folga - h : cy + folga;
  lupa.style.translate = `${Math.max(8, esquerda)}px ${Math.max(8, topo)}px`;
}

function mostrarSelecao(cx, cy) {
  const [esq, dir, topo, base] = [Math.min(inicio.x, cx), Math.max(inicio.x, cx), Math.min(inicio.y, cy), Math.max(inicio.y, cy)];
  Object.assign(selecao.style, { left: `${esq}px`, top: `${topo}px`, width: `${dir - esq}px`, height: `${base - topo}px` });
  selecao.toggleAttribute("data-dentro", base + 60 > innerHeight);
  const { largura, altura } = areaArrastada(cx, cy);
  selecao.querySelector(".medida").textContent = `${largura} × ${altura}`;
  selecao.hidden = false;
}

/** A área da tela entre onde o botão foi apertado e (cx, cy). */
function areaArrastada(cx, cy) {
  const a = naTela(inicio.x, inicio.y), b = naTela(cx, cy);
  return { x: Math.min(a.x, b.x), y: Math.min(a.y, b.y), largura: Math.max(1, Math.abs(b.x - a.x)), altura: Math.max(1, Math.abs(b.y - a.y)) };
}

/** O hexadecimal do pixel do print que fica na fração (u, v) dele. */
function corDoPixel(u, v) {
  const [x, y] = [Math.floor(u * tela.naturalWidth), Math.floor(v * tela.naturalHeight)];
  const pixel = document.createElement("canvas");
  pixel.width = pixel.height = 1;
  const desenho = pixel.getContext("2d", { willReadFrequently: true });
  desenho.drawImage(tela, x, y, 1, 1, 0, 0, 1, 1);
  return `#${[...desenho.getImageData(0, 0, 1, 1).data.slice(0, 3)].map((n) => n.toString(16).padStart(2, "0")).join("").toUpperCase()}`;
}

async function entregar(resultado) {
  concluido = true;
  lupa.hidden = selecao.hidden = true;
  if (await api().marcado(resultado)) concluido = false; // formato recusado: a janela segue aberta
}

async function cancelar() {
  if (concluido) return;
  concluido = true;
  lupa.hidden = selecao.hidden = true;
  await api().cancelar_marcacao();
}

raiz.addEventListener("pointermove", (evento) => {
  if (concluido || !area) return;
  const { clientX: cx, clientY: cy } = evento;
  mostrarLupa(cx, cy);
  dica.classList.toggle("longe", cy < dica.offsetHeight + 90 && Math.abs(cx - innerWidth / 2) < dica.offsetWidth / 2 + 80);
  if (!inicio) return;
  arrastando ||= Math.hypot(cx - inicio.x, cy - inicio.y) > ARRASTO_MINIMO;
  if (arrastando) mostrarSelecao(cx, cy);
});
raiz.addEventListener("pointerdown", (evento) => {
  if (evento.button !== 0 || concluido || !area) return;
  inicio = { x: evento.clientX, y: evento.clientY };
  arrastando = false;
  raiz.setPointerCapture(evento.pointerId);
});
raiz.addEventListener("pointerup", (evento) => {
  if (evento.button !== 0 || !inicio || concluido) return;
  const { x, y, largura, altura } = areaArrastada(evento.clientX, evento.clientY), ponto = naTela(inicio.x, inicio.y);
  const foi = arrastando && !comCor;
  inicio = null;
  arrastando = false;
  if (soArea && !foi) return;
  entregar(foi ? { area: [x, y, largura, altura] } : { ponto: [ponto.x, ponto.y], ...(comCor && { cor: corDoPixel(ponto.u, ponto.v) }) });
});
raiz.addEventListener("contextmenu", (evento) => evento.preventDefault()); // o botão direito não abre menu sobre o print
addEventListener("keydown", (evento) => {
  if (evento.key !== "Escape") return;
  evento.preventDefault();
  cancelar();
});
addEventListener("resize", encaixar);

async function iniciar() {
  try { aplicar(await api().tema()); } catch { /* fica o padrão */ }
  const dados = await api().imagem_para_marcar();
  if (!dados) return; // aberta sem o App ter pedido: nada a marcar
  area = dados.area;
  comCor = dados.cor === true;
  soArea = dados.referencia === true;
  tela.src = dados.imagem;
  await tela.decode();
  encaixar();
  raiz.focus({ preventScroll: true });
  document.documentElement.dataset.pronto = ""; // a janela só mostra o print agora
}

setTimeout(() => temaNaTela || aplicar(TEMA_PADRAO), 3000); // a ponte nunca chegou: mostra a página assim mesmo
if (window.pywebview?.api?.imagem_para_marcar) iniciar();
else addEventListener("pywebviewready", iniciar);
