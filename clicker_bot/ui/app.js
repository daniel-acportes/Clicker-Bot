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

function formatarDuracao(segundos) {
  const total = Math.round(segundos);
  return `${Math.floor(total / 60)}:${String(total % 60).padStart(2, "0")}`;
}

function marcarSelecionada(nome) {
  for (const item of document.querySelectorAll(".gravacao")) {
    item.setAttribute("aria-pressed", item.dataset.nome === nome);
  }
}

async function carregar() {
  const { gravacoes, danificadas, selecionada } = await api().listar();
  $("#vazio").hidden = gravacoes.length > 0;
  $("#lista").replaceChildren(...gravacoes.map(({ nome, duracao, etapas }, i) => {
    const item = $("#modelo-gravacao").content.cloneNode(true).firstElementChild;
    item.dataset.nome = nome;
    item.style.setProperty("--i", i);
    item.querySelector(".nome").textContent = nome;
    item.querySelector(".detalhes").textContent =
      `${formatarDuracao(duracao)} · ${etapas} ${etapas === 1 ? "etapa" : "etapas"}`;
    item.onclick = async () => {
      await api().selecionar(nome);
      marcarSelecionada(nome);
    };
    return item;
  }));
  marcarSelecionada(selecionada);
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

/** Chamada pelo Python. Os eventos estão descritos em App. */
function aoNotificar(evento, dados) {
  if (evento === "aviso") avisar(dados);
  if (evento === "fim" && dados.aviso) avisar(dados.aviso);
  if (evento === "fim" && dados.nomear) nomear();
}

async function iniciar() {
  const atalhos = await api().atalhos();
  $("#gravar .tecla").textContent = atalhos.gravar.nome;
  $("#executar .tecla").textContent = atalhos.executar.nome;
  carregar();
}

let fimDaRolagem;
addEventListener("scroll", () => {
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
