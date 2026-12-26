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
  modal.encerrar?.(); // o "close" da abertura anterior ainda não chegou: ela responde já, antes de o valor ser apagado
  modal.returnValue = "";
  const erro = modal.querySelector(".erro");
  if (erro) erro.hidden = true;
  modal.showModal();
  return new Promise((fechou) => {
    const aoFechar = () => modal.open || modal.encerrar?.(); // aberto de novo: o aviso atrasado é da vez anterior
    modal.encerrar = () => {
      modal.removeEventListener("close", aoFechar);
      modal.encerrar = null;
      fechou(modal.returnValue);
    };
    modal.addEventListener("close", aoFechar);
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

/* seletor de ícone: a grade mostra um lote dos ~4300 ícones e carrega mais ao rolar */
const LOTE = 84; // múltiplo das 7 colunas
let catalogo = null; // { ordem: nomes (os mais comuns primeiro), termos: nome -> palavras em português sem acento }
const semAcento = (texto) => texto.normalize("NFD").replace(/\p{M}/gu, "").toLowerCase();

/* busca por nome e filtro de partição das listas de opções (montador de fluxo e exportação): só escondem opções */
const SEM_PARTICAO = " sem"; // nenhum nome de partição começa com espaço
/** Mostra só as `ofertas` ({ opcao, nome (sem acento), particao }) que servem à busca e à partição; devolve se sobrou alguma. */
function filtrarOfertas(ofertas, busca, particao) {
  const q = semAcento(busca.trim());
  let achou = false;
  for (const o of ofertas) {
    o.opcao.hidden = !(o.nome.includes(q) && (!particao || (particao === SEM_PARTICAO ? !o.particao : o.particao === particao)));
    achou ||= !o.opcao.hidden;
  }
  return achou;
}

async function catalogoDeIcones() {
  if (!catalogo) {
    const { nomes, termos } = await api().icones();
    catalogo = {
      ordem: [...Object.keys(termos), ...nomes.filter((nome) => !(nome in termos))],
      termos: Object.fromEntries(Object.entries(termos).map(([nome, texto]) => [nome, semAcento(texto)])),
    };
  }
  return catalogo;
}

/** Nomes em inglês de toda a fonte ou termos em português dos comuns; o que bate exato vem antes do que só contém. */
function buscarIcones({ ordem, termos }, texto) {
  const q = semAcento(texto.trim());
  if (!q) return ordem;
  const nome = q.replaceAll(" ", "_");
  const palavras = (n) => termos[n]?.split(" ") ?? [];
  const peso = (n) => n === nome || palavras(n).includes(q) ? 0 : n.startsWith(nome) || palavras(n).some((p) => p.startsWith(q)) ? 1 : 2;
  return ordem.filter((n) => n.includes(nome) || termos[n]?.includes(q))
    .map((n) => [peso(n), n]).sort((a, b) => a[0] - b[0]).map(([, n]) => n);
}

/** Põe o seletor de ícone (busca, prévia e grade) em `raiz`. `valor` é o ícone escolhido; `definir` o troca e limpa a busca. */
function criarSeletor(raiz) {
  raiz.innerHTML = `<fieldset class="seletor-icone">
    <legend>Ícone</legend>
    <div class="busca">
      <span class="previa" aria-hidden="true"><span class="icone"></span></span>
      <input type="search" aria-label="Buscar ícone" placeholder="Buscar ícone: casa, planilha…" autocomplete="off" spellcheck="false">
    </div>
    <div class="grade rolavel" role="group" aria-label="Ícones"></div>
    <p class="dica sem-icones" hidden>Nenhum ícone com esse nome.</p>
  </fieldset>`;
  const campo = raiz.querySelector("input"), grade = raiz.querySelector(".grade");
  const previa = raiz.querySelector(".previa .icone"), vazio = raiz.querySelector(".sem-icones");
  let escolhido = null, resultados = [], mostrados = 0, versao = 0;

  /** O ícone escolhido (se está à mostra) é a única parada do Tab; senão, o primeiro. */
  function marcar() {
    const celulas = [...grade.children];
    for (const c of celulas) c.setAttribute("aria-pressed", c.dataset.nome === escolhido);
    const parada = celulas.find((c) => c.dataset.nome === escolhido) ?? celulas[0];
    for (const c of celulas) c.tabIndex = c === parada ? 0 : -1;
  }

  function maisIcones() {
    const lote = resultados.slice(mostrados, mostrados + LOTE);
    mostrados += lote.length;
    grade.append(...lote.map((nome) => {
      const celula = document.createElement("button");
      celula.type = "button";
      celula.className = "ic";
      celula.dataset.nome = celula.title = nome;
      celula.setAttribute("aria-label", nome);
      celula.innerHTML = '<span class="icone" aria-hidden="true"></span>';
      celula.firstChild.textContent = nome;
      celula.onclick = () => {
        escolhido = previa.textContent = nome;
        marcar();
      };
      return celula;
    }));
    marcar();
  }

  async function mostrar() {
    const minha = ++versao;
    let lista = [];
    try { lista = buscarIcones(await catalogoDeIcones(), campo.value); } catch { /* sem a lista: a janela segue com o ícone atual */ }
    if (minha !== versao) return;
    // sem busca, o ícone atual vai à frente: assim aparece escolhido mesmo sendo um dos raros
    if (escolhido && !campo.value.trim() && lista.length) lista = [escolhido, ...lista.filter((nome) => nome !== escolhido)];
    resultados = lista;
    mostrados = 0;
    grade.replaceChildren();
    grade.scrollTop = 0;
    maisIcones();
    vazio.hidden = lista.length > 0 || !campo.value.trim();
  }

  campo.oninput = mostrar;
  campo.onkeydown = (evento) => { if (evento.key === "Enter") evento.preventDefault(); }; // não salva a janela
  grade.onscroll = () => {
    if (mostrados < resultados.length && grade.scrollTop + grade.clientHeight >= grade.scrollHeight - 120) maisIcones();
  };
  grade.onkeydown = (evento) => {
    const colunas = getComputedStyle(grade).gridTemplateColumns.split(" ").length;
    const passo = { ArrowRight: 1, ArrowLeft: -1, ArrowDown: colunas, ArrowUp: -colunas }[evento.key];
    const i = [...grade.children].indexOf(document.activeElement);
    if (!passo || i < 0) return;
    evento.preventDefault();
    if (i + passo >= grade.children.length && mostrados < resultados.length) maisIcones();
    grade.children[Math.max(0, Math.min(i + passo, grade.children.length - 1))].focus();
  };
  return {
    get valor() { return escolhido; },
    definir(icone) {
      escolhido = previa.textContent = icone;
      campo.value = "";
      return mostrar();
    },
  };
}


const semMovimento = matchMedia("(prefers-reduced-motion: reduce)");
const ms = (duracao) => (semMovimento.matches ? 0 : duracao);

/** Anima a saída de um elemento antes de tirá-lo (DESIGN.md §2: tudo que entra anima a saída). */
async function sumir(elemento) {
  if (!semMovimento.matches) {
    await elemento.animate({ opacity: [1, 0], transform: ["none", "translateY(10px) scale(.96)"] }, { duration: 220, easing: "ease-in" }).finished.catch(() => {});
  }
  elemento.remove();
}

