/* editor de fluxos (janela própria). Fala com o mesmo App da janela principal; base.js e aparencia.js são os mesmos dela.
   Este é o começo: as constantes e o estado. O resto são os editor_*.js, que o editor.html carrega depois dele, na ordem. */
const campoNome = $("#nome-fluxo"), fila = $("#fila"), painel = $("#painel"), area = $("#area"), mundo = $("#mundo"), marcador = $("#marcador-bloco");
const botaoMais = $("#novo-bloco"), torre = $("#torre"), menu = $("#menu"), painelVariaveis = $("#painel-variaveis");
const modalApagarDecisao = $("#apagar-decisao");
const modalIcone = $("#icone"), modalFechar = $("#fechar-editor"), modalDescartar = $("#descartar-editor");
const seletorIcone = criarSeletor($("#icone [data-seletor-icone]"));
const FILAS = ["entao", "senao", "respondeu", "duvida", "blocos"]; // onde um bloco guarda os blocos de dentro: os ramos da decisão e do AI e o corpo do laço
const RAMOS = { decisao: [["entao", "ENTÃO"], ["senao", "SENÃO"]], ai: [["respondeu", "RESPONDEU"], ["duvida", "EM DÚVIDA"]] }; // os blocos com ramos
const ICONE_DO_BLOCO = { gravacao: "ads_click", decisao: "call_split", ai: "neurology", repetir: "repeat", repetir_ate: "autorenew", clique: "mouse", clicar_em: "touch_app", teclas: "keyboard", texto: "text_fields", esperar: "timer", rolar: "swap_vert", print: "screenshot_monitor", transcrever: "document_scanner", calcular: "calculate", proximo: "skip_next", fluxo: "account_tree" };
// As ações da torre: título do cartão, o nome na torre e o bloco novo (que salvar recusa enquanto estiver incompleto).
const ACOES = {
  clique: { titulo: "Clique", oferta: "Clique", novo: () => ({ tipo: "clique", botao: "left", duplo: false, x: null, y: null }) },
  clicar_em: { titulo: "Clicar em", oferta: "Clicar em", novo: () => ({ tipo: "clicar_em", modo: "imagem", x: null, y: null, largura: null, altura: null, referencia: null, semelhanca: 95, botao: "left", duplo: false, prazo: 10 }) },
  teclas: { titulo: "Teclas", oferta: "Combinação de teclas", novo: () => ({ tipo: "teclas", atalho: null }) },
  texto: { titulo: "Digitar", oferta: "Digitar texto", novo: () => ({ tipo: "texto", texto: "" }) },
  esperar: { titulo: "Esperar", oferta: "Esperar", novo: () => ({ tipo: "esperar", segundos: 1 }) },
  rolar: { titulo: "Rolar", oferta: "Rolar", novo: () => ({ tipo: "rolar", direcao: "baixo", cliques: 3 }) },
  print: { titulo: "Print", oferta: "Print guardado", novo: () => ({ tipo: "print" }) },
  transcrever: { titulo: "Transcrever", oferta: "Transcrever", novo: () => ({ tipo: "transcrever", onde: "tela", variavel: null, prazo: 300 }) },
  calcular: { titulo: "Calcular", oferta: "Calcular", novo: () => ({ tipo: "calcular", conta: "", variavel: null }) },
};
// Os laços da torre: "Repetir N vezes" e "Repetir até" (sem condição nem blocos dentro: salvar recusa até o usuário completar).
const LACOS = {
  repetir: { oferta: "Repetir N vezes", novo: () => ({ tipo: "repetir", vezes: 2, blocos: [] }) },
  repetir_ate: { oferta: "Repetir até", novo: () => ({ tipo: "repetir_ate", juncao: "e", condicoes: [], limite: null, blocos: [] }) },
};
const TITULO_DO_LACO = { repetir: "Repetir", repetir_ate: "Repetir até" };
const novaDecisao = () => ({ tipo: "decisao", juncao: "e", condicoes: [], entao: [], senao: [] }); // sem condição: salvar recusa até o usuário adicionar uma
// As condições, por tipo: como aparecem no cartão, os campos do painel, como se ligam a eles e a condição nova (o App recusa a incompleta ao salvar e ao testar).
const OPERADORES = ["=", "≠", "<", ">", "≤", "≥"];
const OPERADORES_DA_STRING = ["=", "≠", "contém"];
const ehNumero = (tipo) => tipo === undefined || tipo === "int" || tipo === "double"; // sem variável escolhida ainda, vale como número
const FORMATOS = { numero: "número", letras: "letras", cientifica: "notação científica", auto: "auto" };
const comoTexto = (v) => Boolean(v?.formato) && v.formato !== "numero"; // fora do Número, o valor é guardado como o usuário escreveu
const mostrarValor = (x) => (typeof x === "string" ? x : numero(x)); // texto, data e hora ficam como o usuário escreveu
const HEX_DE_COR = /^#[0-9A-Fa-f]{6}$/;
let proximaCondicao = 1; // dá a cada condição de cor o seu grupo de botões "Ponto marcado" / "cursor"
const CONDICOES = {
  app: {
    descricao: (c) => (c.app ? `${c.app} ${c.negar ? "não " : ""}aberto` : "Escolha o app"),
    titulo: "App aberto", icone: "apps", nova: () => ({ tipo: "app", app: null, negar: false }),
    html: () => `<label class="rotulo-campo">App<select class="campo"></select></label>`,
    ligar(div, c, mudou) {
      const campo = div.querySelector("select");
      preencherApps(campo, c);
      campo.onchange = () => { c.app = campo.value || null; mudou(); };
    },
  },
  cor: {
    descricao: (c) => {
      const onde = c.onde === "cursor" ? "sob o cursor" : c.x === null ? "(marque o ponto)" : `em ${c.x}, ${c.y}`;
      return `cor ${c.negar ? "não " : ""}${c.cor ?? "?"} ±${c.tolerancia ?? "?"} ${onde}`;
    },
    titulo: "Cor", icone: "palette", nova: () => ({ tipo: "cor", onde: "ponto", x: null, y: null, cor: null, tolerancia: 10, negar: false }),
    html: () => {
      const grupo = `onde-${proximaCondicao++}`;
      return `<div class="campo-ciclos">
          <label class="chip"><input type="radio" name="${grupo}" value="ponto"><span class="icone" aria-hidden="true">my_location</span>Ponto marcado</label>
          <label class="chip"><input type="radio" name="${grupo}" value="cursor"><span class="icone" aria-hidden="true">mouse</span>Onde o cursor estiver</label>
        </div>
        <div class="ponto-da-cor"><output class="campo ponto-clique ponto-cor"></output>
          <button type="button" class="botao escolher-teclas marcar-cor"><span class="icone" aria-hidden="true">my_location</span>Marcar na tela</button></div>
        <label class="rotulo-campo">Cor<input type="text" class="campo cor-hex" maxlength="7" placeholder="#RRGGBB" spellcheck="false" autocomplete="off"></label>
        <label class="rotulo-campo">Tolerância<input type="number" class="campo tolerancia" min="0" max="50" step="1" inputmode="numeric"></label>`;
    },
    ligar(div, c, mudou, b) {
      const hex = div.querySelector(".cor-hex"), tolerancia = div.querySelector(".tolerancia");
      for (const r of div.querySelectorAll("[type=radio]")) {
        r.checked = r.value === c.onde;
        r.onchange = () => {
          if (c.onde === r.value) return;
          c.onde = r.value;
          if (c.onde === "ponto") Object.assign(c, { x: null, y: null });
          else delete c.x, delete c.y;
          mudou();
          mostrarDecisao(b);
        };
      }
      div.querySelector(".ponto-da-cor").hidden = c.onde !== "ponto";
      div.querySelector(".ponto-cor").textContent = c.x === null || c.x === undefined ? "Nenhum ponto marcado" : `X ${c.x} · Y ${c.y}`;
      div.querySelector(".marcar-cor").onclick = () => marcarNaTela(true, (marcado) => {
        const alvo = bloco(b.id);
        if (!alvo?.condicoes.includes(c)) return;
        [c.x, c.y] = marcado.ponto;
        c.cor = marcado.cor ?? c.cor;
        atualizarCartao(cartaoDe(alvo.id), alvo);
        if (selecionado === alvo.id) mostrarDecisao(alvo);
      });
      hex.value = c.cor ?? "";
      tolerancia.value = c.tolerancia ?? "";
      hex.oninput = () => {
        const valor = hex.value.trim();
        c.cor = valor === "" ? null : valor.toUpperCase();
        hex.setAttribute("aria-invalid", String(!HEX_DE_COR.test(valor)));
        mudou();
      };
      tolerancia.oninput = () => { c.tolerancia = tolerancia.value === "" ? null : Number(tolerancia.value); mudou(); };
    },
  },
  imagem: {
    descricao: (c) => {
      const nao = c.negar ? "não " : "", onde = `≥${c.semelhanca ?? "?"}% em ${c.x}, ${c.y}`;
      if ("temporario" in c) return c.temporario && c.x !== null ? `imagem: área ${nao}igual ao print temporário '${c.temporario}' ${onde}` : "imagem (escolha o print temporário e marque a área)";
      if (!c.referencia) return "imagem (marque a área)";
      return (c.modo === "existe" ? `imagem ${nao}existe na área ${onde}` : `área ${nao}igual à referência ${onde}`) + (c.editavel !== undefined ? ` (editável: ${c.editavel})` : "");
    },
    titulo: "Imagem", icone: "image", nova: () => ({ tipo: "imagem", x: null, y: null, largura: null, altura: null, referencia: null, semelhanca: 95, negar: false }),
    html: () => {
      const grupo = `modo-${proximaCondicao++}`, comparar = `comparar-${proximaCondicao++}`;
      return `<div class="campo-ciclos">
          <span class="rotulo-campo">Comparar com</span>
          <label class="chip"><input type="radio" name="${comparar}" value="referencia"><span class="icone" aria-hidden="true">image</span>Imagem de referência</label>
          <label class="chip"><input type="radio" name="${comparar}" value="temporario"><span class="icone" aria-hidden="true">hourglass_empty</span>Print temporário</label>
        </div>
        <label class="rotulo-campo escolher-temporario">Print temporário<select class="campo print-temporario" aria-label="Print temporário"></select></label>
        <div class="campo-ciclos modo-da-imagem">
          <label class="chip"><input type="radio" name="${grupo}" value="igual"><span class="icone" aria-hidden="true">crop_free</span>A área é igual</label>
          <label class="chip"><input type="radio" name="${grupo}" value="existe"><span class="icone" aria-hidden="true">image_search</span>Existe na área</label>
        </div>
      <div class="ponto-da-cor"><output class="campo ponto-clique ponto-cor"></output>
        <img class="miniatura-referencia" alt="Print de referência da área" hidden>
        <button type="button" class="botao escolher-teclas marcar-cor"><span class="icone" aria-hidden="true">crop</span><span class="rotulo-marcar"></span></button></div>
      <label class="rotulo-campo">Semelhança mínima (%)<input type="number" class="campo semelhanca" min="1" max="100" step="1" inputmode="numeric"></label>
      <div class="parte-editavel">
        <label class="chip chip-duplo"><input type="checkbox" class="condicao-editavel"><span class="icone" aria-hidden="true">edit_note</span>Editável por fora</label>
        <label class="rotulo-campo nome-editavel">Nome da condição<input type="text" class="campo" maxlength="40" autocomplete="off" spellcheck="false"></label>
        <p class="dica nome-editavel">O fluxo que usar este pode dar à condição outra área e outra imagem, achada por esse nome. Começa com uma letra e só tem letras, números e _.</p>
      </div>`;
    },
    ligar(div, c, mudou, b) {
      const semelhanca = div.querySelector(".semelhanca"), miniatura = div.querySelector(".miniatura-referencia"), lista = div.querySelector(".print-temporario");
      const temporario = "temporario" in c, marcada = temporario ? c.x !== null : c.referencia;
      for (const r of div.querySelectorAll(".modo-da-imagem [type=radio]")) {
        r.checked = r.value === (c.modo ?? "igual"); // sem modo: o de antes da v4.1
        r.onchange = () => { c.modo = r.value; mudou(); };
      }
      for (const r of div.querySelectorAll("[name^=comparar-]")) {
        r.checked = (r.value === "temporario") === temporario;
        r.onchange = () => {
          if ((r.value === "temporario") === ("temporario" in c)) return;
          for (const k of ["referencia", "modo", "temporario", "editavel"]) delete c[k]; // o print temporário não é editável por fora
          Object.assign(c, { x: null, y: null, largura: null, altura: null }, r.value === "temporario" ? { temporario: null } : { referencia: null });
          mudou();
          mostrarDecisao(b);
        };
      }
      div.querySelector(".modo-da-imagem").hidden = temporario; // com o print temporário só há "A área é igual"
      div.querySelector(".escolher-temporario").hidden = !temporario;
      const nomes = [...new Set(percorrer().filter((o) => o.tipo === "print" && o.temporario).map((o) => o.temporario))];
      if (c.temporario && !nomes.includes(c.temporario)) nomes.push(c.temporario); // o App recusa ao salvar
      lista.replaceChildren(new Option("Escolha o print temporário", ""), ...nomes.map((n) => new Option(n, n)));
      lista.value = c.temporario ?? "";
      lista.onchange = () => { c.temporario = lista.value || null; mudou(); };
      div.querySelector(".ponto-cor").textContent = marcada ? `X ${c.x} · Y ${c.y} · ${c.largura}×${c.altura}` : "Nenhuma área marcada";
      div.querySelector(".rotulo-marcar").textContent = temporario ? "Marcar a área" : c.referencia ? "Tirar outro print" : "Marcar a área e tirar o print";
      if (!temporario && c.referencia) {
        api().imagem_da_referencia(c.referencia).then((url) => { if (url) { miniatura.src = url; miniatura.hidden = false; } });
      }
      div.querySelector(".marcar-cor").onclick = () => marcarNaTela(false, (marcado) => {
        const alvo = bloco(b.id);
        if (!alvo?.condicoes.includes(c)) return;
        if (!marcado.area) return avisar("Arraste para marcar uma área.", true);
        [c.x, c.y, c.largura, c.altura] = marcado.area;
        if (!temporario) c.referencia = marcado.referencia;
        atualizarCartao(cartaoDe(alvo.id), alvo);
        if (selecionado === alvo.id) mostrarDecisao(alvo);
      }, !temporario);
      semelhanca.value = c.semelhanca ?? "";
      semelhanca.oninput = () => { c.semelhanca = semelhanca.value === "" ? null : Number(semelhanca.value); mudou(); };
      ligarEditavel(div, c, mudou, temporario);
    },
  },
  variavel: {
    descricao: (c) => (c.variavel ? `${c.negar ? "não " : ""}${c.variavel} ${c.operador} ${c.outra ?? (c.valor === null || c.valor === "" ? "?" : mostrarValor(c.valor))}` : "Escolha a variável"),
    titulo: "Variável", icone: "data_object", nova: () => ({ tipo: "variavel", variavel: null, operador: "=", valor: 0, negar: false }),
    html: () => {
      const grupo = `com-${proximaCondicao++}`;
      return `<label class="rotulo-campo">Variável<select class="campo var-nome" aria-label="Variável"></select></label>
        <label class="rotulo-campo">Operador<select class="campo var-operador" aria-label="Operador">${OPERADORES.map((o) => `<option>${o}</option>`).join("")}</select></label>
        <div class="campo-ciclos">
          <label class="chip"><input type="radio" name="${grupo}" value="valor">Comparar com um valor</label>
          <label class="chip"><input type="radio" name="${grupo}" value="outra">Comparar com outra variável</label>
        </div>
        <label class="rotulo-campo var-valor-rotulo">Valor<input type="text" class="campo var-valor" autocomplete="off"></label>
        <label class="rotulo-campo var-outra-rotulo">Outra variável<select class="campo var-outra" aria-label="Outra variável"></select></label>`;
    },
    ligar(div, c, mudou) {
      const [nome, outra] = [".var-nome", ".var-outra"].map((q) => div.querySelector(q)), operador = div.querySelector(".var-operador"), valor = div.querySelector(".var-valor");
      const escolher = (campo, escolhida) => {
        campo.replaceChildren(new Option("Escolha a variável", ""), ...estado.variaveis.filter((v) => !ehArray(v)).map((v) => new Option(v.nome, v.nome))); // o array não entra em condição
        campo.value = escolhida ?? "";
      };
      const mostrar = () => {
        div.querySelector(".var-valor-rotulo").hidden = "outra" in c;
        div.querySelector(".var-outra-rotulo").hidden = !("outra" in c);
      };
      escolher(nome, c.variavel);
      escolher(outra, c.outra);
      valor.value = c.valor ?? "";
      const tipoDe = (nomeDaVariavel) => estado.variaveis.find((v) => v.nome === nomeDaVariavel)?.tipo;
      const textual = () => comoTexto(estado.variaveis.find((v) => v.nome === c.variavel));
      const valorNovo = () => (!ehNumero(tipoDe(c.variavel)) ? "" : textual() ? "0" : 0);
      const operadores = () => {
        const lista = tipoDe(c.variavel) === "string" ? OPERADORES_DA_STRING : OPERADORES;
        if (!lista.includes(c.operador)) c.operador = "=";
        operador.replaceChildren(...lista.map((o) => new Option(o)));
        operador.value = c.operador;
      };
      operadores();
      nome.onchange = () => {
        const antes = [ehNumero(tipoDe(c.variavel)), textual()];
        const mudouDeTipo = antes[0] !== ehNumero(tipoDe(nome.value)) || tipoDe(c.variavel) !== tipoDe(nome.value) && !ehNumero(tipoDe(nome.value));
        c.variavel = nome.value || null;
        if ((mudouDeTipo || antes[1] !== textual()) && "valor" in c) { c.valor = valorNovo(); valor.value = c.valor; }
        operadores();
        mudou();
      };
      outra.onchange = () => { c.outra = outra.value || null; mudou(); };
      operador.onchange = () => { c.operador = operador.value; mudou(); };
      valor.oninput = () => {
        if (!ehNumero(tipoDe(c.variavel)) || textual()) {
          c.valor = tipoDe(c.variavel) === "string" ? valor.value : valor.value.trim();
          return mudou();
        }
        const n = valor.value.trim() === "" ? NaN : Number(valor.value.trim().replace(",", "."));
        c.valor = Number.isFinite(n) ? n : null;
        mudou();
      };
      for (const r of div.querySelectorAll("[type=radio]")) {
        r.checked = r.value === ("outra" in c ? "outra" : "valor");
        r.onchange = () => {
          if (r.value === "outra") Object.assign(c, { outra: null }), delete c.valor;
          else Object.assign(c, { valor: valorNovo() }), delete c.outra;
          valor.value = c.valor ?? "";
          escolher(outra, c.outra);
          mostrar();
          mudou();
        };
      }
      mostrar();
      div.querySelector(".testar-condicao").hidden = true; // o valor da variável só existe durante a execução
    },
  },
  texto: {
    descricao: (c) => `texto ${c.negar ? "não " : ""}"${c.texto ?? "?"}" ` + (c.onde === "tela" ? "na tela" : c.x === null ? "(marque a área)" : `na área em ${c.x}, ${c.y}`),
    titulo: "Texto na tela", icone: "text_fields", nova: () => ({ tipo: "texto", texto: null, onde: "tela", negar: false }),
    html: () => {
      const grupo = `onde-${proximaCondicao++}`;
      return `<label class="rotulo-campo">Texto procurado<input type="text" class="campo texto-procurado" maxlength="200" spellcheck="false" autocomplete="off"></label>
        <div class="campo-ciclos">
          <label class="chip"><input type="radio" name="${grupo}" value="tela"><span class="icone" aria-hidden="true">fullscreen</span>Tela inteira</label>
          <label class="chip"><input type="radio" name="${grupo}" value="area"><span class="icone" aria-hidden="true">crop</span>Área marcada</label>
        </div>
        <div class="ponto-da-cor"><output class="campo ponto-clique ponto-cor"></output>
          <button type="button" class="botao escolher-teclas marcar-cor"><span class="icone" aria-hidden="true">crop</span>Marcar a área</button></div>`;
    },
    ligar(div, c, mudou, b) {
      const procurado = div.querySelector(".texto-procurado");
      procurado.value = c.texto ?? "";
      procurado.oninput = () => { c.texto = procurado.value.trim() === "" ? null : procurado.value; mudou(); };
      for (const r of div.querySelectorAll("[type=radio]")) {
        r.checked = r.value === c.onde;
        r.onchange = () => {
          if (c.onde === r.value) return;
          c.onde = r.value;
          if (c.onde === "area") Object.assign(c, { x: null, y: null, largura: null, altura: null });
          else delete c.x, delete c.y, delete c.largura, delete c.altura;
          mudou();
          mostrarDecisao(b);
        };
      }
      div.querySelector(".ponto-da-cor").hidden = c.onde !== "area";
      div.querySelector(".ponto-cor").textContent = c.x === null || c.x === undefined ? "Nenhuma área marcada" : `X ${c.x} · Y ${c.y} · ${c.largura}×${c.altura}`;
      div.querySelector(".marcar-cor").onclick = () => marcarNaTela(false, (marcado) => {
        const alvo = bloco(b.id);
        if (!alvo?.condicoes.includes(c)) return;
        if (!marcado.area) return avisar("Arraste para marcar a área onde ler o texto.", true);
        [c.x, c.y, c.largura, c.altura] = marcado.area;
        atualizarCartao(cartaoDe(alvo.id), alvo);
        if (selecionado === alvo.id) mostrarDecisao(alvo);
      });
    },
  },
};
const tituloDe = (b) => (b.tipo === "gravacao" || b.tipo === "fluxo" ? b.nome : b.tipo === "decisao" ? "Decisão" : b.tipo === "ai" ? "AI" : b.tipo === "proximo" ? "Próximo valor" : TITULO_DO_LACO[b.tipo] ?? ACOES[b.tipo].titulo);
// os números dos laços: "Repetir" (vezes) e o limite do "Repetir até"; test_tela_editor_contrato.py os confere com o App
const LIMITES = { vezes: { rotulo: "Vezes", max: 999 }, voltas: { rotulo: "Voltas", max: 99999, unidade: ["volta", "voltas"] }, segundos: { rotulo: "Segundos", max: 86400, unidade: ["segundo", "segundos"] } };
// o número está entre o min e o max do campo? Os campos guardam os limites que o App aceita, conferidos por test_tela_editor_contrato.py
const dentro = (campo, n) => n >= Number(campo.min) && n <= Number(campo.max);
const unidadeDe = (n, tipo) => LIMITES[tipo].unidade[n === 1 ? 0 : 1];

