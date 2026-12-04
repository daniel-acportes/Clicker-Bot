const $ = (seletor) => document.querySelector(seletor);
const api = () => window.pywebview.api;

let fimDoAviso;
function avisar(texto, perigo = false) {
  const aviso = $("#aviso");
  aviso.querySelector(".icone").textContent = perigo ? "error" : "info";
  aviso.querySelector(".texto").textContent = texto;
  aviso.classList.toggle("perigo", perigo);
  aviso.hidePopover(); // reabrir o coloca acima de um modal aberto depois dele
  aviso.showPopover();
  clearTimeout(fimDoAviso);
  fimDoAviso = setTimeout(() => aviso.hidePopover(), 6000);
}

/** Abre o modal e devolve "ok" se ele foi confirmado. */
function abrir(modal) {
  modal.returnValue = "";
  const erro = modal.querySelector(".erro");
  if (erro) erro.hidden = true;
  modal.showModal();
  return new Promise((fechou) => {
    modal.addEventListener("close", () => fechou(modal.returnValue), { once: true });
  });
}

function recusar(modal, motivo) {
  const erro = modal.querySelector(".erro");
  erro.textContent = motivo;
  erro.hidden = false;
  modal.animate(
    { translate: ["0", "-9px", "8px", "-5px", "3px", "0"] },
    { duration: matchMedia("(prefers-reduced-motion: reduce)").matches ? 0 : 400 },
  );
}

for (const modal of document.querySelectorAll("dialog")) {
  for (const botao of modal.querySelectorAll(".fechar, .cancelar")) botao.onclick = () => modal.close("");
  modal.addEventListener("pointerdown", (evento) => { if (evento.target === modal) modal.close(""); });
}

/* menu de ações em gota */
const menu = $("#menu");
let itemDoMenu = null; // item aberto; nulo quando fechado ou saindo
let versaoDoMenu = 0; // abrir de novo durante a saída cancela o hidePopover pendente
let rolagemAoAbrir = 0; // o evento de rolagem chega com atraso: só fecha se a página saiu do lugar
let pressaoLonga = false; // o toque longo abriu o menu: o clique que sobra não seleciona

function posicionarMenu(item) {
  const gota = item.querySelector(".engrenagem");
  const caixa = item.getBoundingClientRect();
  const x = caixa.left + gota.offsetLeft + gota.offsetWidth / 2;
  const y = caixa.top + gota.offsetTop + gota.offsetHeight / 2;
  const { clientWidth: largura, clientHeight: altura } = document.documentElement;
  const folga = 12, recuo = gota.offsetHeight / 2 + 8;
  const w = menu.offsetWidth, h = menu.offsetHeight;
  const acima = y - recuo - h >= folga;
  const topo = acima ? y - recuo - h : Math.min(y + recuo, altura - h - folga);
  menu.dataset.sentido = acima ? "acima" : "abaixo";
  menu.style.left = `${Math.max(folga, Math.min(x - w / 2, largura - w - folga))}px`;
  menu.style.top = `${Math.max(folga, topo)}px`;
}

function abrirMenu(item) {
  if (itemDoMenu === item) return;
  if (itemDoMenu) fecharAgora();
  versaoDoMenu++;
  menu.classList.remove("saindo");
  if (menu.matches(":popover-open")) menu.hidePopover();
  itemDoMenu = item;
  rolagemAoAbrir = scrollY;
  item.classList.add("aberto");
  item.querySelector(".engrenagem").setAttribute("aria-expanded", "true");
  menu.showPopover();
  posicionarMenu(item);
  menu.querySelector(".acao").focus({ preventScroll: true });
}

function fecharAgora() {
  const item = itemDoMenu;
  itemDoMenu = null;
  item.classList.remove("aberto");
  item.querySelector(".engrenagem").setAttribute("aria-expanded", "false");
  return item;
}

async function fecharMenu({ foco = false } = {}) {
  if (!itemDoMenu) return;
  const item = fecharAgora(), versao = ++versaoDoMenu;
  if (foco) item.querySelector(".engrenagem").focus({ preventScroll: true });
  menu.classList.add("saindo");
  await Promise.all(menu.getAnimations({ subtree: true }).map((a) => a.finished.catch(() => {})));
  if (versao !== versaoDoMenu) return;
  menu.hidePopover();
  menu.classList.remove("saindo");
}

