/* arrastar itens e partições (§2.14): começa ao mover mais de 10px, Esc cancela, as bordas rolam, os alvos ganham contorno tracejado.
   O item (ou o título da partição) acompanha o ponteiro; um marcador mostra onde vai cair. */
const marcadorQueda = Object.assign(document.createElement("div"), { id: "marcador-queda" });
marcadorQueda.setAttribute("aria-hidden", "true");
document.body.append(marcadorQueda);

let arrasto = null; // { elemento, alca, tipo, modo, lista, id, x0, y0, x, y, rolagem0, ativo, quadro, alvo }
let acabouDeArrastar = false; // o clique que sobra depois de soltar não seleciona nem renomeia
const arrastouAgora = () => acabouDeArrastar;

/** `modo`: "item" (um tile da lista) ou "particao" (a seção inteira, pelo título). `alca` é o que o usuário aperta. */
function prepararArrasto(elemento, alca, tipo, modo) {
  alca.addEventListener("pointerdown", (evento) => {
    if (evento.button !== 0 || arrasto) return;
    arrasto = {
      elemento, alca, tipo, modo, id: evento.pointerId, ativo: false, rolagem0: scrollY,
      x0: evento.clientX, y0: evento.clientY, x: evento.clientX, y: evento.clientY,
    };
    alca.setPointerCapture(evento.pointerId);
    alca.addEventListener("pointermove", moverArrasto);
    for (const tipoDoEvento of ["pointerup", "pointercancel"]) alca.addEventListener(tipoDoEvento, soltarArrasto);
  });
}

function moverArrasto(evento) {
  arrasto.x = evento.clientX;
  arrasto.y = evento.clientY;
  if (!arrasto.ativo) {
    if (Math.hypot(evento.clientX - arrasto.x0, evento.clientY - arrasto.y0) <= 10) return;
    arrasto.ativo = true;
    arrasto.lista = arrasto.elemento.closest("[data-itens]");
    arrasto.movel = arrasto.modo === "item" ? arrasto.elemento : arrasto.alca; // da partição, só o título acompanha o ponteiro
    // um item da Seleção leva a Seleção inteira, na ordem da lista
    arrasto.grupo = arrasto.elemento.classList.contains("marcado") ? itensDe(arrasto.lista).filter((i) => i.classList.contains("marcado")) : [arrasto.elemento];
    fecharMenu();
    arrasto.elemento.classList.add("arrastando");
    arrasto.lista.classList.add("em-arraste");
    arrasto.quadro = requestAnimationFrame(() => rolarNasBordas(arrasto, atualizarArrasto));
  }
  atualizarArrasto();
}

function atualizarArrasto() {
  const a = arrasto;
  a.movel.style.translate = `${a.x - a.x0}px ${a.y - a.y0 + scrollY - a.rolagem0}px`;
  for (const c of a.lista.querySelectorAll(".alvo-queda")) c.classList.remove("alvo-queda");
  a.alvo = a.modo === "item" ? alvoDoItem() : alvoDaParticao();
  a.alvo.destaque?.classList.add("alvo-queda");
  mostrarMarcador(a.alvo.marcador);
}

/** O contêiner mais perto do ponteiro na vertical (a partição, ou a zona dos sem partição) e a posição do ponteiro entre os tiles dele. */
function alvoDoItem() {
  const { grupo, lista, x, y } = arrasto;
  const distancia = (c) => {
    const r = c.getBoundingClientRect();
    return y < r.top ? r.top - y : y > r.bottom ? y - r.bottom : 0;
  };
  const destaque = [...lista.children].filter((c) => c.matches(".sem-particao, .particao")).reduce((a, b) => (distancia(b) < distancia(a) ? b : a));
  const tiles = [...destaque.querySelectorAll(".gravacao")].filter((t) => !grupo.includes(t));
  const antes = (t) => {
    const r = t.getBoundingClientRect();
    return y < r.top || (y <= r.bottom && x < r.left + r.width / 2);
  };
  const achado = tiles.findIndex(antes);
  const indice = achado < 0 ? tiles.length : achado;
  let marcador = null;
  if (tiles.length) {
    const ref = tiles[Math.min(indice, tiles.length - 1)].querySelector(".tile").getBoundingClientRect();
    marcador = { left: (indice < tiles.length ? ref.left - 10 : ref.right + 8), top: ref.top, width: 4, height: ref.height };
  }
  return { destaque, particao: destaque.dataset.particao ?? null, indice, marcador };
}