let estado = { original: null, icone: "account_tree", blocos: [], resolucao: null, variaveis: [], renomeadas: {}, editaveisRenomeados: {} }; // os blocos levam um `id` só da tela; `resolucao`: a da tela em que os pontos foram marcados
let nenhumaAlteracao = ""; // serializar() de quando o editor abriu ou salvou
let selecionado = null; // id do bloco
let selecao = new Set(); // a Seleção de vários blocos (a caixa do botão direito); com ela, `selecionado` é null e o painel fica fechado
let ramoSelecionado = null; // { id do bloco, ramo (uma das FILAS) }: o "+" põe o bloco dentro dele; nunca junto com `selecionado`
let abertos = []; // os executáveis abertos agora, para a condição "app aberto"
let proximoId = 1;
let existentes = new Set(); // nomes das gravações que existem, para apontar a que sumiu
let fluxosExistentes = new Set(); // idem, dos fluxos

/** Todos os blocos da fila, em qualquer profundidade, na ordem do fluxo. */
function* percorrer(lista = estado.blocos) {
  for (const b of lista) {
    yield b;
    for (const f of FILAS) if (b[f]) yield* percorrer(b[f]);
  }
}
const nasFilas = (b, mudar) => Object.fromEntries(FILAS.filter((f) => b[f]).map((f) => [f, b[f].map(mudar)]));
const semIds = ({ id, ...b }) => ({ ...b, ...nasFilas(b, semIds) });
const temPontos = () => [...percorrer()].some((b) => b.tipo === "clique" || b.tipo === "clicar_em" && (b.modo === "imagem" || b.onde === "area") || b.tipo === "transcrever" && b.x !== undefined || b.condicoes?.some((c) => c.tipo === "imagem" || c.tipo === "cor" && c.onde === "ponto" || c.tipo === "texto" && c.onde === "area"));
const serializar = () => JSON.stringify({
  nome: campoNome.value.trim(), icone: estado.icone, blocos: estado.blocos.map(semIds), resolucao: temPontos() ? estado.resolucao : null, // sem pontos, o fluxo não tem resolução
  variaveis: estado.variaveis,
});
const sujo = () => serializar() !== nenhumaAlteracao;
/** O bloco, a fila em que ele está e a posição dele nela, em qualquer profundidade. */
function achar(id, lista = estado.blocos) {
  for (const [indice, b] of lista.entries()) {
    if (b.id === id) return { bloco: b, lista, indice };
    for (const f of FILAS) {
      const achado = b[f] && achar(id, b[f]);
      if (achado) return achado;
    }
  }
}
const bloco = (id) => achar(id)?.bloco;
const comId = (b) => ({ ...b, id: proximoId++, ...nasFilas(b, comId) });
const numero = (n) => String(n).replace(".", ",");

