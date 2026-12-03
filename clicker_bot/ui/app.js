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

/** Chamada pelo Python. Os eventos estão descritos em App. */
function aoNotificar(evento, dados) {
  if (evento === "aviso") avisar(dados);
  if (evento === "fim" && dados.aviso) avisar(dados.aviso);
  if (evento === "fim" && dados.nomear) nomear();
  if (evento === "atalho") {
    mostrarAtalhos(dados.atalhos);
    if (dados.erro && modalAtalhos.open) recusar(modalAtalhos, dados.erro);
  }
}

async function iniciar() {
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

if (window.pywebview?.api?.listar) iniciar();
else addEventListener("pywebviewready", iniciar);