function prepararMenu(item) {
  const selecionar = item.querySelector(".selecionar");
  const gota = item.querySelector(".engrenagem");
  gota.setAttribute("aria-description", item.dataset.nome);
  // a volta da gota só anima depois da primeira ida: sem isso ela piscaria ao carregar a lista
  for (const tipo of ["pointerenter", "focusin"]) item.addEventListener(tipo, () => item.classList.add("viva"), { once: true });
  gota.onclick = () => (itemDoMenu === item ? fecharMenu({ foco: true }) : abrirMenu(item));
  item.oncontextmenu = (evento) => {
    evento.preventDefault();
    abrirMenu(item);
  };
  let espera, inicio;
  const cancelar = () => clearTimeout(espera);
  selecionar.addEventListener("pointerdown", (evento) => {
    pressaoLonga = false;
    if (evento.button !== 0) return;
    inicio = [evento.clientX, evento.clientY];
    espera = setTimeout(() => {
      pressaoLonga = true;
      abrirMenu(item);
    }, 500);
  });
  selecionar.addEventListener("pointermove", (evento) => {
    if (Math.hypot(evento.clientX - inicio?.[0], evento.clientY - inicio?.[1]) > 10) cancelar();
  });
  for (const tipo of ["pointerup", "pointercancel", "pointerleave"]) selecionar.addEventListener(tipo, cancelar);
}

menu.addEventListener("click", async (evento) => {
  const acao = evento.target.closest(".acao")?.dataset.acao;
  if (!acao || !itemDoMenu) return;
  const nome = itemDoMenu.dataset.nome;
  await fecharMenu({ foco: true });
  await (acao === "renomear" ? renomear : excluir)(nome);
});
menu.addEventListener("keydown", (evento) => {
  const acoes = [...menu.querySelectorAll(".acao")];
  const i = acoes.indexOf(document.activeElement);
  if (evento.key === "ArrowDown" || evento.key === "ArrowUp") {
    evento.preventDefault();
    acoes[(i + (evento.key === "ArrowDown" ? 1 : -1) + acoes.length) % acoes.length].focus();
  } else if (evento.key === "Tab") {
    evento.preventDefault();
    fecharMenu({ foco: true });
  }
});
addEventListener("keydown", (evento) => {
  if (evento.key === "Escape" && itemDoMenu) {
    evento.preventDefault();
    fecharMenu({ foco: true });
  }
});
document.addEventListener("pointerdown", (evento) => {
  if (itemDoMenu && !evento.target.closest("#menu, .engrenagem")) fecharMenu();
}, true);
addEventListener("resize", () => fecharMenu());

function formatarDuracao(segundos) {
  const total = Math.round(segundos);
  return `${Math.floor(total / 60)}:${String(total % 60).padStart(2, "0")}`;
}

function marcarSelecionada(nome) {
  for (const item of document.querySelectorAll(".gravacao")) {
    item.querySelector(".selecionar").setAttribute("aria-pressed", item.dataset.nome === nome);
  }
}

const semMovimento = matchMedia("(prefers-reduced-motion: reduce)");
const ms = (duracao) => (semMovimento.matches ? 0 : duracao);

const posicoes = () => new Map(
  [...document.querySelectorAll(".gravacao")].map((item) => [item.dataset.nome, item.getBoundingClientRect()]),
);

/** FLIP: cada item parte de onde estava (`antes`, por nome) e desliza até o lugar novo. */
function deslizar(antes) {
  for (const item of document.querySelectorAll(".gravacao")) {
    const velho = antes.get(item.dataset.nome);
    if (!velho) continue;
    const novo = item.getBoundingClientRect();
    const dx = velho.left - novo.left, dy = velho.top - novo.top;
    if (dx || dy) {
      item.animate(
        { translate: [`${dx}px ${dy}px`, "0 0"] },
        { duration: ms(500), easing: "cubic-bezier(0.22, 1, 0.36, 1)" },
      );
    }
  }
}

/** Com `antes` (de posicoes()), a lista não entra de novo: os itens só deslizam. */
async function carregar(antes) {
  const { gravacoes, danificadas, selecionada } = await api().listar();
  $("#vazio").hidden = gravacoes.length > 0;
  $("#lista").replaceChildren(...gravacoes.map(({ nome, duracao, etapas }, i) => {
    const item = $("#modelo-gravacao").content.cloneNode(true).firstElementChild;
    item.dataset.nome = nome;
    item.style.setProperty("--i", i);
    item.querySelector(".nome").textContent = nome;
    if (antes) item.style.animation = "none";
    item.querySelector(".detalhes").textContent =
      `${formatarDuracao(duracao)} · ${etapas} ${etapas === 1 ? "etapa" : "etapas"}`;
    prepararMenu(item);
    item.querySelector(".selecionar").onclick = async () => {
      if (pressaoLonga) return void (pressaoLonga = false);
      await api().selecionar(nome);
      marcarSelecionada(nome);
    };
    return item;
  }));
  marcarSelecionada(selecionada);
  if (antes) deslizar(antes);
  if (danificadas.length) avisar(`Não foi possível ler: ${danificadas.join(", ")}.`, true);
}