const BOTAO_DO_CLIQUE = { left: "esquerdo", right: "direito", middle: "do meio" };
const RESUMOS = {
  clique: ({ botao, duplo, x, y }) => (x === null ? "Marque o ponto" : `Clique${duplo ? " duplo" : ""} ${BOTAO_DO_CLIQUE[botao]} em ${x}, ${y}`),
  clicar_em: ({ modo, texto, onde, referencia, x, y }) => (modo === "texto"
    ? (!texto ? "Escreva o texto" : onde === "tela" ? `Clicar em "${texto}" na tela` : x === null ? "Marque a área de procura" : `Clicar em "${texto}" na área em ${x}, ${y}`)
    : referencia && x !== null ? `Clicar na imagem na área em ${x}, ${y}` : "Marque a área e tire o print"),
  gravacao: ({ velocidade, ciclos }) => `Gravação · ${numero(velocidade)}× · ${ciclos === null ? "até avançar" : `${ciclos} ${ciclos === 1 ? "ciclo" : "ciclos"}`}`,
  teclas: ({ atalho }) => atalho?.nome ?? "Escolha as teclas",
  texto: ({ texto }) => (texto ? `Digitar '${texto.length > 40 ? `${texto.slice(0, 40)}…` : texto}'` : "Escreva o texto"),
  esperar: ({ segundos }) => `Esperar ${numero(segundos)} s`,
  rolar: ({ direcao, cliques }) => `Rolar ${cliques} para ${direcao}`,
  print: ({ nome, temporario }) => (temporario !== undefined ? (temporario ? `Print temporário '${temporario}'` : "Print temporário") : nome ? `Print guardado '${nome}'` : "Print guardado"),
  proximo: ({ variavel }) => `de ${variavel}`,
  transcrever: ({ onde, temporario, x, y, variavel }) => {
    if (onde === "print" && !temporario) return "Escolha o print temporário";
    if (x === null) return "Marque a área";
    const area = x === undefined ? "" : `rea em ${x}, ${y}`;
    return `${onde === "tela" ? "Tela inteira" : onde === "area" ? `Á${area}` : `Print '${temporario}'${area && `, á${area}`}`} → ${variavel ?? "?"}`;
  },
  ai: ({ ler, resposta }) => (ler ? `${ler} → ${resposta.map((r) => r.variavel ?? "?").join(", ")}` : "Escolha o texto a ler"),
  calcular: ({ conta, da_ai, variavel }) => (da_ai !== undefined ? (da_ai ? `conta em ${da_ai} → ${variavel ?? "?"}` : "Escolha a conta da AI") : conta ? `${conta} → ${variavel ?? "?"}` : "Escreva a conta"),
  fluxo: ({ valores, lacos, imagens }) => (valores || lacos || imagens ? "Fluxo · valores próprios" : "Fluxo"),
  decisao: ({ juncao, condicoes }) => (condicoes.length ? condicoes.map((c) => CONDICOES[c.tipo].descricao(c)).join(juncao === "e" ? " e " : " ou ") : "Adicione uma condição"),
  repetir: ({ vezes }) => `${vezes} ${vezes === 1 ? "vez" : "vezes"}`,
  repetir_ate: (b) => {
    const [tipo, n] = Object.entries(b.limite ?? {})[0] ?? [];
    return `${b.condicoes.length ? "até " : ""}${RESUMOS.decisao(b)}${tipo ? ` · limite de ${n} ${unidadeDe(n, tipo)}` : ""}`;
  },
};
const ehLaco = (b) => b.tipo === "repetir" || b.tipo === "repetir_ate";
const resumoDe = (b) => RESUMOS[b.tipo](b) + (ehLaco(b) && "editavel" in b ? ` · editável: ${b.editavel}` : "");

