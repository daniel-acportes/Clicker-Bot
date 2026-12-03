const $ = (seletor) => document.querySelector(seletor);
const api = () => window.pywebview.api;

let fimDoAviso;
function avisar(texto, perigo = false) {
  const aviso = $("#aviso");
  aviso.querySelector(".icone").textContent = perigo ? "error" : "info";
  aviso.querySelector(".texto").textContent = texto;
  aviso.classList.toggle("perigo", perigo);
  aviso.classList.add("visivel");
  clearTimeout(fimDoAviso);
  fimDoAviso = setTimeout(() => aviso.classList.remove("visivel"), 6000);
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

if (window.pywebview?.api?.listar) carregar();
else addEventListener("pywebviewready", carregar);
