/** Pede o nome ou a substituição da gravação que acabou de ser feita; cancelar só descarta depois de confirmar. */
async function concluirGravacao(modal) {
  while (await abrir(modal) !== "ok") {
    if (await abrir($("#descartar")) === "ok") return api().descartar();
  }
  trocarAba("gravacoes"); // salvar leva à lista, onde a gravação aparece
  carregar();
  marcarSelecionada("#lista-fluxos", null); // a gravação ficou selecionada no lugar do fluxo
}

function nomear() {
  $("#nomear input").value = "";
  return concluirGravacao($("#nomear"));
}

async function regravar(nome) {
  const motivo = await api().regravar(nome);
  if (motivo) avisar(motivo, true);
}

function substituir(nome) {
  $("#substituir .alvo").textContent = nome;
  return concluirGravacao($("#substituir"));
}

$("#substituir form").onsubmit = async (evento) => {
  evento.preventDefault();
  const modal = $("#substituir");
  const motivo = await api().substituir();
  if (motivo) recusar(modal, motivo);
  else modal.close("ok");
};

$("#nomear form").onsubmit = async (evento) => {
  evento.preventDefault();
  const modal = $("#nomear");
  const motivo = await api().salvar(evento.target.nome.value);
  if (motivo) recusar(modal, motivo);
  else modal.close("ok");
};

const modalEditar = $("#editar"), formEditar = $("#editar form");

async function editarGravacao(nome) {
  const campo = formEditar.nome;
  modalEditar.dataset.nome = nome;
  campo.value = nome;
  const { icone, particao } = $(`#lista .gravacao[data-nome="${CSS.escape(nome)}"]`).dataset;
  seletorEditar.definir(icone);
  particaoEditar.definir("gravacao", particao || null);
  const fechou = abrir(modalEditar);
  campo.select();
  const resultado = await fechou;
  if (resultado === "regravar") return regravar(nome); // o que foi mudado na janela fica de fora
  if (resultado !== "ok") return;
  const antes = posicoes($("#lista")), novo = modalEditar.dataset.novo;
  antes.set(novo, antes.get(nome));
  if (novo !== nome) antes.delete(nome);
  await carregar(antes);
  carregarFluxos(posicoes($("#lista-fluxos"))); // os fluxos que a usam têm o nome novo
  $(`#lista .gravacao[data-nome="${CSS.escape(novo)}"] .selecionar`)?.focus({ preventScroll: true });
}

formEditar.onsubmit = async (evento) => {
  evento.preventDefault();
  const novo = formEditar.nome.value.trim();
  const motivo = await api().renomear(modalEditar.dataset.nome, novo, seletorEditar.valor, particaoEditar.valor);
  if (motivo) recusar(modalEditar, motivo);
  else {
    modalEditar.dataset.novo = novo;
    modalEditar.close("ok");
  }
};
modalEditar.querySelector(".regravar").onclick = () => modalEditar.close("regravar");

$("#gravar").onclick = () => api().gravar();

const PADRAO = { velocidade: 1, ciclos: null };
let repeticaoDeFluxo = false; // o popup está aberto para um fluxo: só a repetição

function mostrarVelocidade() {
  const campo = $("#velocidade");
  const { min, max } = campo;
  campo.style.setProperty("--p", `${(campo.value - min) / (max - min) * 100}%`);
  $("#ajustes output").textContent = `${String(Number(campo.value)).replace(".", ",")}×`;
}

const formulario = $("#ajustes form");

function mostrarRepeticao() {
  $("#ajustes .ciclos").inert = formulario.modo.value !== "numero";
  $("#ajustes .limite").inert = formulario.modo.value !== "tempo";
}

function preencher({ velocidade, ciclos, tempo = null }) {
  formulario.velocidade.value = velocidade ?? 1;
  formulario.ciclos.value = ciclos ?? "";
  formulario.modo.value = tempo !== null ? "tempo" : ciclos === null ? "parar" : "numero";
  mostrarTempo(formulario, tempo ?? 60);
  mostrarVelocidade();
  mostrarRepeticao();
}

$("#velocidade").oninput = mostrarVelocidade;
for (const radio of formulario.modo) {
  radio.onchange = () => {
    mostrarRepeticao();
    if (!formulario.ciclos.value) formulario.ciclos.value = 1;
  };
}
$("#ajustes .restaurar").onclick = () => preencher(repeticaoDeFluxo ? { ciclos: 1 } : PADRAO);

formulario.onsubmit = async (evento) => {
  evento.preventDefault();
  const modal = $("#ajustes");
  const ciclos = formulario.modo.value === "numero" ? Number(formulario.ciclos.value) : null;
  const tempo = formulario.modo.value === "tempo" ? tempoDe(formulario) : null;
  const motivo = await (repeticaoDeFluxo ? api().salvar_repeticao(ciclos, tempo) : api().salvar_ajustes(Number(formulario.velocidade.value), ciclos, tempo));
  if (motivo) recusar(modal, motivo);
  else modal.close("ok");
};

async function executar() {
  const ajustes = await api().ajustes();
  // Sem ajustes (nada selecionado, gravando ou executando), o App avisa ou para.
  if (!ajustes) return api().executar();
  repeticaoDeFluxo = "repeticao" in ajustes;
  const modal = $("#ajustes");
  modal.querySelector(".verbo").textContent = repeticaoDeFluxo ? "Executar fluxo" : "Executar gravação";
  Object.assign(modal.querySelector(".alvo-titulo"), { textContent: ajustes.nome, title: ajustes.nome }); // a reticência esconde o resto
  modal.querySelector(".rotulo-ciclos").textContent = repeticaoDeFluxo ? "Quantidade de repetições" : "Quantidade de ciclos";
  modal.querySelector(".linha").hidden = $("#velocidade").hidden = repeticaoDeFluxo;
  preencher(repeticaoDeFluxo ? { ciclos: ajustes.repeticao, tempo: ajustes.tempo } : ajustes);
  if (await abrir($("#ajustes")) === "ok") api().executar();
}

/** O fluxo parou no meio da última vez: Esc, × e clique fora fecham sem executar. */
async function perguntarPonto({ nome, gravacao, total, blocos }) {
  const modal = $("#parada");
  if (modal.open) return;
  const onde = `${blocos ? "no bloco" : "na gravação"} ${gravacao} de ${total}`; // `blocos`: o fluxo tem ações, não só gravações
  modal.querySelector(".pergunta").textContent = `O fluxo "${nome}" parou ${onde}.`;
  modal.querySelector(".continuar").textContent = `Continuar ${blocos ? "do bloco" : "da gravação"} ${gravacao} de ${total}`;
  const escolha = await abrir(modal);
  if (escolha) api().executar(escolha === "continuar");
}

$("#executar").onclick = executar;