/* a fila de cartões ligados por setas */
function criarCartao(b) {
  const li = document.createElement("li");
  li.className = "bloco";
  li.dataset.id = b.id;
  li.innerHTML = `<div class="cartao">
    <button type="button" class="selecionar-bloco">
      <span class="tipo-bloco" aria-hidden="true"><span class="icone"></span></span>
      <span class="textos-bloco"><span class="titulo-bloco"></span><span class="resumo-bloco"></span>
        <span class="nota-ausente"><span class="icone" aria-hidden="true">warning</span><span class="texto-ausente">Essa gravação não existe mais.</span></span></span>
    </button>
    <button type="button" class="mais-bloco icone" aria-haspopup="menu" aria-expanded="false" aria-label="Ações do bloco">more_horiz</button>
  </div>`;
  const cartao = li.querySelector(".cartao");
  li.querySelector(".tipo-bloco .icone").textContent = ICONE_DO_BLOCO[b.tipo];
  li.querySelector(".titulo-bloco").textContent = tituloDe(b);
  li.querySelector(".selecionar-bloco").setAttribute("aria-label", `${tituloDe(b)}. ${resumoDe(b)}`);
  li.querySelector(".selecionar-bloco").onclick = () => selecionar(b.id);
  const mais = li.querySelector(".mais-bloco");
  mais.setAttribute("aria-label", `Ações de ${tituloDe(b)}`);
  mais.onclick = () => abrirMenu(mais, [
    { icone: "content_copy", titulo: "Duplicar", acao: () => duplicar(b.id) },
    { icone: "delete", titulo: "Apagar", acao: () => apagar(b.id), destrutiva: true },
  ], cartao);
  atualizarCartao(li, b);
  return li;
}

