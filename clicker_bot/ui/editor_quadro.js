/* o quadro infinito: a vista é um deslocamento (x, y, em px da tela) e uma escala (z) aplicados ao #mundo */
const ZOOM_MIN = .25, ZOOM_MAX = 2;
const vista = { x: 0, y: 0, z: 1 };
const entre = (v, a, b) => Math.min(b, Math.max(a, v));

function aplicarVista(animar = false) {
  if (animar && !semMovimento.matches) {
    mundo.classList.add("deslizando");
    mundo.addEventListener("transitionend", () => mundo.classList.remove("deslizando"), { once: true });
  } else mundo.classList.remove("deslizando");
  mundo.style.transform = `translate(${vista.x}px, ${vista.y}px) scale(${vista.z})`;
  $("#zoom-valor").textContent = `${Math.round(vista.z * 100)}%`;
}

/** Onde um ponto da tela cai no quadro (em px do quadro). */
function paraOMundo(cx, cy) {
  const r = area.getBoundingClientRect();
  return [(cx - r.left - vista.x) / vista.z, (cy - r.top - vista.y) / vista.z];
}

/** A faixa da tela que o painel lateral não cobre. */
const larguraLivre = () => area.clientWidth - (document.body.hasAttribute("data-painel") ? 392 : 0);

/** Enquadra o fluxo inteiro (sem ampliar além de 100%) na área livre. */
function centralizar({ animar = true } = {}) {
  const margem = 56, largura = larguraLivre(), altura = area.clientHeight;
  const w = fila.offsetWidth, h = Math.max(fila.offsetHeight, 1);
  vista.z = entre(Math.min(1, (largura - 2 * margem) / w, (altura - 2 * margem) / h), ZOOM_MIN, ZOOM_MAX);
  vista.x = (largura - w * vista.z) / 2;
  vista.y = fila.offsetHeight ? Math.max(margem, (altura - h * vista.z) / 2) : margem;
  aplicarVista(animar);
}

/** Onde o elemento está em relação à fila principal, em px do quadro (os cartões dos ramos estão dentro de outros elementos posicionados). */
function naFila(el) {
  let x = 0, y = 0;
  for (; el && el !== fila; el = el.offsetParent) {
    x += el.offsetLeft;
    y += el.offsetTop;
  }
  return [x, y];
}

/** Leva a vista, se preciso, até o cartão ficar inteiro na área livre. */
function revelar(li) {
  if (!li) return;
  const margem = 28, largura = larguraLivre(), altura = area.clientHeight;
  const [lx, ly] = naFila(li);
  const x0 = lx * vista.z + vista.x, y0 = ly * vista.z + vista.y;
  const x1 = x0 + li.offsetWidth * vista.z, y1 = y0 + li.offsetHeight * vista.z;
  const ajuste = (a, b, tam) => (b - a > tam - 2 * margem ? (tam - (a + b)) / 2 : a < margem ? margem - a : b > tam - margem ? tam - margem - b : 0);
  const dx = ajuste(x0, x1, largura), dy = ajuste(y0, y1, altura);
  if (!dx && !dy) return;
  vista.x += dx;
  vista.y += dy;
  aplicarVista(true);
}

$("#centralizar").onclick = () => centralizar();

area.addEventListener("wheel", (evento) => {
  evento.preventDefault();
  if (evento.ctrlKey) { // Ctrl+roda (e o beliscar do touchpad): zoom em torno do cursor
    const r = area.getBoundingClientRect(), cx = evento.clientX - r.left, cy = evento.clientY - r.top;
    const z = entre(vista.z * Math.exp(-evento.deltaY * .002), ZOOM_MIN, ZOOM_MAX);
    vista.x = cx - (cx - vista.x) * z / vista.z;
    vista.y = cy - (cy - vista.y) * z / vista.z;
    vista.z = z;
  } else {
    vista.x -= evento.shiftKey && !evento.deltaX ? evento.deltaY : evento.deltaX;
    vista.y -= evento.shiftKey && !evento.deltaX ? 0 : evento.deltaY;
  }
  aplicarVista();
}, { passive: false });