async function nomear() {
  const modal = $("#nomear");
  modal.querySelector("input").value = "";
  while (await abrir(modal) !== "ok") {
    if (await abrir($("#descartar")) === "ok") return api().descartar();
  }
  trocarAba("gravacoes"); // salvar leva à lista, onde a nova gravação aparece
  carregar();
}

$("#nomear form").onsubmit = async (evento) => {
  evento.preventDefault();
  const modal = $("#nomear");
  const motivo = await api().salvar(evento.target.nome.value);
  if (motivo) recusar(modal, motivo);
  else modal.close("ok");
};

async function renomear(nome) {
  const modal = $("#renomear"), campo = modal.querySelector("input");
  modal.dataset.nome = nome;
  campo.value = nome;
  const fechou = abrir(modal);
  campo.select();
  if (await fechou !== "ok") return;
  const antes = posicoes(), novo = modal.dataset.novo;
  antes.set(novo, antes.get(nome));
  if (novo !== nome) antes.delete(nome);
  await carregar(antes);
  document.querySelector(`.gravacao[data-nome="${CSS.escape(novo)}"] .selecionar`)?.focus({ preventScroll: true });
}

$("#renomear form").onsubmit = async (evento) => {
  evento.preventDefault();
  const modal = $("#renomear"), novo = evento.target.nome.value.trim();
  const motivo = await api().renomear(modal.dataset.nome, novo);
  if (motivo) recusar(modal, motivo);
  else {
    modal.dataset.novo = novo;
    modal.close("ok");
  }
};

async function excluir(nome) {
  const modal = $("#excluir");
  modal.dataset.nome = nome;
  modal.querySelector(".alvo").textContent = nome;
  const item = document.querySelector(`.gravacao[data-nome="${CSS.escape(nome)}"]`);
  delete modal.dataset.falhou;
  const confirmado = await abrir(modal) === "ok";
  if (!confirmado && !modal.dataset.falhou) return;
  const antes = posicoes();
  if (confirmado && item) {
    await item.animate(
      { opacity: [1, 0], transform: ["none", "scale(.8)"] },
      { duration: ms(250), easing: "ease-in-out", fill: "forwards" },
    ).finished;
  }
  await carregar(antes);
}

$("#excluir form").onsubmit = async (evento) => {
  evento.preventDefault();
  const modal = $("#excluir");
  const motivo = await api().excluir(modal.dataset.nome);
  if (motivo) {
    modal.dataset.falhou = true;
    recusar(modal, motivo);
  } else modal.close("ok");
};

$("#gravar").onclick = () => api().gravar();

const PADRAO = { velocidade: 1, ciclos: null };

function mostrarVelocidade() {
  const campo = $("#velocidade");
  const { min, max } = campo;
  campo.style.setProperty("--p", `${(campo.value - min) / (max - min) * 100}%`);
  $("#ajustes output").textContent = `${String(Number(campo.value)).replace(".", ",")}×`;
}

const formulario = $("#ajustes form");

function preencher({ velocidade, ciclos }) {
  formulario.velocidade.value = velocidade;
  formulario.ciclos.value = ciclos ?? "";
  formulario.modo.value = ciclos === null ? "parar" : "numero";
  mostrarVelocidade();
  $("#ajustes .ciclos").inert = ciclos === null;
}

$("#velocidade").oninput = mostrarVelocidade;
for (const radio of formulario.modo) {
  radio.onchange = () => {
    $("#ajustes .ciclos").inert = radio.value === "parar";
    if (!formulario.ciclos.value) formulario.ciclos.value = 1;
  };
}
$("#ajustes .restaurar").onclick = () => preencher(PADRAO);

formulario.onsubmit = async (evento) => {
  evento.preventDefault();
  const modal = $("#ajustes");
  const ciclos = formulario.modo.value === "parar" ? null : Number(formulario.ciclos.value);
  const motivo = await api().salvar_ajustes(Number(formulario.velocidade.value), ciclos);
  if (motivo) recusar(modal, motivo);
  else modal.close("ok");
};