function alvoDaParticao() {
  const { elemento, lista, y } = arrasto;
  const vazia = elemento.classList.contains("vazia");
  const secoes = [...lista.querySelectorAll(":scope > .particao")];
  const outras = secoes.filter((s) => s !== elemento && s.classList.contains("vazia") === vazia);
  const achado = outras.findIndex((s) => { const r = s.getBoundingClientRect(); return y < r.top + r.height / 2; });
  const indice = achado < 0 ? outras.length : achado;
  let marcador = null;
  if (outras.length) {
    const r = lista.getBoundingClientRect();
    const ref = outras[Math.min(indice, outras.length - 1)].getBoundingClientRect();
    marcador = { left: r.left, top: (indice < outras.length ? ref.top - 16 : ref.bottom + 14), width: r.width, height: 4 };
  }
  const nomes = outras.map((s) => s.dataset.particao);
  nomes.splice(indice, 0, elemento.dataset.particao);
  const sem = (v) => secoes.filter((s) => s.classList.contains("vazia") === v).map((s) => s.dataset.particao);
  return { marcador, ordem: vazia ? [...sem(false), ...nomes] : [...nomes, ...sem(true)], atual: [...sem(false), ...sem(true)] };
}

function mostrarMarcador(caixa) {
  const aparecendo = caixa && !marcadorQueda.classList.contains("visivel");
  if (aparecendo) marcadorQueda.style.transition = "none"; // nasce no lugar, sem deslizar de onde parou da última vez
  if (caixa) for (const [lado, valor] of Object.entries(caixa)) marcadorQueda.style[lado] = `${valor}px`;
  if (aparecendo) {
    marcadorQueda.offsetHeight;
    marcadorQueda.style.transition = "";
  }
  marcadorQueda.classList.toggle("visivel", Boolean(caixa));
}

/** Perto da borda de cima ou de baixo, a página rola sozinha enquanto o `gesto` (o arrasto ou a caixa) dura. */
function rolarNasBordas(gesto, atualizar) {
  const { y } = gesto, zona = 80, altura = innerHeight;
  const empurrao = y < zona ? y - zona : y > altura - zona ? y - altura + zona : 0;
  if (empurrao) {
    scrollBy(0, Math.sign(empurrao) * Math.min(18, 3 + Math.abs(empurrao) / 3));
    atualizar();
  }
  gesto.quadro = requestAnimationFrame(() => rolarNasBordas(gesto, atualizar));
}

async function soltarArrasto(evento, cancelar = false) {
  const a = arrasto;
  arrasto = null;
  a.alca.removeEventListener("pointermove", moverArrasto);
  for (const tipoDoEvento of ["pointerup", "pointercancel"]) a.alca.removeEventListener(tipoDoEvento, soltarArrasto);
  if (!a.ativo) return;
  cancelAnimationFrame(a.quadro);
  acabouDeArrastar = true;
  const liberar = () => setTimeout(() => (acabouDeArrastar = false)); // depois do clique que vem do soltar
  if (cancelar) addEventListener("pointerup", liberar, { once: true, capture: true }); // Esc: o mouse ainda está apertado
  else liberar();
  marcadorQueda.classList.remove("visivel");
  const { elemento, lista, tipo, alvo } = a;
  const antes = posicoes(lista); // o item solto parte de onde o ponteiro o deixou
  const desfeito = cancelar || evento?.type === "pointercancel";
  const mudou = !desfeito && (a.modo === "item"
    ? a.grupo.length > 1 || alvo.particao !== (elemento.dataset.particao || null) || alvo.indice !== [...elemento.parentElement.querySelectorAll(".gravacao")].indexOf(elemento)
    : alvo.ordem.join("\n") !== alvo.atual.join("\n"));
  lista.classList.remove("em-arraste");
  for (const c of lista.querySelectorAll(".alvo-queda")) c.classList.remove("alvo-queda");
  if (!mudou) {
    const de = a.movel.style.translate;
    elemento.classList.remove("arrastando");
    a.movel.style.translate = "";
    a.movel.animate({ translate: [de, "0 0"] }, { duration: ms(400), easing: "cubic-bezier(0.34, 1.56, 0.64, 1)" });
    return;
  }
  const motivo = await (a.modo === "item"
    ? api().mover_item(tipo, a.grupo.length > 1 ? a.grupo.map(porNome) : elemento.dataset.nome, alvo.particao, alvo.indice)
    : api().ordenar_particoes(tipo, alvo.ordem));
  if (motivo) avisar(motivo, true);
  await (tipo === "gravacao" ? carregar : carregarFluxos)(antes);
}

document.addEventListener("keydown", (evento) => {
  if (evento.key !== "Escape" || !arrasto?.ativo) return;
  evento.preventDefault();
  evento.stopPropagation();
  soltarArrasto(null, true);
}, true);