/* arrastar o fundo move a vista */
area.addEventListener("pointerdown", (evento) => {
  if (evento.button !== 0 || evento.target.closest(".cartao, .rotulo-ramo, .vazio-ramo")) return;
  let x = evento.clientX, y = evento.clientY;
  area.classList.add("movendo");
  area.setPointerCapture(evento.pointerId);
  const mover = (e) => {
    vista.x += e.clientX - x;
    vista.y += e.clientY - y;
    x = e.clientX;
    y = e.clientY;
    aplicarVista();
  };
  const largar = () => {
    area.classList.remove("movendo");
    area.removeEventListener("pointermove", mover);
    area.removeEventListener("pointerup", largar);
    area.removeEventListener("pointercancel", largar);
  };
  area.addEventListener("pointermove", mover);
  area.addEventListener("pointerup", largar);
  area.addEventListener("pointercancel", largar);
});

/* arrastar um cartão (§2.14): começa ao mover mais de 10px, Esc cancela, as bordas rolam a vista, o alvo ganha contorno tracejado.
   O alvo é "uma posição numa fila"; cada fila é um [data-fila] com o caminho dela na árvore: [] é a principal, [2, "entao"] um ramo. */
let arrasto = null; // { li, lis (os cartões que vão juntos), grupo (se leva a Seleção), id, x0, y0, x, y, mundo0, ativo, quadro, alvo }
let acabouDeArrastar = false; // o clique que sobra do soltar não seleciona

/** A lista de blocos de uma fila, a partir do caminho: pares (posição do bloco, nome do ramo). */
function listaDe(caminho) {
  let lista = estado.blocos;
  for (let i = 0; i < caminho.length; i += 2) lista = lista[caminho[i]][caminho[i + 1]];
  return lista;
}

fila.addEventListener("pointerdown", (evento) => {
  const li = evento.target.closest(".cartao")?.closest(".bloco"); // pegar pelo ramo ou pelas linhas não arrasta a decisão
  if (evento.button !== 0 || arrasto || !li || evento.target.closest(".mais-bloco")) return;
  const id = Number(li.dataset.id), grupo = selecao.has(id);
  arrasto = { li, lis: grupo ? [...topos()].map((b) => cartaoDe(b.id)) : [li], grupo, id, x0: evento.clientX, y0: evento.clientY, x: evento.clientX, y: evento.clientY, mundo0: paraOMundo(evento.clientX, evento.clientY), ativo: false };
  document.addEventListener("pointermove", moverArrasto);
  document.addEventListener("pointerup", soltarArrasto);
  document.addEventListener("pointercancel", soltarArrasto);
});

function moverArrasto(evento) {
  arrasto.x = evento.clientX;
  arrasto.y = evento.clientY;
  if (!arrasto.ativo) {
    if (Math.hypot(arrasto.x - arrasto.x0, arrasto.y - arrasto.y0) <= 10) return;
    arrasto.ativo = true;
    fecharMenu();
    for (const l of arrasto.lis) l.classList.add("arrastando");
    document.body.classList.add("arrastando-bloco");
    arrasto.quadro = requestAnimationFrame(() => rolarNasBordas(arrasto, atualizarArrasto));
  }
  atualizarArrasto();
}

function atualizarArrasto() {
  const a = arrasto, [wx, wy] = paraOMundo(a.x, a.y);
  for (const l of a.lis) l.style.translate = `${wx - a.mundo0[0]}px ${wy - a.mundo0[1]}px`;
  a.alvo = alvoDeSoltura(wx, wy);
  for (const f of document.querySelectorAll("[data-fila]")) f.classList.toggle("alvo-queda", f === a.alvo.fila);
  marcador.classList.toggle("visivel", Boolean(a.alvo.marca));
  if (a.alvo.marca) Object.assign(marcador.style, { left: `${a.alvo.marca.left}px`, width: `${a.alvo.marca.width}px`, top: `${a.alvo.marca.top}px` });
}