async function executar() {
  const ajustes = await api().ajustes();
  // Sem ajustes (nada selecionado, gravando ou executando), o App avisa ou para.
  if (!ajustes) return api().executar();
  preencher(ajustes);
  if (await abrir($("#ajustes")) === "ok") api().executar();
}

$("#executar").onclick = executar;

/* escolher os atalhos */
const modalAtalhos = $("#atalhos");
let atuais = null; // atalhos em vigor, como o App os devolveu
let escolhendo = null; // botão da linha que espera a tecla

function mostrarAtalhos(atalhos = atuais) {
  atuais = atalhos;
  escolhendo = null;
  for (const botao of modalAtalhos.querySelectorAll(".escolha")) {
    botao.textContent = atalhos[botao.dataset.qual].nome;
    botao.classList.remove("capturando");
  }
  $("#gravar .tecla").textContent = atalhos.gravar.nome;
  $("#executar .tecla").textContent = atalhos.executar.nome;
}

function cancelarEscolha() {
  if (!escolhendo) return;
  mostrarAtalhos();
  api().cancelar_escolha();
}

for (const botao of modalAtalhos.querySelectorAll(".escolha")) {
  botao.onclick = async () => {
    if (escolhendo === botao) return;
    mostrarAtalhos(); // trocar de linha desfaz a anterior; o App troca a espera
    modalAtalhos.querySelector(".erro").hidden = true;
    escolhendo = botao;
    botao.textContent = "Pressione o novo atalho…";
    botao.classList.add("capturando");
    const motivo = await api().escolher_atalho(botao.dataset.qual);
    if (motivo) {
      mostrarAtalhos();
      recusar(modalAtalhos, motivo);
    }
  };
}
$("#abrir-atalhos").onclick = () => abrir(modalAtalhos);
modalAtalhos.addEventListener("close", cancelarEscolha);
addEventListener("blur", cancelarEscolha);

/* abas */
const abas = [...document.querySelectorAll(".aba")];
const painelDa = (nome) => document.getElementById(`aba-${nome}`);
const rolagemDasAbas = {}; // cada aba volta para onde parou
let abaAtual = "gravacoes";
let versaoDaAba = 0; // trocar de novo durante a saída cancela a troca anterior

async function trocarAba(nome) {
  if (nome === abaAtual) return;
  const versao = ++versaoDaAba, antiga = abaAtual;
  fecharMenu();
  rolagemDasAbas[antiga] = scrollY;
  abaAtual = nome;
  for (const botao of abas) {
    const atual = botao.dataset.aba === nome;
    botao.setAttribute("aria-selected", atual);
    botao.tabIndex = atual ? 0 : -1;
  }
  $("#flutuantes").dataset.aba = nome;
  const saindo = [...document.querySelectorAll("[role=tabpanel]:not([hidden])")].filter((p) => p !== painelDa(nome));
  await Promise.all(saindo.map((p) => p.animate(
    { opacity: [1, 0], transform: ["none", "translateY(10px) scale(.97)"] },
    { duration: ms(250), easing: "ease-in-out" },
  ).finished));
  if (versao !== versaoDaAba) return;
  for (const p of saindo) p.hidden = true;
  const entrando = painelDa(nome);
  entrando.hidden = false;
  scrollTo(0, rolagemDasAbas[nome] ?? 0);
  entrando.animate(
    { opacity: [0, 1], transform: ["translateY(14px) scale(.96)", "none"] },
    { duration: ms(500), easing: "cubic-bezier(0.34, 1.56, 0.64, 1)" },
  );
}

for (const botao of abas) {
  botao.onclick = () => trocarAba(botao.dataset.aba);
  botao.onkeydown = (evento) => {
    const passo = { ArrowDown: 1, ArrowRight: 1, ArrowUp: -1, ArrowLeft: -1 }[evento.key];
    const i = evento.key === "Home" ? 0 : evento.key === "End" ? abas.length - 1
      : passo ? (abas.indexOf(botao) + passo + abas.length) % abas.length : -1;
    if (i < 0) return;
    evento.preventDefault();
    abas[i].focus();
    trocarAba(abas[i].dataset.aba);
  };
}