function atualizarCartao(li, b) {
  const cartao = li.querySelector(".cartao");
  li.querySelector(".resumo-bloco").textContent = resumoDe(b);
  li.querySelector(".selecionar-bloco").setAttribute("aria-label", `${tituloDe(b)}. ${resumoDe(b)}`);
  const marcado = b.id === selecionado || selecao.has(b.id);
  cartao.toggleAttribute("data-selecionado", marcado);
  li.querySelector(".selecionar-bloco").setAttribute("aria-pressed", marcado);
  const ausente = b.tipo === "gravacao" && !existentes.has(b.nome) || b.tipo === "fluxo" && !fluxosExistentes.has(b.nome);
  li.querySelector(".texto-ausente").textContent = b.tipo === "fluxo" ? "Esse fluxo não existe mais." : "Essa gravação não existe mais.";
  cartao.classList.toggle("ausente", ausente);
  li.querySelector(".nota-ausente").hidden = !ausente;
  notar();
}

const cartaoDe = (id) => fila.querySelector(`.bloco[data-id="${id}"]`);

function criarSeta() {
  const seta = document.createElement("li");
  seta.className = "ligacao";
  seta.setAttribute("aria-hidden", "true");
  seta.innerHTML = '<span class="icone">arrow_downward</span>';
  return seta;
}

