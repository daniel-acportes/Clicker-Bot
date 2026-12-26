/* o bloco AI: o modo, o texto a ler, o contexto, as variáveis da resposta com a descrição de cada uma o prazo, o raciocínio e a conferência */
const lerAi = $("#ler-ai"), contextoAi = $("#contexto-ai"), respostasAi = $("#respostas-ai"), prazoAi = $("#prazo-ai"), novaResposta = $("#nova-resposta");
const raciocinioAi = $("#raciocinio-ai"), conferirAi = $("#conferir-ai"), naDuvidaAi = document.querySelectorAll("[name=na-duvida]");
const abreviacoesAi = $("#abreviacoes-ai");
const MAX_RESPOSTAS = 10;
/* De onde cada modo parte: o que ele preenche no bloco, que depois se edita à vontade. */
const MODOS_DA_AI = {
  livre: { nome: "Livre", contexto: "", resposta: [{ variavel: null, descricao: "" }] },
  escolha: {
    nome: "Múltipla escolha",
    contexto: `Você lê a transcrição de uma questão de múltipla escolha. Escolha a opção que atende ao que é pedido, e não a que só repete as palavras do enunciado. Uma opção como "outro valor" é a certa quando nenhuma outra bate com o resultado.`,
    resposta: [{ variavel: null, recebe: "texto" }],
    opcoes: null, // quantas a questão tem; null: "Não sei"
  },
  calculo: {
    nome: "Texto em cálculo",
    contexto: `Você lê um enunciado e o transforma na conta que dá a resposta pedida.`,
    resposta: [{ variavel: null }],
    raciocinio: true, // medido: com ele o 4B acerta mais contas, e o 9B, as mesmas
    abreviacoes: true,
  },
  tela: {
    nome: "Que tela é esta?",
    contexto: `O texto foi lido de uma tela. Diga que tela é esta:
- questão: traz uma pergunta com opções para escolher
- pede valor: pede para digitar ou preencher um número, um valor ou um texto
- terminou: diz que acabou, mostra o resultado ou agradece
- outra: nenhuma das anteriores`,
    resposta: [{ variavel: null, descricao: "que tela é esta", valores: ["questão", "pede valor", "terminou", "outra"] }],
  },
};
/** O que uma variável da Múltipla escolha recebe. */
const RECEBE_NA_ESCOLHA = { texto: "O texto da opção", posicao: "A posição (1 é a primeira)", rotulo: "A letra ou o número que aparece" };
/** O que o `modo` põe no bloco: tudo menos o texto a ler e os ramos. */
const doModo = (modo) => {
  const { nome, ...campos } = MODOS_DA_AI[modo];
  return structuredClone({ modo, prazo: 300, raciocinio: false, conferir: true, na_duvida: "duvida", abreviacoes: false, opcoes: undefined, ...campos });
};
const novaAi = () => ({ tipo: "ai", ler: null, ...doModo("livre"), respondeu: [], duvida: [] });
const modoAi = $("#modo-ai"), modalTrocarModo = $("#trocar-modo");
const opcoesAi = $("#opcoes-ai");
opcoesAi.append(new Option("Não sei", ""), ...[2, 3, 4, 5, 6, 7, 8, 9, 10].map((n) => new Option(n, n)));
opcoesAi.onchange = () => ajustar({ opcoes: Number(opcoesAi.value) || null });
modoAi.append(...Object.entries(MODOS_DA_AI).map(([modo, { nome }]) => new Option(nome, modo)));

/** As opções de um seletor de variáveis: as que `serve` aceita e a escolhida, mesmo que não sirva mais (o App recusa ao salvar, dizendo por quê). */
function oferecerVariaveis(campo, escolhida, serve) {
  const nomes = estado.variaveis.filter(serve).map((v) => v.nome);
  if (escolhida && !nomes.includes(escolhida)) nomes.push(escolhida);
  campo.replaceChildren(new Option("Escolha a variável", ""), ...nomes.map((n) => new Option(n, n)));
  campo.value = escolhida ?? "";
}