/** A fila mais perto do ponto (nunca uma de dentro dos cartões arrastados) e o índice onde eles entram nela (sem contar eles). */
function alvoDeSoltura(wx, wy) {
  const filas = [...document.querySelectorAll("[data-fila]")].filter((f) => !arrasto.lis.some((l) => l.contains(f)));
  const distancia = (f) => {
    const [x, y] = naFila(f);
    return Math.hypot(Math.max(x - wx, 0, wx - x - f.offsetWidth), Math.max(y - wy, 0, wy - y - f.offsetHeight));
  };
  const el = filas.reduce((a, b) => (distancia(b) <= distancia(a) ? b : a)); // num empate vence a de dentro: vem depois no documento
  const [ex] = naFila(el);
  const cartoesDaFila = [...el.querySelectorAll(":scope > .bloco")].filter((li) => !arrasto.lis.includes(li));
  const topo = (li) => naFila(li)[1], fim = (li) => topo(li) + li.offsetHeight;
  const achado = cartoesDaFila.findIndex((li) => wy < topo(li) + li.offsetHeight / 2);
  const indice = achado < 0 ? cartoesDaFila.length : achado;
  let marca = null;
  if (cartoesDaFila.length) {
    const y = indice === 0 ? topo(cartoesDaFila[0]) - 23 : indice === cartoesDaFila.length ? fim(cartoesDaFila[indice - 1]) + 23 : (fim(cartoesDaFila[indice - 1]) + topo(cartoesDaFila[indice])) / 2;
    marca = { left: ex - 12, width: el.offsetWidth + 24, top: y - 2 };
  }
  const caminho = JSON.parse(el.dataset.fila);
  const atual = listaDe(caminho).findIndex((b) => b.id === arrasto.id);
  return { fila: el, caminho, indice, marca, mudou: arrasto.grupo || atual !== indice };
}

/** Perto da borda da área a vista anda sozinha (§2.14), no arrastar de cartões e na caixa da seleção. `gesto`: { x, y, quadro }. */
function rolarNasBordas(gesto, atualizar) {
  const r = area.getBoundingClientRect(), zona = 70;
  const empurrao = (v, a, b) => (v < a + zona ? (a + zona - v) : v > b - zona ? -(v - b + zona) : 0);
  const dx = empurrao(gesto.x, r.left, r.right), dy = empurrao(gesto.y, r.top, r.bottom);
  if (dx || dy) {
    const passo = (d) => Math.sign(d) * Math.min(18, 3 + Math.abs(d) / 3);
    vista.x += passo(dx);
    vista.y += passo(dy);
    aplicarVista();
    atualizar();
  }
  gesto.quadro = requestAnimationFrame(() => rolarNasBordas(gesto, atualizar));
}

function soltarArrasto(evento, cancelar = false) {
  const a = arrasto;
  arrasto = null;
  document.removeEventListener("pointermove", moverArrasto);
  document.removeEventListener("pointerup", soltarArrasto);
  document.removeEventListener("pointercancel", soltarArrasto);
  if (!a.ativo) return;
  cancelAnimationFrame(a.quadro);
  acabouDeArrastar = true;
  const liberar = () => setTimeout(() => (acabouDeArrastar = false)); // depois do clique que vem do soltar
  if (cancelar) addEventListener("pointerup", liberar, { once: true, capture: true }); // Esc: o mouse ainda está apertado
  else liberar();
  document.body.classList.remove("arrastando-bloco");
  marcador.classList.remove("visivel");
  for (const f of document.querySelectorAll("[data-fila]")) f.classList.remove("alvo-queda");
  const desfeito = cancelar || evento?.type === "pointercancel";
  if (!desfeito && a.alvo?.mudou) {
    const destino = listaDe(a.alvo.caminho), movidos = a.grupo ? [...topos()] : [bloco(a.id)]; // o destino antes de tirar os cartões: o caminho conta posições
    for (const b of movidos) {
      const { lista, indice } = achar(b.id);
      lista.splice(indice, 1);
    }
    destino.splice(a.alvo.indice, 0, ...movidos);
    for (const l of a.lis) l.classList.remove("arrastando");
    desenhar(); // o FLIP parte de onde os cartões foram soltos
    return;
  }
  for (const l of a.lis) {
    const de = l.style.translate;
    l.classList.remove("arrastando");
    l.style.translate = "";
    l.animate({ translate: [de, "0 0"] }, { duration: ms(400), easing: "cubic-bezier(0.34, 1.56, 0.64, 1)" });
  }
}