/** Os cartões de uma fila, ligados por setas. `caminho`: onde a fila está na árvore ([] é a principal, [2, "entao"] um ramo). */
function partesDa(lista, caminho, novos) {
  const partes = [];
  lista.forEach((b, i) => {
    if (i) partes.push(criarSeta());
    const li = criarCartao(b);
    if (novos.includes(b.id)) li.classList.add("novo");
    if (RAMOS[b.tipo]) {
      li.classList.add("decisao"); // o desenho dos ramos é o mesmo no AI
      li.append(criarRamos(b, [...caminho, i], novos));
    } else if (ehLaco(b)) {
      li.classList.add("laco");
      li.append(criarCorpoDoLaco(b, [...caminho, i], novos), criarSetaDeVolta());
    }
    partes.push(li);
  });
  return partes;
}

/** Os dois ramos lado a lado, que se juntam embaixo (as linhas são do CSS). Um ramo vazio mostra a área "solte um bloco aqui". */
function criarRamos(b, caminho, novos) {
  const ramos = document.createElement("div");
  ramos.className = "ramos";
  for (const [nome, rotulo] of RAMOS[b.tipo]) {
    const secao = document.createElement("section");
    secao.className = "ramo";
    secao.dataset.id = b.id;
    secao.dataset.ramo = nome;
    const botao = document.createElement("button");
    botao.type = "button";
    botao.className = "rotulo-ramo";
    botao.textContent = rotulo;
    botao.setAttribute("aria-label", `Ramo ${rotulo}`);
    botao.onclick = () => selecionarRamo(b.id, nome);
    secao.append(botao, criarFilaDeDentro(b, nome, [...caminho, nome], novos, `Blocos do ramo ${rotulo}`));
    ramos.append(secao);
  }
  return ramos;
}