/* temas */
const modalTemas = $("#temas"), formTemas = $("#temas form"), campoHex = formTemas.hex;
const sistemaClaro = matchMedia("(prefers-color-scheme: light)");
const TEMA_PADRAO = { modo: "sistema", cor: null };
let temaSalvo = TEMA_PADRAO; // o que o App guardou
let temaNaTela = null; // o salvo ou a prévia do modal; nulo até a primeira aplicação
let escolha = TEMA_PADRAO; // prévia do modal
let bases = null; // tokens de cada modo, lidos uma vez
let fimDaTransicao;

const rgbDe = (hex) => {
  if (hex.length === 4) hex = `#${[...hex.slice(1)].map((c) => c + c).join("")}`;
  return [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16));
};
const hexDe = (rgb) => `#${rgb.map((c) => c.toString(16).padStart(2, "0")).join("")}`;
const luminancia = (rgb) => {
  const [r, g, b] = rgb.map((c) => (c /= 255) <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4);
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
};
const razao = (a, b) => {
  const [claro, escuro] = [luminancia(a), luminancia(b)].sort((x, y) => y - x);
  return (claro + 0.05) / (escuro + 0.05);
};

function hslDe([r, g, b]) {
  [r, g, b] = [r / 255, g / 255, b / 255];
  const max = Math.max(r, g, b), min = Math.min(r, g, b), d = max - min, l = (max + min) / 2;
  if (!d) return [0, 0, l];
  const h = max === r ? ((g - b) / d + 6) % 6 : max === g ? (b - r) / d + 2 : (r - g) / d + 4;
  return [h * 60, d / (1 - Math.abs(2 * l - 1)), l];
}

function rgbDeHsl(h, s, l) {
  const f = (n) => {
    const k = (n + h / 30) % 12;
    return Math.round(255 * (l - s * Math.min(l, 1 - l) * Math.max(-1, Math.min(k - 3, 9 - k, 1))));
  };
  return [f(0), f(8), f(4)];
}

/** DESIGN.md §2.3: com menos de 3:1 contra o fundo, clareia (fundo escuro) ou escurece (claro) mantendo o matiz. */
function legivel(rgb, fundo, claro) {
  const [h, s, l0] = hslDe(rgb);
  for (let l = l0; razao(rgb, fundo) < 3 && l >= 0 && l <= 1;) {
    l = Math.max(0, Math.min(1, l + (claro ? -0.01 : 0.01)));
    rgb = rgbDeHsl(h, s, l);
  }
  return rgb;
}

/** Os valores dos tokens que o destaque precisa, de cada modo. Só roda na primeira aplicação, com a página ainda oculta. */
function lerBases() {
  const raiz = document.documentElement, antes = raiz.dataset.theme;
  const lido = {};
  for (const modo of ["dark", "light"]) {
    raiz.dataset.theme = modo;
    const css = getComputedStyle(raiz), token = (nome) => css.getPropertyValue(nome).trim();
    lido[modo] = {
      fundo: token("--background-dark-color"), texto: token("--text-color"),
      sobre: [token("--on-face-color"), token("--face-color")],
    };
  }
  if (antes) raiz.dataset.theme = antes;
  else delete raiz.dataset.theme;
  return lido;
}

/** Mostra o tema na tela. Devolve true se a cor de destaque precisou ser ajustada para ficar legível. */
function aplicar({ modo, cor }) {
  const raiz = document.documentElement;
  bases ??= lerBases();
  clearTimeout(fimDaTransicao);
  if (raiz.dataset.theme && !semMovimento.matches) { // a primeira aplicação não anima
    raiz.dataset.animando = "";
    fimDaTransicao = setTimeout(() => delete raiz.dataset.animando, 450);
  }
  const claro = modo === "claro" || (modo === "sistema" && sistemaClaro.matches);
  const base = bases[claro ? "light" : "dark"];
  raiz.dataset.theme = claro ? "light" : "dark";
  temaNaTela = { modo, cor };
  if (!cor) {
    delete raiz.dataset.accent;
    for (const nome of ["--accent", "--accent-rgb", "--accent-on", "--accent-default"]) raiz.style.removeProperty(nome);
    return false;
  }
  const escolhida = rgbDe(cor), usada = legivel(escolhida, rgbDe(base.fundo), claro);
  const sobre = base.sobre.find((c) => razao(rgbDe(c), usada) >= 3)
    ?? base.sobre.reduce((a, b) => razao(rgbDe(a), usada) >= razao(rgbDe(b), usada) ? a : b);
  raiz.dataset.accent = "";
  raiz.style.setProperty("--accent", hexDe(usada));
  raiz.style.setProperty("--accent-rgb", usada.join(", "));
  raiz.style.setProperty("--accent-on", sobre);
  raiz.style.setProperty("--accent-default", base.texto);
  return usada.some((c, i) => c !== escolhida[i]);
}