fila.addEventListener("click", (evento) => {
  if (!acabouDeArrastar) return;
  evento.stopPropagation();
  evento.preventDefault();
}, true);
document.addEventListener("keydown", (evento) => {
  if (evento.key !== "Escape" || !arrasto?.ativo && !caixa?.ativo) return;
  evento.preventDefault();
  evento.stopPropagation();
  if (arrasto) soltarArrasto(null, true);
  else soltarCaixa(null, true);
}, true);

/* a caixa da Seleção: arrastar com o botão direito no fundo. Começa ao mover mais de 10px; toca um cartão, mesmo em parte, e ele entra;
   Ctrl soma à seleção de antes; Esc cancela; as bordas rolam a vista. */
const caixaSelecao = $("#caixa-selecao");
let caixa = null; // { x0, y0, x, y (px da tela), mundo0 (o começo, preso ao quadro), base (a seleção somada), ids, ativo, quadro }
/** Os ids marcados agora: a Seleção, ou o bloco selecionado sozinho. */
const marcados = () => (selecao.size ? selecao : new Set(selecionado === null ? [] : [selecionado]));
function marcarCartoes(ids) {
  for (const li of fila.querySelectorAll(".bloco")) {
    const sim = ids.has(Number(li.dataset.id));
    li.querySelector(".cartao").toggleAttribute("data-selecionado", sim);
    li.querySelector(".selecionar-bloco").setAttribute("aria-pressed", sim);
  }
}
/** Os blocos da Seleção que não estão dentro de outro selecionado, na ordem do fluxo: são eles que se movem e se apagam. */
function* topos(lista = estado.blocos) {
  for (const b of lista) {
    if (selecao.has(b.id)) yield b;
    else for (const f of FILAS) if (b[f]) yield* topos(b[f]);
  }
}

area.addEventListener("contextmenu", (evento) => evento.preventDefault());
area.addEventListener("pointerdown", (evento) => {
  if (evento.button !== 2 || arrasto || caixa || evento.target.closest(".cartao")) return;
  const base = evento.ctrlKey ? new Set(marcados()) : new Set();
  caixa = { x0: evento.clientX, y0: evento.clientY, x: evento.clientX, y: evento.clientY, mundo0: paraOMundo(evento.clientX, evento.clientY), base, ids: base, ativo: false };
  document.addEventListener("pointermove", moverCaixa);
  document.addEventListener("pointerup", soltarCaixa);
  document.addEventListener("pointercancel", soltarCaixa);
});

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
  const c = caixa, r = area.getBoundingClientRect();
  const ax = c.mundo0[0] * vista.z + vista.x + r.left, ay = c.mundo0[1] * vista.z + vista.y + r.top;
  const esq = Math.min(ax, c.x), dir = Math.max(ax, c.x), topo = Math.min(ay, c.y), baixo = Math.max(ay, c.y);
  Object.assign(caixaSelecao.style, { left: `${esq - r.left}px`, top: `${topo - r.top}px`, width: `${dir - esq}px`, height: `${baixo - topo}px` });
  c.ids = new Set(c.base);
  for (const li of fila.querySelectorAll(".bloco")) {
    const k = li.querySelector(".cartao").getBoundingClientRect();
    if (k.right >= esq && k.left <= dir && k.bottom >= topo && k.top <= baixo) c.ids.add(Number(li.dataset.id));
  }
  marcarCartoes(c.ids);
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
  if (cancelar || evento?.type === "pointercancel") return marcarCartoes(marcados());
  if (c.ids.size === 1) selecionar([...c.ids][0], { abrirPainel: !painel.inert });
  else {
    selecionar(null);
    selecao = c.ids;
    marcarCartoes(selecao);
  }
  $("#anuncio-selecao").textContent = c.ids.size ? `${c.ids.size} ${c.ids.size === 1 ? "bloco selecionado" : "blocos selecionados"}` : "Nenhum bloco selecionado";
}