/** A fila `nome` de dentro do bloco `b`; vazia, mostra a área "solte um bloco aqui". */
function criarFilaDeDentro(b, nome, caminho, novos, rotulo) {
  const ol = document.createElement("ol");
  ol.className = "fila-ramo";
  ol.dataset.fila = JSON.stringify(caminho);
  ol.setAttribute("aria-label", rotulo);
  const partes = partesDa(b[nome], caminho, novos);
  if (!partes.length) {
    const vazio = document.createElement("li");
    vazio.className = "vazio-ramo";
    vazio.textContent = "solte um bloco aqui";
    vazio.onclick = () => selecionarRamo(b.id, nome);
    partes.push(vazio);
  }
  ol.append(...partes);
  return ol;
}

/** Os blocos que o laço repete, dentro da moldura dele (o resumo do laço é o cartão, no topo). */
function criarCorpoDoLaco(b, caminho, novos) {
  const corpo = document.createElement("section");
  corpo.className = "corpo-laco";
  corpo.dataset.id = b.id;
  corpo.dataset.ramo = "blocos";
  const botao = document.createElement("button");
  botao.type = "button";
  botao.className = "rotulo-ramo";
  botao.textContent = "DENTRO";
  botao.setAttribute("aria-label", "Dentro do laço");
  botao.onclick = () => selecionarRamo(b.id, "blocos");
  corpo.append(botao, criarFilaDeDentro(b, "blocos", [...caminho, "blocos"], novos, "Blocos dentro do laço"));
  return corpo;
}

/** A seta que sai do fim do laço e volta ao começo dele (o desenho é do CSS). */
function criarSetaDeVolta() {
  const seta = document.createElement("span");
  seta.className = "seta-volta";
  seta.setAttribute("aria-hidden", "true");
  return seta;
}

function marcarRamos() {
  for (const r of fila.querySelectorAll("[data-ramo]")) r.toggleAttribute("data-selecionado", ramoSelecionado?.id === Number(r.dataset.id) && ramoSelecionado.ramo === r.dataset.ramo);
}

/** Refaz a fila. Os cartões que já estavam deslizam até o lugar novo (FLIP); `novos` entram com mola. */
function desenhar(novos = []) {
  const antes = new Map([...fila.querySelectorAll(".bloco")].map((li) => [li.dataset.id, li.getBoundingClientRect()]));
  fila.replaceChildren(...partesDa(estado.blocos, [], novos));
  marcarRamos();
  $("#vazio-blocos").hidden = estado.blocos.length > 0;
  for (const li of fila.querySelectorAll(".bloco:not(.novo)")) {
    const velho = antes.get(li.dataset.id);
    if (!velho) continue;
    const agora = li.getBoundingClientRect();
    const dx = (velho.left - agora.left) / vista.z, dy = (velho.top - agora.top) / vista.z; // a tela mede em pixels da tela; o translate, nos do quadro
    if (dx || dy) li.animate({ translate: [`${dx}px ${dy}px`, "0 0"] }, { duration: ms(500), easing: "cubic-bezier(0.22, 1, 0.36, 1)" });
  }
  notar();
}

/* o Desfazer: uma cópia do fluxo antes de cada mudança, até 10. Toda mudança passa por notar(), que compara o fluxo com a última cópia
   depois de cada evento (input, change, click) e de cada desenho da fila ou de um cartão: nenhuma mudança precisa de código à parte. */
const MAXIMO_DE_COPIAS = 10;
let copias = [], fotoAtual = null, campoDaFoto = null, campoPendente = null, agendado = false;
const foto = () => JSON.stringify({ blocos: estado.blocos, variaveis: estado.variaveis, resolucao: estado.resolucao, renomeadas: estado.renomeadas, editaveisRenomeados: estado.editaveisRenomeados, icone: estado.icone });
/** Confere, depois do evento em curso, se o fluxo mudou. `campo`: onde se digitou (a digitação seguida no mesmo campo é um passo só). */
function notar(campo = null) {
  if (campo) campoPendente = campo;
  if (!agendado) {
    agendado = true;
    setTimeout(conferir);
  }
}
function conferir() {
  agendado = false;
  const agora = foto(), campo = campoPendente;
  campoPendente = null;
  if (fotoAtual === null) return; // o fluxo ainda não chegou
  if (agora !== fotoAtual && (!campo || campo !== campoDaFoto)) {
    copias.push(fotoAtual);
    if (copias.length > MAXIMO_DE_COPIAS) copias.shift();
  }
  fotoAtual = agora;
  campoDaFoto = campo;
}
addEventListener("input", (evento) => notar(evento.target));
addEventListener("change", () => notar());
addEventListener("click", () => notar());