function mostrarAi(b) {
  modoAi.value = b.modo;
  painel.querySelector(".tipo").textContent = MODOS_DA_AI[b.modo].nome;
  oferecerVariaveis(lerAi, b.ler, (v) => v.tipo === "string" && !ehArray(v));
  contextoAi.value = b.contexto;
  prazoAi.value = b.prazo / 60;
  $("#sugerir-ai").hidden = b.modo !== "livre";
  $("#da-escolha-ai").hidden = b.modo !== "escolha";
  opcoesAi.value = b.opcoes ?? "";
  raciocinioAi.checked = b.raciocinio;
  abreviacoesAi.checked = b.abreviacoes;
  $("#da-conta-ai").hidden = b.modo !== "calculo";
  mostrarConferencia(b);
  mostrarRespostas(b);
  mostrarTeste();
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
      <label class="rotulo-campo o-que-recebe" hidden>O que guardar<select class="campo" aria-label="O que guardar"></select></label>
      <label class="rotulo-campo variavel-da-resposta">Variável que recebe<select class="campo" aria-label="Variável que recebe"></select></label>
      <label class="rotulo-campo descricao-da-resposta">O que entra nela<input type="text" class="campo" maxlength="200" autocomplete="off" spellcheck="false" placeholder="Exemplo: o nome da loja"></label>
      <label class="rotulo-campo valores-da-resposta">Valores possíveis<textarea class="campo" rows="4" spellcheck="false" aria-label="Valores possíveis" placeholder="Opcional: de 2 a 10, um por linha"></textarea></label>`;
    const [variavel, descricao, valores, tirar] = [".variavel-da-resposta select", "input", "textarea", ".remover-condicao"].map((s) => div.querySelector(s));
    const naEscolha = b.modo === "escolha", soTexto = b.modo === "calculo", recebe = div.querySelector(".o-que-recebe select");
    const mudar = (campo) => ajustar({ resposta: bloco(selecionado).resposta.map((o, n) => (n === i ? { ...o, ...campo } : o)) });
    const oferecer = (escolhida) => oferecerVariaveis(variavel, escolhida, (v) => v.regra === "fixo" && (soTexto || naEscolha && recebe.value !== "posicao" ? v.tipo === "string" : !naEscolha || ehNumero(v.tipo)));
    recebe.append(...Object.entries(RECEBE_NA_ESCOLHA).map(([valor, nome]) => new Option(nome, valor)));
    recebe.value = r.recebe ?? "";
    recebe.parentElement.hidden = !naEscolha;
    div.querySelector(".descricao-da-resposta").hidden = naEscolha || soTexto;
    recebe.onchange = () => {
      const antes = variavel.value;
      oferecer(null);
      variavel.value = [...variavel.options].some((o) => o.value === antes) ? antes : ""; // a posição é um número, e os outros, um texto
      mudar({ recebe: recebe.value, variavel: variavel.value || null });
    };
    oferecer(r.variavel);
    const tipo = () => estado.variaveis.find((v) => v.nome === variavel.value)?.tipo;
    const mostrarValores = () => { valores.parentElement.hidden = naEscolha || soTexto || tipo() !== "string" && !valores.value; };
    valores.value = (r.valores ?? []).join("\n");
    valores.oninput = () => {
      const linhas = valores.value.split("\n").map((l) => l.trim()).filter(Boolean);
      mudar({ valores: linhas.length ? linhas : undefined });
    };
    mostrarValores();
    variavel.onchange = () => {
      const semLista = tipo() && tipo() !== "string"; // só um texto tem valores possíveis
      if (semLista) valores.value = "";
      mudar({ variavel: variavel.value || null, ...(semLista ? { valores: undefined } : {}) });
      mostrarValores();
    };
    descricao.value = r.descricao ?? "";
    descricao.oninput = () => mudar({ descricao: descricao.value });
    tirar.hidden = b.resposta.length === 1;
    tirar.onclick = () => {
      ajustar({ resposta: bloco(selecionado).resposta.filter((_, n) => n !== i) });
      mostrarRespostas(bloco(selecionado));
      respostasAi.querySelectorAll(".variavel-da-resposta select")[Math.max(0, i - 1)].focus();
    };
    return div;
  }));
  novaResposta.hidden = b.modo === "calculo" || b.resposta.length >= MAX_RESPOSTAS;
}

modoAi.onchange = async () => {
  const b = bloco(selecionado), novo = modoAi.value, inicial = doModo(b.modo);
  if (Object.keys(inicial).some((k) => JSON.stringify(b[k]) !== JSON.stringify(inicial[k]))) {
    modoAi.value = b.modo; // enquanto não confirmar, o modo é o de antes
    modalTrocarModo.querySelector("p").textContent = `O que você escreveu e escolheu neste bloco será trocado pelo do modo “${MODOS_DA_AI[novo].nome}”. O texto a ler e os blocos dos ramos ficam.`;
    if (await abrir(modalTrocarModo) !== "ok" || bloco(selecionado) !== b) return;
  }
  ajustar(doModo(novo));
  mostrarAi(b);
  notar(); // depois da pergunta, nenhum evento da página avisa o desfazer
};
modalTrocarModo.querySelector("form").onsubmit = (evento) => { evento.preventDefault(); modalTrocarModo.close("ok"); };
lerAi.onchange = () => ajustar({ ler: lerAi.value || null });
contextoAi.oninput = () => ajustar({ contexto: contextoAi.value });
novaResposta.onclick = () => {
  const b = bloco(selecionado), livre = Object.keys(RECEBE_NA_ESCOLHA).find((k) => !b.resposta.some((r) => r.recebe === k)) ?? "texto";
  ajustar({ resposta: [...b.resposta, { variavel: null, ...(b.modo === "escolha" ? { recebe: livre } : { descricao: "" }) }] });
  mostrarRespostas(bloco(selecionado));
  respostasAi.lastElementChild.querySelector(".variavel-da-resposta select").focus();
};
raciocinioAi.onchange = () => ajustar({ raciocinio: raciocinioAi.checked });
abreviacoesAi.onchange = () => ajustar({ abreviacoes: abreviacoesAi.checked });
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
