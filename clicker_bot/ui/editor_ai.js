/* o bloco AI: o texto a ler, o contexto, as variáveis da resposta com a descrição de cada uma o prazo, o raciocínio e a conferência */
const lerAi = $("#ler-ai"), contextoAi = $("#contexto-ai"), respostasAi = $("#respostas-ai"), prazoAi = $("#prazo-ai"), novaResposta = $("#nova-resposta");
const raciocinioAi = $("#raciocinio-ai"), conferirAi = $("#conferir-ai"), naDuvidaAi = document.querySelectorAll("[name=na-duvida]");
const MAX_RESPOSTAS = 10;
const novaAi = () => ({ tipo: "ai", modo: "livre", ler: null, contexto: "", resposta: [{ variavel: null, descricao: "" }], prazo: 300, raciocinio: false, conferir: true, na_duvida: "duvida", respondeu: [], duvida: [] });

/** As opções de um seletor de variáveis: as que `serve` aceita e a escolhida, mesmo que não sirva mais (o App recusa ao salvar, dizendo por quê). */
function oferecerVariaveis(campo, escolhida, serve) {
  const nomes = estado.variaveis.filter(serve).map((v) => v.nome);
  if (escolhida && !nomes.includes(escolhida)) nomes.push(escolhida);
  campo.replaceChildren(new Option("Escolha a variável", ""), ...nomes.map((n) => new Option(n, n)));
  campo.value = escolhida ?? "";
}

function mostrarAi(b) {
  oferecerVariaveis(lerAi, b.ler, (v) => v.tipo === "string" && !ehArray(v));
  contextoAi.value = b.contexto;
  prazoAi.value = b.prazo / 60;
  raciocinioAi.checked = b.raciocinio;
  mostrarConferencia(b);
  mostrarRespostas(b);
}

function mostrarConferencia(b) {
  conferirAi.checked = b.conferir;
  $("#na-duvida-ai").hidden = !b.conferir;
  for (const r of naDuvidaAi) r.checked = r.value === b.na_duvida;
}

function mostrarRespostas(b) {
  respostasAi.replaceChildren(...b.resposta.map((r, i) => {
    const div = document.createElement("div");
    div.className = "condicao";
    div.innerHTML = `<div class="cabeca-condicao"><span class="tipo-condicao"><span class="icone" aria-hidden="true">data_object</span>Resposta ${i + 1}</span>
        <button type="button" class="remover-condicao icone" aria-label="Tirar a resposta ${i + 1}">close</button></div>
      <label class="rotulo-campo">Variável que recebe<select class="campo" aria-label="Variável que recebe"></select></label>
      <label class="rotulo-campo">O que entra nela<input type="text" class="campo" maxlength="200" autocomplete="off" spellcheck="false" placeholder="Exemplo: o nome da loja"></label>`;
    const [variavel, descricao, tirar] = ["select", "input", ".remover-condicao"].map((s) => div.querySelector(s));
    const mudar = (campo) => ajustar({ resposta: bloco(selecionado).resposta.map((o, n) => (n === i ? { ...o, ...campo } : o)) });
    oferecerVariaveis(variavel, r.variavel, (v) => v.tipo === "string" && v.regra === "fixo");
    variavel.onchange = () => mudar({ variavel: variavel.value || null });
    descricao.value = r.descricao;
    descricao.oninput = () => mudar({ descricao: descricao.value });
    tirar.hidden = b.resposta.length === 1;
    tirar.onclick = () => {
      ajustar({ resposta: bloco(selecionado).resposta.filter((_, n) => n !== i) });
      mostrarRespostas(bloco(selecionado));
      respostasAi.querySelectorAll("select")[Math.max(0, i - 1)].focus();
    };
    return div;
  }));
  novaResposta.hidden = b.resposta.length >= MAX_RESPOSTAS;
}

lerAi.onchange = () => ajustar({ ler: lerAi.value || null });
contextoAi.oninput = () => ajustar({ contexto: contextoAi.value });
novaResposta.onclick = () => {
  ajustar({ resposta: [...bloco(selecionado).resposta, { variavel: null, descricao: "" }] });
  mostrarRespostas(bloco(selecionado));
  respostasAi.lastElementChild.querySelector("select").focus();
};
raciocinioAi.onchange = () => ajustar({ raciocinio: raciocinioAi.checked });
conferirAi.onchange = () => {
  ajustar({ conferir: conferirAi.checked });
  mostrarConferencia(bloco(selecionado));
};
for (const r of naDuvidaAi) r.onchange = () => ajustar({ na_duvida: r.value });
prazoAi.oninput = () => {
  const n = Math.round(Number(prazoAi.value));
  if (dentro(prazoAi, n)) ajustar({ prazo: n * 60 });
};
prazoAi.onblur = () => {
  const b = bloco(selecionado);
  if (b?.tipo === "ai") prazoAi.value = b.prazo / 60;
};