/** Volta o fluxo à cópia anterior; o painel aberto mostra os valores dela, ou fecha se o bloco sumiu. Não grava nada. */
function desfazer() {
  if (agendado) conferir(); // a mudança que ainda não foi conferida entra antes
  const anterior = copias.pop();
  if (!anterior) return;
  Object.assign(estado, JSON.parse(anterior));
  fotoAtual = anterior;
  campoDaFoto = null;
  mostrarIcone();
  desenhar();
  if (selecionado !== null) selecionar(bloco(selecionado) ? selecionado : null, { abrirPainel: !painel.inert });
  else {
    const ficam = new Set([...selecao].filter((id) => bloco(id)));
    selecionar(null);
    selecao = ficam;
    marcarCartoes(selecao);
  }
  if (!painelVariaveis.inert) {
    fecharFormulario();
    mostrarVariaveis();
  }
}

/* selecionar e o painel lateral */
function selecionar(id, { abrirPainel = true } = {}) {
  cancelarEscolhaDeTeclas();
  selecionado = id;
  selecao = new Set();
  ramoSelecionado = null;
  marcarRamos();
  for (const b of percorrer()) {
    const li = cartaoDe(b.id);
    if (li) atualizarCartao(li, b);
    li?.querySelector(".cartao").classList.remove("recusado");
  }
  const b = id === null ? null : bloco(id);
  const aberto = Boolean(b) && abrirPainel;
  if (aberto) painelVariaveis.inert = true;
  painel.inert = !aberto;
  marcarPaineis();
  if (!b) return;
  painel.querySelector(".alvo-titulo").textContent = tituloDe(b);
  painel.querySelector(".tipo").textContent = { gravacao: "Gravação", decisao: "Decisão", repetir: "Laço", repetir_ate: "Laço", fluxo: "Fluxo" }[b.tipo] ?? "Ação";
  for (const parte of painel.querySelectorAll("[data-tipo]")) parte.hidden = !parte.dataset.tipo.split(" ").includes(b.tipo);
  if (b.tipo === "gravacao") {
    $("#velocidade").value = b.velocidade;
    mostrarVelocidade();
    mostrarCiclos(b);
  }
  for (const r of painel.querySelectorAll("[name=botao]")) r.checked = r.value === b.botao;
  $("#duplo").checked = b.duplo === true;
  mostrarPonto(b);
  if (b.tipo === "clicar_em") mostrarClicarEm(b);
  $("#texto").value = b.texto ?? "";
  $("#nome-print").value = b.nome ?? "";
  mostrarDestinoDoPrint(b);
  $("#dica-proximo").textContent = b.tipo === "proximo" ? `Avança ${b.variavel} para o próximo valor da regra dela. Só este bloco muda a variável.` : "";
  $("#segundos").value = b.segundos ?? "";
  $("#cliques").value = b.cliques ?? "";
  for (const r of painel.querySelectorAll("[name=direcao]")) r.checked = r.value === b.direcao;
  mostrarTeclas(b);
  if (b.tipo === "fluxo") mostrarValoresProprios(b);
  if (b.tipo === "calcular") mostrarCalcular(b);
  if (b.tipo === "transcrever") mostrarTranscrever(b);
  if (b.tipo === "ai") mostrarAi(b);
  if (b.condicoes) mostrarDecisao(b);
  if (b.tipo === "repetir") $("#vezes").value = b.vezes;
  if (b.tipo === "repetir_ate") mostrarLimite(b);
  if (TITULO_DO_LACO[b.tipo]) mostrarEditavelDoLaco(b);
  if (abrirPainel) revelar(cartaoDe(id)); // o painel cobre a direita: o cartão não pode ficar atrás dele
}

/** Seleciona um ramo de uma decisão (ou o corpo de um laço): o próximo bloco do "+" entra no fim dele. */
function selecionarRamo(id, ramo) {
  selecionar(null);
  ramoSelecionado = { id, ramo };
  marcarRamos();
}

function mostrarVelocidade() {
  const campo = $("#velocidade"), { min, max } = campo;
  campo.style.setProperty("--p", `${(campo.value - min) / (max - min) * 100}%`);
  $("#velocidade-valor").textContent = `${numero(Number(campo.value))}×`;
}

function mostrarCiclos(b) {
  $("#ate-avancar").checked = b.ciclos === null;
  $("#ciclos").disabled = b.ciclos === null;
  $("#ciclos").value = b.ciclos ?? 1;
}

/** Um ajuste do painel vale na hora no bloco e no cartão. */
function ajustar(mudanca) {
  const b = bloco(selecionado);
  if (!b) return;
  Object.assign(b, mudanca);
  const li = cartaoDe(b.id);
  if (li) atualizarCartao(li, b);
}

$("#velocidade").oninput = () => {
  mostrarVelocidade();
  ajustar({ velocidade: Number($("#velocidade").value) });
};
$("#ciclos").oninput = () => {
  const n = $("#ciclos").value === "" ? NaN : Number($("#ciclos").value);
  if (Number.isInteger(n) && dentro($("#ciclos"), n)) ajustar({ ciclos: n }); // fora disso, vale o último número bom
};
$("#ciclos").onblur = () => mostrarCiclos(bloco(selecionado) ?? { ciclos: 1 });
$("#ate-avancar").onchange = () => {
  const ate = $("#ate-avancar").checked;
  ajustar({ ciclos: ate ? null : 1 });
  mostrarCiclos(bloco(selecionado));
  if (!ate) $("#ciclos").focus();
};
painel.querySelector(".fechar").onclick = () => selecionar(null);