sistemaClaro.addEventListener("change", () => {
  if (temaNaTela) mostrarEscolha(modalTemas.open ? escolha : temaNaTela, { campo: false });
});

const hexValido = (texto) => /^#?[0-9a-f]{6}$/i.test(texto) && `#${texto.replace("#", "").toLowerCase()}`;

/** Aplica a escolha e põe os controles do modal de acordo. `campo`: reescrever o campo hexadecimal. */
function mostrarEscolha(nova, { campo = true } = {}) {
  escolha = nova;
  const ajustada = aplicar(nova);
  for (const radio of formTemas.modo) radio.checked = radio.value === nova.modo;
  for (const radio of formTemas.cor) radio.checked = radio.value === (nova.cor ?? "");
  if (campo) campoHex.value = nova.cor ?? "";
  const amostra = $("#temas .campo-hex .amostra");
  amostra.classList.toggle("padrao", !nova.cor);
  amostra.style.setProperty("--cor", nova.cor ?? "");
  const nota = $("#temas .nota");
  nota.hidden = !ajustada;
  if (ajustada) {
    const claro = document.documentElement.dataset.theme === "light";
    nota.textContent = `Esse tom ficou pouco legível no modo ${claro ? "claro" : "escuro"}; mostramos uma versão ajustada.`;
  }
  modalTemas.querySelector(".erro").hidden = true;
}

for (const radio of formTemas.modo) radio.onchange = () => mostrarEscolha({ ...escolha, modo: radio.value });
for (const radio of formTemas.cor) radio.onchange = () => mostrarEscolha({ ...escolha, cor: radio.value || null });
campoHex.oninput = () => {
  const texto = campoHex.value.trim(), cor = hexValido(texto);
  if (cor || !texto) mostrarEscolha({ ...escolha, cor: cor || null }, { campo: false });
};

formTemas.onsubmit = async (evento) => {
  evento.preventDefault();
  const texto = campoHex.value.trim(), cor = texto ? hexValido(texto) : null;
  if (cor === false) return recusar(modalTemas, "Use uma cor no formato #RRGGBB, como #3b7ef0.");
  const motivo = await api().salvar_tema(escolha.modo, cor);
  if (motivo) return recusar(modalTemas, motivo);
  temaSalvo = { modo: escolha.modo, cor };
  modalTemas.close("ok");
};

$("#abrir-temas").onclick = async () => {
  mostrarEscolha(temaSalvo);
  if (await abrir(modalTemas) !== "ok") aplicar(temaSalvo); // fechar sem salvar desfaz a prévia
};

/** Chamada pelo Python. Os eventos estão descritos em App. */
function aoNotificar(evento, dados) {
  if (evento === "inicio" && $("#ajustes").open) $("#ajustes").close(""); // a seleção pode mudar
  if (evento === "aviso") avisar(dados);
  if (evento === "fim" && dados.aviso) avisar(dados.aviso);
  if (evento === "fim" && dados.nomear) nomear();
  if (evento === "atalho") {
    mostrarAtalhos(dados.atalhos);
    if (dados.erro && modalAtalhos.open) recusar(modalAtalhos, dados.erro);
  }
}

async function iniciar() {
  // Até aqui a página não pinta nada. Se o tema não vier, ela aparece mesmo assim, seguindo o sistema.
  try { temaSalvo = await api().tema(); } catch { /* fica o padrão */ }
  mostrarEscolha(temaSalvo);
  mostrarAtalhos(await api().atalhos());
  carregar();
}

let fimDaRolagem;
addEventListener("scroll", () => {
  if (scrollY !== rolagemAoAbrir) fecharMenu();
  const barra = $("#rolagem");
  const { scrollTop, scrollHeight, clientHeight } = document.documentElement;
  barra.style.height = `${clientHeight ** 2 / scrollHeight}px`;
  barra.style.transform = `translateY(${scrollTop * clientHeight / scrollHeight}px)`;
  barra.classList.add("visivel");
  clearTimeout(fimDaRolagem);
  fimDaRolagem = setTimeout(() => barra.classList.remove("visivel"), 900);
});

setTimeout(() => temaNaTela || aplicar(TEMA_PADRAO), 3000); // a ponte nunca chegou: mostra a página assim mesmo
if (window.pywebview?.api?.listar) iniciar();
else addEventListener("pywebviewready", iniciar);
