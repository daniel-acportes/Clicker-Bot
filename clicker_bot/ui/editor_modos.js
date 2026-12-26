/* os modos do bloco AI: a lista com os do app e os que o usuário salvou, a troca e o "Salvar como modo". O bloco guarda uma cópia: mudar um modo não o altera */
const modoAi = $("#modo-ai"), listaDeModos = $("#lista-de-modos"), modalTrocarModo = $("#trocar-modo"), modalNomearModo = $("#nomear-modo");
let modosSalvos = [];

async function lerModos() {
  const { modos, aviso } = await api().modos_salvos();
  modosSalvos = modos;
  if (aviso) avisar(aviso, true);
  if (!listaDeModos.hidden) desenharModos();
}

function mostrarModo(b) {
  modoAi.querySelector("span").textContent = MODOS_DA_AI[b.modo].nome;
  abrirModos(false);
}

function abrirModos(aberta) {
  listaDeModos.hidden = !aberta;
  modoAi.setAttribute("aria-expanded", String(aberta));
  if (aberta) desenharModos();
}
modoAi.onclick = () => abrirModos(listaDeModos.hidden);

function desenharModos() {
  const atual = bloco(selecionado)?.modo;
  const linha = (nome, detalhe, escolher) => {
    const div = document.createElement("div"), botao = document.createElement("button");
    div.className = "modo-da-lista";
    botao.type = "button";
    botao.className = "escolher-modo";
    botao.append(Object.assign(document.createElement("span"), { textContent: nome }));
    if (detalhe) botao.append(Object.assign(document.createElement("span"), { className: "dica", textContent: detalhe }));
    botao.onclick = () => {
      abrirModos(false);
      if (escolher) escolher();
    };
    div.append(botao);
    return div;
  };
  listaDeModos.replaceChildren(
    ...Object.entries(MODOS_DA_AI).map(([modo, { nome }]) => {
      const div = linha(nome, "", modo !== atual && (() => trocarDeModo(nome, doModo(modo))));
      if (modo === atual) div.firstElementChild.setAttribute("aria-current", "true");
      return div;
    }),
    ...modosSalvos.map(({ nome, modo }) => {
      const div = linha(nome, `salvo · ${MODOS_DA_AI[modo].nome}`, () => usarModoSalvo(nome)), mais = document.createElement("button");
      Object.assign(mais, { type: "button", className: "acao-variavel mais-modo icone", textContent: "more_horiz" });
      mais.setAttribute("aria-label", `Ações do modo ${nome}`);
      mais.setAttribute("aria-haspopup", "menu");
      mais.setAttribute("aria-expanded", "false");
      mais.onclick = () => abrirMenu(mais, [
        { icone: "edit", titulo: "Renomear modo", acao: () => renomearModo(nome) },
        { icone: "delete", titulo: "Apagar modo", acao: () => apagarModo(nome), destrutiva: true },
      ]);
      div.append(mais);
      return div;
    }),
  );
}

async function usarModoSalvo(nome) {
  const r = await api().usar_modo(nome, estado.variaveis, bloco(selecionado).ler);
  if (typeof r !== "string") return trocarDeModo(nome, r.campos, r.novas, r.trocadas);
  avisar(r, true);
  lerModos();
}

/** Põe os `campos` do modo `nome` no bloco e cria as variáveis `novas`. Pergunta antes se há o que perder ou o que criar. */
async function trocarDeModo(nome, campos, novas = [], trocadas = {}) {
  const b = bloco(selecionado), inicial = doModo(b.modo);
  const editado = Object.keys(inicial).some((k) => JSON.stringify(b[k]) !== JSON.stringify(inicial[k]));
  if (editado || novas.length) {
    modalTrocarModo.classList.toggle("perigo", editado);
    modalTrocarModo.querySelector("p").textContent = [
      editado && `O que você escreveu e escolheu neste bloco será trocado pelo do modo “${nome}”. O texto a ler e os blocos dos ramos ficam.`,
      novas.length && `O modo “${nome}” usa variáveis que este fluxo não tem. Elas serão criadas:`,
    ].filter(Boolean).join(" ");
    modalTrocarModo.querySelector(".variaveis-do-modo").replaceChildren(...novas.map((v) => linhaDeVariavel(v.nome, "", novas, trocadas)));
    if (await abrir(modalTrocarModo) !== "ok" || bloco(selecionado) !== b) return;
  }
  estado.variaveis.push(...novas);
  ajustar({ opcoes: undefined, ...campos });
  mostrarAi(b);
  notar(); // depois da pergunta, nenhum evento da página avisa o desfazer
  modoAi.focus();
}
modalTrocarModo.querySelector("form").onsubmit = (evento) => { evento.preventDefault(); modalTrocarModo.close("ok"); };

/* o nome do modo, para salvar e para renomear: `enviar(nome, substituir)` devolve o motivo da recusa ou {"existe"}, que pede para confirmar */
async function nomearModo(titulo, botao, dica, inicial, enviar) {
  const campo = modalNomearModo.querySelector("input"), erro = modalNomearModo.querySelector(".erro"), principal = modalNomearModo.querySelector(".principal"), nota = modalNomearModo.querySelector(".dica");
  let substituir = false;
  const recomecar = () => {
    substituir = false;
    principal.textContent = botao;
    nota.textContent = dica;
    erro.hidden = true;
  };
  modalNomearModo.querySelector("h2").textContent = titulo;
  campo.value = inicial;
  campo.oninput = recomecar;
  recomecar();
  modalNomearModo.querySelector("form").onsubmit = async (evento) => {
    evento.preventDefault();
    const r = await enviar(campo.value, substituir);
    if (r?.existe) {
      substituir = true;
      principal.textContent = "Substituir";
      nota.textContent = `Já existe um modo chamado ${r.existe}. Substituir troca o que ele guarda; os blocos que partiram dele não mudam.`;
    } else if (r) Object.assign(erro, { textContent: r, hidden: false });
    else modalNomearModo.close("ok");
  };
  const deu = await abrir(modalNomearModo) === "ok";
  if (deu) await lerModos();
  return deu;
}

$("#salvar-modo").onclick = async () => {
  const b = semIds(bloco(selecionado));
  const salvo = await nomearModo("Salvar como modo", "Salvar", "O modo aparece na lista de modos de qualquer fluxo. Ele não guarda qual variável a AI lê.", "", (nome, substituir) => api().salvar_modo(nome, b, estado.variaveis, substituir));
  if (salvo) avisar("Modo salvo.");
};
const renomearModo = (nome) => nomearModo("Renomear modo", "Renomear", "Os blocos que partiram deste modo não mudam.", nome, (novo) => api().renomear_modo(nome, novo));
async function apagarModo(nome) {
  modalApagarDecisao.querySelector("h2").textContent = "Apagar o modo";
  modalApagarDecisao.querySelector("p").textContent = `O modo “${nome}” sai da lista. Os blocos que partiram dele não mudam.`;
  if (await abrir(modalApagarDecisao) !== "ok") return;
  const motivo = await api().apagar_modo(nome);
  if (motivo) avisar(motivo, true);
  await lerModos();
}
