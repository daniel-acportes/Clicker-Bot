/* editor de fluxos (janela própria). Fala com o mesmo App da janela principal; base.js e aparencia.js são os mesmos dela. */
const campoNome = $("#nome-fluxo"), fila = $("#fila"), painel = $("#painel"), area = $("#area"), mundo = $("#mundo"), marcador = $("#marcador-bloco");
const botaoMais = $("#novo-bloco"), torre = $("#torre"), menu = $("#menu"), painelVariaveis = $("#painel-variaveis");
const modalApagarDecisao = $("#apagar-decisao");
const modalIcone = $("#icone"), modalFechar = $("#fechar-editor"), modalDescartar = $("#descartar-editor");
const seletorIcone = criarSeletor($("#icone [data-seletor-icone]"));
const FILAS = ["entao", "senao", "blocos"]; // onde um bloco guarda os blocos de dentro: os ramos da decisão e o corpo do laço
const ICONE_DO_BLOCO = { gravacao: "ads_click", decisao: "call_split", repetir: "repeat", repetir_ate: "autorenew", clique: "mouse", clicar_em: "touch_app", teclas: "keyboard", texto: "text_fields", esperar: "timer", rolar: "swap_vert", print: "screenshot_monitor", proximo: "skip_next", fluxo: "account_tree" };
// As ações da torre: título do cartão, o nome na torre e o bloco novo (que salvar recusa enquanto estiver incompleto).
const ACOES = {
  clique: { titulo: "Clique", oferta: "Clique", novo: () => ({ tipo: "clique", botao: "left", duplo: false, x: null, y: null }) },
  clicar_em: { titulo: "Clicar em", oferta: "Clicar em", novo: () => ({ tipo: "clicar_em", modo: "imagem", x: null, y: null, largura: null, altura: null, referencia: null, semelhanca: 95, botao: "left", duplo: false, prazo: 10 }) },
  teclas: { titulo: "Teclas", oferta: "Combinação de teclas", novo: () => ({ tipo: "teclas", atalho: null }) },
  texto: { titulo: "Digitar", oferta: "Digitar texto", novo: () => ({ tipo: "texto", texto: "" }) },
  esperar: { titulo: "Esperar", oferta: "Esperar", novo: () => ({ tipo: "esperar", segundos: 1 }) },
  rolar: { titulo: "Rolar", oferta: "Rolar", novo: () => ({ tipo: "rolar", direcao: "baixo", cliques: 3 }) },
  print: { titulo: "Print", oferta: "Print guardado", novo: () => ({ tipo: "print" }) },
};
// As decisões da torre: o nome na torre e o bloco novo (sem condição: salvar recusa até o usuário adicionar uma).
// Os laços da torre: "Repetir N vezes" e "Repetir até" (sem condição nem blocos dentro: salvar recusa até o usuário completar).
const LACOS = {
  repetir: { oferta: "Repetir N vezes", novo: () => ({ tipo: "repetir", vezes: 2, blocos: [] }) },
  repetir_ate: { oferta: "Repetir até", novo: () => ({ tipo: "repetir_ate", juncao: "e", condicoes: [], limite: null, blocos: [] }) },
};
const TITULO_DO_LACO = { repetir: "Repetir", repetir_ate: "Repetir até" };
const DECISOES = { decisao: { oferta: "Decisão", novo: () => ({ tipo: "decisao", juncao: "e", condicoes: [], entao: [], senao: [] }) } };
// As condições, por tipo: como aparecem no cartão, os campos do painel, como se ligam a eles e a condição nova (o App recusa a incompleta ao salvar e ao testar).
const OPERADORES = ["=", "≠", "<", ">", "≤", "≥"];
const OPERADORES_DA_STRING = ["=", "≠", "contém"];
const ehNumero = (tipo) => tipo === undefined || tipo === "int" || tipo === "double"; // sem variável escolhida ainda, vale como número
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
      const operadores = () => {
        const lista = tipoDe(c.variavel) === "string" ? OPERADORES_DA_STRING : OPERADORES;
        if (!lista.includes(c.operador)) c.operador = "=";
        operador.replaceChildren(...lista.map((o) => new Option(o)));
        operador.value = c.operador;
      };
      operadores();
      nome.onchange = () => {
        const mudouDeTipo = ehNumero(tipoDe(c.variavel)) !== ehNumero(tipoDe(nome.value)) || tipoDe(c.variavel) !== tipoDe(nome.value) && !ehNumero(tipoDe(nome.value));
        c.variavel = nome.value || null;
        if (mudouDeTipo && "valor" in c) { c.valor = ehNumero(tipoDe(c.variavel)) ? 0 : ""; valor.value = c.valor; }
        operadores();
        mudou();
      };
      outra.onchange = () => { c.outra = outra.value || null; mudou(); };
      operador.onchange = () => { c.operador = operador.value; mudou(); };
      valor.oninput = () => {
        if (!ehNumero(tipoDe(c.variavel))) {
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
          else Object.assign(c, { valor: ehNumero(tipoDe(c.variavel)) ? 0 : "" }), delete c.outra;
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
const tituloDe = (b) => (b.tipo === "gravacao" || b.tipo === "fluxo" ? b.nome : b.tipo === "decisao" ? "Decisão" : b.tipo === "proximo" ? "Próximo valor" : TITULO_DO_LACO[b.tipo] ?? ACOES[b.tipo].titulo);
const LIMITES = { voltas: { max: 99999, unidade: ["volta", "voltas"] }, segundos: { max: 86400, unidade: ["segundo", "segundos"] } };
const unidadeDe = (n, tipo) => LIMITES[tipo].unidade[n === 1 ? 0 : 1];

let estado = { original: null, icone: "account_tree", blocos: [], resolucao: null, variaveis: [], renomeadas: {}, editaveisRenomeados: {} }; // os blocos levam um `id` só da tela; `resolucao`: a da tela em que os pontos foram marcados
let nenhumaAlteracao = ""; // serializar() de quando o editor abriu ou salvou
let selecionado = null; // id do bloco
let selecao = new Set(); // a Seleção de vários blocos (a caixa do botão direito); com ela, `selecionado` é null e o painel fica fechado
let ramoSelecionado = null; // { id da decisão, ramo ("entao" ou "senao") }: o "+" põe o bloco dentro dele; nunca junto com `selecionado`
let abertos = []; // os executáveis abertos agora, para a condição "app aberto"
let proximoId = 1;
let existentes = new Set(); // nomes das gravações que existem, para apontar a que sumiu
let fluxosExistentes = new Set(); // idem, dos fluxos
let ofertas = []; // { opcao, nome (sem acento) } da torre

/** Todos os blocos da fila, em qualquer profundidade, na ordem do fluxo. */
function* percorrer(lista = estado.blocos) {
  for (const b of lista) {
    yield b;
    for (const f of FILAS) if (b[f]) yield* percorrer(b[f]);
  }
}
const nasFilas = (b, mudar) => Object.fromEntries(FILAS.filter((f) => b[f]).map((f) => [f, b[f].map(mudar)]));
const semIds = ({ id, ...b }) => ({ ...b, ...nasFilas(b, semIds) });
const temPontos = () => [...percorrer()].some((b) => b.tipo === "clique" || b.tipo === "clicar_em" && (b.modo === "imagem" || b.onde === "area") || b.condicoes?.some((c) => c.tipo === "imagem" || c.tipo === "cor" && c.onde === "ponto" || c.tipo === "texto" && c.onde === "area"));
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
    if (b.tipo === "decisao") {
      li.classList.add("decisao");
      li.append(criarRamos(b, [...caminho, i], novos));
    } else if (ehLaco(b)) {
      li.classList.add("laco");
      li.append(criarCorpoDoLaco(b, [...caminho, i], novos), criarSetaDeVolta());
    }
    partes.push(li);
  });
  return partes;
}

/** Os ramos ENTÃO e SENÃO lado a lado, que se juntam embaixo (as linhas são do CSS). Um ramo vazio mostra a área "solte um bloco aqui". */
function criarRamos(b, caminho, novos) {
  const ramos = document.createElement("div");
  ramos.className = "ramos";
  for (const [nome, rotulo] of [["entao", "ENTÃO"], ["senao", "SENÃO"]]) {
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
  if (Number.isInteger(n) && n >= 1 && n <= 99) ajustar({ ciclos: n }); // fora disso, vale o último número bom
};
$("#ciclos").onblur = () => mostrarCiclos(bloco(selecionado) ?? { ciclos: 1 });
$("#ate-avancar").onchange = () => {
  const ate = $("#ate-avancar").checked;
  ajustar({ ciclos: ate ? null : 1 });
  mostrarCiclos(bloco(selecionado));
  if (!ate) $("#ciclos").focus();
};
painel.querySelector(".fechar").onclick = () => selecionar(null);

/* os campos das ações: o que não é um valor aceito não vale, e fica o último bom */
$("#texto").oninput = () => ajustar({ texto: $("#texto").value });
function mostrarDestinoDoPrint(b) {
  const temporario = b.temporario !== undefined;
  for (const r of painel.querySelectorAll("[name=destino-print]")) r.checked = (r.value === "temporario") === temporario;
  $("#print-pasta").hidden = temporario;
  $("#print-temporario").hidden = !temporario;
  $("#nome-temporario").value = b.temporario ?? "";
  $("#nome-print").value = b.nome ?? "";
}
for (const r of painel.querySelectorAll("[name=destino-print]")) r.onchange = () => {
  const b = bloco(selecionado);
  if (b?.tipo !== "print" || (b.temporario !== undefined) === (r.value === "temporario")) return;
  delete b.nome, delete b.temporario;
  if (r.value === "temporario") b.temporario = "";
  atualizarCartao(cartaoDe(b.id), b);
  mostrarDestinoDoPrint(b);
};
/* autocompletar de `{`: uma lista só, ligada aos campos que aceitam {nome} (não aos arrays: o salvar os recusaria) */
const sugestoes = $("#sugestoes");
let sugestao = { campo: null, de: 0, itens: [], ativo: 0 };
function fecharSugestoes() {
  sugestoes.classList.remove("aberta");
  sugestao.campo?.setAttribute("aria-expanded", "false");
  sugestao.campo?.removeAttribute("aria-activedescendant");
  sugestao.campo = null;
}
function marcarSugestao(i) {
  sugestao.ativo = (i + sugestao.itens.length) % sugestao.itens.length;
  sugestoes.querySelectorAll("[role=option]").forEach((o, n) => o.setAttribute("aria-selected", n === sugestao.ativo));
  const ativa = sugestoes.children[sugestao.ativo];
  sugestao.campo.setAttribute("aria-activedescendant", ativa.id);
  ativa.scrollIntoView({ block: "nearest" });
}
function inserirSugestao(nome) {
  const { campo, de } = sugestao, fim = campo.selectionStart;
  campo.focus();
  campo.setRangeText(`{${nome}}`, de, fim, "end");
  fecharSugestoes();
  campo.dispatchEvent(new Event("input", { bubbles: true })); // o bloco recebe o texto como se tivesse sido digitado
}
function atualizarSugestoes(campo) {
  const aberto = /\{([^{}]*)$/.exec(campo.value.slice(0, campo.selectionStart));
  const itens = aberto ? estado.variaveis.filter((v) => !ehArray(v) && v.nome.toLowerCase().startsWith(aberto[1].toLowerCase())) : [];
  if (!itens.length) return sugestao.campo === campo && fecharSugestoes();
  Object.assign(sugestao, { campo, de: aberto.index, itens });
  sugestoes.replaceChildren(...itens.map((v, i) => {
    const o = document.createElement("li");
    o.setAttribute("role", "option");
    o.id = `sugestao-${i}`;
    o.style.setProperty("--i", i);
    o.innerHTML = '<span class="nome-sugestao"></span><span class="tipo-sugestao"></span>';
    o.firstChild.textContent = v.nome;
    o.lastChild.textContent = v.tipo;
    o.onclick = () => inserirSugestao(v.nome);
    return o;
  }));
  const r = campo.getBoundingClientRect();
  Object.assign(sugestoes.style, { left: `${r.left}px`, top: `${r.bottom + 6}px`, width: `${r.width}px` });
  campo.setAttribute("aria-expanded", "true");
  sugestoes.classList.add("aberta");
  marcarSugestao(0);
}
sugestoes.onmousedown = (evento) => evento.preventDefault(); // o clique não tira o foco do campo
function ligarSugestoes(campo) {
  campo.setAttribute("role", "combobox");
  campo.setAttribute("aria-autocomplete", "list");
  campo.setAttribute("aria-controls", "sugestoes");
  campo.setAttribute("aria-expanded", "false");
  campo.addEventListener("input", () => atualizarSugestoes(campo));
  campo.addEventListener("click", () => atualizarSugestoes(campo));
  campo.addEventListener("blur", () => sugestao.campo === campo && fecharSugestoes());
  campo.addEventListener("keyup", (e) => ["ArrowLeft", "ArrowRight", "Home", "End"].includes(e.key) && atualizarSugestoes(campo));
  campo.addEventListener("keydown", (e) => {
    if (sugestao.campo !== campo) return;
    if (e.key === "ArrowDown" || e.key === "ArrowUp") marcarSugestao(sugestao.ativo + (e.key === "ArrowDown" ? 1 : -1));
    else if (e.key === "Enter" || e.key === "Tab") inserirSugestao(sugestao.itens[sugestao.ativo].nome);
    else if (e.key === "Escape") fecharSugestoes();
    else return;
    e.preventDefault();
    e.stopPropagation();
  });
}
addEventListener("scroll", () => sugestao.campo && fecharSugestoes(), true);
ligarSugestoes($("#texto"));
ligarSugestoes($("#nome-print"));
$("#nome-temporario").oninput = () => {
  const b = bloco(selecionado);
  if (b?.tipo !== "print" || b.temporario === undefined) return;
  b.temporario = $("#nome-temporario").value;
  atualizarCartao(cartaoDe(b.id), b);
};
$("#nome-print").oninput = () => {
  const b = bloco(selecionado);
  if (!b) return;
  if ($("#nome-print").value === "") delete b.nome; // sem nome, vale a data e a hora
  else b.nome = $("#nome-print").value;
  atualizarCartao(cartaoDe(b.id), b);
};
$("#segundos").oninput = () => {
  const n = Math.round(Number($("#segundos").value) * 10) / 10;
  if ($("#segundos").value !== "" && n >= 0.1 && n <= 3600) ajustar({ segundos: n });
};
$("#cliques").oninput = () => {
  const n = $("#cliques").value === "" ? NaN : Number($("#cliques").value);
  if (Number.isInteger(n) && n >= 1 && n <= 99) ajustar({ cliques: n });
};
for (const campo of [$("#segundos"), $("#cliques")]) campo.onblur = () => { campo.value = bloco(selecionado)?.[campo.id === "cliques" ? "cliques" : "segundos"] ?? ""; };
for (const r of painel.querySelectorAll("[name=direcao]")) r.onchange = () => ajustar({ direcao: r.value });
for (const r of painel.querySelectorAll("[name=botao]")) r.onchange = () => ajustar({ botao: r.value });
$("#duplo").onchange = () => ajustar({ duplo: $("#duplo").checked });

/* as condições da decisão e do "Repetir até" (o mesmo painel): a junção "e"/"ou" e o "Testar agora" */
async function lerAbertos() {
  try { abertos = await api().executaveis_abertos(); } catch { abertos = []; }
}

function preencherApps(campo, condicao) {
  const nomes = condicao.app && !abertos.includes(condicao.app) ? [...abertos, condicao.app] : abertos; // o app salvo que não está aberto agora continua escolhido
  campo.replaceChildren(new Option("Escolha um app", ""), ...nomes.map((n) => new Option(n, n)));
  campo.value = condicao.app ?? "";
}

function criarCondicao(b, c, i) {
  const modelo = CONDICOES[c.tipo];
  const div = document.createElement("div");
  div.className = "condicao";
  div.innerHTML = `<div class="cabeca-condicao"><span class="tipo-condicao"><span class="icone" aria-hidden="true"></span><span class="titulo"></span></span>
      <button type="button" class="remover-condicao icone" aria-label="Remover condição">close</button></div>
    ${modelo.html()}
    <div class="acoes-condicao"><label class="chip"><input type="checkbox">Negar</label>
      <button type="button" class="botao testar-condicao"><span class="icone" aria-hidden="true">play_arrow</span>Testar agora</button></div>
    <output class="resultado-teste" aria-live="polite"></output>`;
  div.querySelector(".tipo-condicao .icone").textContent = modelo.icone;
  div.querySelector(".tipo-condicao .titulo").textContent = modelo.titulo;
  const negar = div.querySelector(".acoes-condicao input"), resultado = div.querySelector(".resultado-teste");
  negar.checked = c.negar;
  const mudou = () => {
    resultado.textContent = ""; // o resultado de antes era de outra condição
    atualizarCartao(cartaoDe(b.id), b);
  };
  modelo.ligar(div, c, mudou, b);
  negar.onchange = () => { c.negar = negar.checked; mudou(); };
  div.querySelector(".remover-condicao").onclick = () => {
    b.condicoes.splice(i, 1);
    mostrarDecisao(b);
    atualizarCartao(cartaoDe(b.id), b);
  };
  div.querySelector(".testar-condicao").onclick = async () => {
    const teste = await api().testar_condicao({ ...c });
    if (teste.motivo) return avisar(teste.motivo, true);
    resultado.textContent = teste.resultado ? "Verdadeiro" : "Falso";
    resultado.dataset.valor = teste.resultado;
  };
  return div;
}

function mostrarDecisao(b) {
  $("#dica-juncao").textContent = b.tipo === "decisao"
    ? "Com “E”, todas precisam ser verdadeiras. Com “Ou”, basta uma. A decisão segue pelo ENTÃO se o teste der verdadeiro e pelo SENÃO se der falso."
    : "Com “E”, todas precisam ser verdadeiras. Com “Ou”, basta uma. As condições são testadas antes de cada volta; quando dão verdadeiro, o laço termina.";
  for (const r of painel.querySelectorAll("[name=juncao]")) r.checked = r.value === b.juncao;
  $("#condicoes").replaceChildren(...b.condicoes.map((c, i) => criarCondicao(b, c, i)));
  lerAbertos().then(() => {
    if (selecionado !== b.id) return;
    [...$("#condicoes").children].forEach((div, i) => b.condicoes[i]?.tipo === "app" && preencherApps(div.querySelector("select"), b.condicoes[i]));
  });
}

$("#adicionar-condicao").onclick = async () => {
  const b = bloco(selecionado);
  if (!b?.condicoes) return;
  await lerAbertos();
  b.condicoes.push(CONDICOES.app.nova());
  mostrarDecisao(b);
  atualizarCartao(cartaoDe(b.id), b);
};
for (const tipo of ["cor", "imagem", "texto", "variavel"]) {
  $(`#adicionar-condicao-${tipo}`).onclick = () => {
    const b = bloco(selecionado);
    if (!b?.condicoes) return;
    b.condicoes.push(CONDICOES[tipo].nova());
    mostrarDecisao(b);
    atualizarCartao(cartaoDe(b.id), b);
  };
}
for (const r of painel.querySelectorAll("[name=juncao]")) r.onchange = () => ajustar({ juncao: r.value });

/* os laços: quantas vezes, e o limite opcional do "Repetir até" */
$("#vezes").oninput = () => {
  const n = $("#vezes").value === "" ? NaN : Number($("#vezes").value);
  if (Number.isInteger(n) && n >= 1 && n <= 999) ajustar({ vezes: n }); // fora disso, vale o último número bom
};
$("#vezes").onblur = () => { $("#vezes").value = bloco(selecionado)?.vezes ?? ""; };

function mostrarLimite(b) {
  const [tipo, n] = Object.entries(b.limite ?? {})[0] ?? ["nenhum"];
  for (const r of painel.querySelectorAll("[name=limite]")) r.checked = r.value === tipo;
  const campo = $("#limite-valor");
  campo.hidden = tipo === "nenhum";
  campo.value = n ?? "";
  campo.max = LIMITES[tipo]?.max ?? "";
  campo.setAttribute("aria-label", tipo === "nenhum" ? "Limite" : `Limite de ${tipo}`);
}
for (const r of painel.querySelectorAll("[name=limite]")) {
  r.onchange = () => {
    ajustar({ limite: r.value === "nenhum" ? null : { [r.value]: r.value === "voltas" ? 10 : 60 } });
    const b = bloco(selecionado);
    if (r.value === "nenhum" && "editavel" in b) { // sem limite não há número para mudar por fora
      delete b.editavel;
      atualizarCartao(cartaoDe(b.id), b);
    }
    mostrarLimite(b);
    mostrarEditavelDoLaco(b);
    if (r.value !== "nenhum") $("#limite-valor").focus();
  };
}
$("#limite-valor").oninput = () => {
  const b = bloco(selecionado), tipo = Object.keys(b?.limite ?? {})[0], n = $("#limite-valor").value === "" ? NaN : Number($("#limite-valor").value);
  if (tipo && Number.isInteger(n) && n >= 1 && n <= LIMITES[tipo].max) ajustar({ limite: { [tipo]: n } });
};
$("#limite-valor").onblur = () => { const b = bloco(selecionado); if (b) mostrarLimite(b); };

/** Um nome livre para um editável novo: `base` seguido do primeiro número que nenhum laço nem condição editável usa. */
function nomeDeEditavel(base) {
  const usados = new Set([...percorrer()].flatMap((o) => [o, ...(o.condicoes ?? [])]).filter((o) => o.editavel).map((o) => o.editavel.toLowerCase()));
  let n = 1;
  while (usados.has(`${base}${n}`)) n++;
  return `${base}${n}`;
}

/** O editável trocou de nome: guarda de onde veio, para os valores próprios dos outros fluxos o seguirem. */
function renomearEditavel(antigo, novo) {
  const trocas = estado.editaveisRenomeados;
  const origem = Object.keys(trocas).find((o) => trocas[o] === antigo) ?? antigo; // renomeado de novo: segue o nome de quando abriu
  trocas[origem] = novo;
}

/* a condição de imagem editável por fora: como o laço, um nome único entre os editáveis (ADR 0008); a com print temporário não tem */
function ligarEditavel(div, c, mudou, temporario) {
  const caixa = div.querySelector(".condicao-editavel"), nome = div.querySelector(".nome-editavel input");
  const mostrar = () => {
    caixa.checked = c.editavel !== undefined;
    for (const e of div.querySelectorAll(".nome-editavel")) e.hidden = !caixa.checked;
    nome.value = c.editavel ?? "";
  };
  div.querySelector(".parte-editavel").hidden = temporario;
  mostrar();
  caixa.onchange = () => {
    if (caixa.checked) c.editavel = nomeDeEditavel("condicao");
    else delete c.editavel;
    mostrar();
    mudou();
    if (caixa.checked) nome.select();
  };
  nome.oninput = () => {
    const novo = nome.value.trim();
    renomearEditavel(c.editavel, novo);
    c.editavel = novo;
    mudou();
  };
}

/* o laço editável por fora: um nome, único entre os editáveis, pelo qual o fluxo de fora acha o laço (ADR 0008) */
function mostrarEditavelDoLaco(b) {
  $("#parte-laco-editavel").hidden = b.tipo === "repetir_ate" && b.limite === null;
  $("#laco-editavel").checked = "editavel" in b;
  $("#nome-laco-editavel").hidden = !("editavel" in b);
  $("#laco-editavel-nome").value = b.editavel ?? "";
}
$("#laco-editavel").onchange = () => {
  const b = bloco(selecionado);
  if (!b) return;
  if ($("#laco-editavel").checked) b.editavel = nomeDeEditavel("laco");
  else delete b.editavel;
  atualizarCartao(cartaoDe(b.id), b);
  mostrarEditavelDoLaco(b);
  if (b.editavel) $("#laco-editavel-nome").select();
};
$("#laco-editavel-nome").oninput = () => {
  const b = bloco(selecionado), novo = $("#laco-editavel-nome").value.trim();
  if (!b || !("editavel" in b)) return;
  renomearEditavel(b.editavel, novo);
  ajustar({ editavel: novo });
};

/* o painel de variáveis do fluxo: a lista, o formulário (criar e editar), o "Próximo valor", apagar e renomear */
const formVariavel = $("#form-variavel"), erroVariavel = $("#erro-variavel"), recusaVariavel = $("#recusa-variavel");
const CAMPOS_DA_REGRA = { fixo: ["valor"], progressivo: ["inicial", "passo", "limite"], regressivo: ["inicial", "passo", "limite"], aleatorio: ["minimo", "maximo"], lista: [], juncao: [], percorrer: [] };
const ehArray = (v) => v.regra === "lista" || v.regra === "juncao";
const SO_NA_STRING = ["fixo", "percorrer", "lista", "juncao"]; // o que a String aceita além de ser array
const PADRAO_DOS_CAMPOS = {
  numero: { valor: 0, inicial: 1, passo: 1, limite: null, minimo: 1, maximo: 10 },
  string: { valor: "", inicial: "", passo: 1, limite: null, minimo: "", maximo: "" },
  date: { valor: "hoje", inicial: "hoje", passo: 1, limite: null, minimo: "01/01/26", maximo: "31/12/26" },
  time: { valor: "agora", inicial: "agora", passo: 1, limite: null, minimo: "00:00:00", maximo: "23:59:59" },
};
const grupoDe = (tipo) => (ehNumero(tipo) ? "numero" : tipo);
const DICA_DO_TIPO = {
  string: "O texto não muda: só vale a regra fixa.",
  date: "Datas em dd/mm/aa. Escreva hoje para o dia da execução. O passo é em dias.",
  time: "Horas em hh:mm:ss. Escreva agora para a hora da execução. Passou de 23:59:59, volta às 00:00:00.",
};
let tipoDoFormulario = "int";
const DICA_DA_REGRA = {
  fixo: "O valor não muda.",
  progressivo: "Cada “Próximo valor” soma o passo. Passou do limite, volta ao valor inicial.",
  regressivo: "Cada “Próximo valor” subtrai o passo. Passou do limite, volta ao valor inicial.",
  aleatorio: "Cada “Próximo valor” sorteia um número entre o mínimo e o máximo, incluídos. Em double, com 2 casas.",
  lista: "Um item por linha, do tipo escolhido. O array não muda nem tem “Próximo valor”: outra variável do mesmo tipo o percorre.",
  juncao: "Os nomes dos arrays do mesmo tipo, em ordem, separados por vírgula. Mudar um deles muda a junção.",
  percorrer: "O primeiro valor é o primeiro item (progressiva), o último (regressiva) ou um sorteado (aleatória). Cada “Próximo valor” avança; no fim, volta ao começo.",
};
const limiteDa = (v) => (v.limite === null ? "" : `, até ${mostrarValor(v.limite)}`);
const passoDe = (v) => `${numero(v.passo)}${v.tipo === "date" ? " dias" : v.tipo === "time" ? ` ${v.unidade}` : ""}`;
const RESUMO_DA_REGRA = {
  fixo: (v) => `fixa em ${mostrarValor(v.valor)}`,
  progressivo: (v) => `progressiva de ${mostrarValor(v.inicial)}, +${passoDe(v)}${limiteDa(v)}`,
  regressivo: (v) => `regressiva de ${mostrarValor(v.inicial)}, -${passoDe(v)}${limiteDa(v)}`,
  aleatorio: (v) => `aleatória de ${mostrarValor(v.minimo)} a ${mostrarValor(v.maximo)}`,
  lista: (v) => v.itens.map(mostrarValor).join(", "),
  juncao: (v) => `junção de ${v.arrays.join(" + ")}`,
  percorrer: (v) => `percorre ${v.array}, ${{ progressivo: "progressiva", regressivo: "regressiva", aleatorio: "aleatória" }[v.ordem]}`,
};
let emEdicao; // undefined: sem formulário; null: variável nova; número: o índice da que está sendo editada

const marcarPaineis = () => document.body.toggleAttribute("data-painel", !painel.inert || !painelVariaveis.inert);

function abrirVariaveis() {
  cancelarEscolhaDeTeclas();
  painel.inert = true; // o painel do bloco fecha, mas o bloco segue selecionado: o "Próximo valor" entra abaixo dele
  painelVariaveis.inert = false;
  fecharFormulario();
  mostrarVariaveis();
  marcarPaineis();
}

function fecharVariaveis() {
  painelVariaveis.inert = true;
  fecharFormulario();
  marcarPaineis();
}

function mostrarVariaveis() {
  notar();
  recusaVariavel.hidden = true;
  $("#sem-variaveis").hidden = estado.variaveis.length > 0;
  $("#lista-variaveis").replaceChildren(...estado.variaveis.map((v, i) => {
    const item = document.createElement("div");
    item.className = "variavel";
    item.innerHTML = `<span class="tipo-bloco" aria-hidden="true"><span class="icone">data_object</span></span>
      <span class="textos-bloco"><span class="titulo-bloco"></span><span class="resumo-bloco"></span></span>
      <button type="button" class="acao-variavel proximo-da-variavel icone">skip_next</button>
      <button type="button" class="acao-variavel editar-variavel icone">edit</button>
      <button type="button" class="acao-variavel apagar-variavel icone">delete</button>`;
    item.querySelector(".titulo-bloco").textContent = v.nome;
    item.querySelector(".resumo-bloco").textContent = `${ehArray(v) ? "array " : ""}${v.tipo} · ${RESUMO_DA_REGRA[v.regra](v)}${v.editavel ? " · editável" : ""}`;
    const proximo = item.querySelector(".proximo-da-variavel");
    proximo.hidden = v.regra === "fixo" || ehArray(v); // a fixa e o array não mudam: não têm "Próximo valor"
    proximo.setAttribute("aria-label", `Adicionar Próximo valor de ${v.nome}`);
    proximo.onclick = () => adicionar({ tipo: "proximo", variavel: v.nome });
    item.querySelector(".editar-variavel").setAttribute("aria-label", `Editar ${v.nome}`);
    item.querySelector(".editar-variavel").onclick = () => abrirFormulario(i);
    item.querySelector(".apagar-variavel").setAttribute("aria-label", `Apagar ${v.nome}`);
    item.querySelector(".apagar-variavel").onclick = () => apagarVariavel(i);
    return item;
  }));
}

function mostrarCamposDaRegra() {
  const tipo = $("#variavel-tipo").value, radios = [...formVariavel.querySelectorAll("[name=regra-variavel]")];
  for (const r of radios) r.closest("label").hidden = tipo === "string" && !SO_NA_STRING.includes(r.value); // a String não soma nem sorteia
  if (radios.find((r) => r.checked).closest("label").hidden) radios.find((r) => r.value === "fixo").checked = true;
  const arrays = estado.variaveis.filter((v, i) => ehArray(v) && v.tipo === tipo && i !== emEdicao), escolhido = $("#v-array").value;
  $("#v-array").replaceChildren(new Option("Escolha o array", ""), ...arrays.map((v) => new Option(v.nome, v.nome)));
  $("#v-array").value = escolhido;
  const regra = formVariavel.querySelector("[name=regra-variavel]:checked").value;
  for (const campo of formVariavel.querySelectorAll("[data-regras]")) campo.hidden = !campo.dataset.regras.split(" ").includes(regra) || (campo.dataset.tipos && !campo.dataset.tipos.split(" ").includes(tipo));
  $("#v-editavel").closest("label").hidden = !$("#v-editavel").closest("label").dataset.regras.split(" ").includes(regra);
  $("#dica-regra").textContent = [DICA_DA_REGRA[regra], DICA_DO_TIPO[tipo]].filter(Boolean).join(" ");
}

function abrirFormulario(indice) {
  emEdicao = indice;
  const v = indice === null ? { nome: "", tipo: "int", regra: "fixo", ...PADRAO_DOS_CAMPOS.numero } : estado.variaveis[indice];
  $("#variavel-nome").value = v.nome;
  $("#variavel-tipo").value = tipoDoFormulario = v.tipo;
  $("#v-unidade").value = v.unidade ?? "segundos";
  for (const r of formVariavel.querySelectorAll("[name=regra-variavel]")) r.checked = r.value === v.regra;
  preencherCampos(v, PADRAO_DOS_CAMPOS[grupoDe(v.tipo)]);
  $("#v-itens").value = (v.itens ?? []).map(mostrarValor).join("\n");
  $("#v-arrays").value = (v.arrays ?? []).join(", ");
  $("#v-ordem").value = v.ordem ?? "progressivo";
  $("#v-editavel").checked = v.editavel === true;
  erroVariavel.textContent = "";
  $("#v-array").replaceChildren(new Option(v.array ?? "", v.array ?? "")); // a lista de arrays se refaz em mostrarCamposDaRegra
  $("#v-array").value = v.array ?? "";
  mostrarCamposDaRegra();
  formVariavel.hidden = false;
  $("#nova-variavel").hidden = true;
  $("#variavel-nome").focus();
}

function preencherCampos(v, padrao) {
  for (const [campo, p] of Object.entries(padrao)) $(`#v-${campo}`).value = mostrarValor((campo in v ? v[campo] : p) ?? "");
}

function fecharFormulario() {
  emEdicao = undefined;
  formVariavel.hidden = true;
  $("#nova-variavel").hidden = false;
}

/** O texto de um campo da regra como valor do arquivo: número, texto ou null (em branco). Serve ao formulário da variável e ao valor próprio do bloco. */
const lerTexto = (bruto, campo, tipo) => {
  if (campo === "passo" || ehNumero(tipo)) {
    const t = bruto.trim().replace(",", ".");
    return t === "" ? null : isNaN(t) ? t : Number(t); // o que não é número segue como texto, para o app recusar com o motivo
  }
  return tipo === "string" ? bruto : bruto.trim() === "" ? null : bruto.trim();
};
const lerCampo = (campo, tipo) => lerTexto($(`#v-${campo}`).value, campo, tipo);

/** Um item por linha (linha em branco não conta); o número que não é número segue como texto, para o app recusar com o motivo. */
const lerItens = (tipo, texto = $("#v-itens").value) => texto.split("\n").map((l) => l.trim()).filter((l) => l !== "").map((l) => (ehNumero(tipo) && l.replace(",", ".") !== "" && !isNaN(l.replace(",", ".")) ? Number(l.replace(",", ".")) : l));

/* o painel do bloco do fluxo de dentro: as variáveis editáveis dele e o valor próprio de cada uma (só o que mudou vai no bloco) */
const ROTULO_DO_CAMPO = { valor: "Valor", inicial: "Valor inicial", passo: "Passo", limite: "Limite (opcional)", minimo: "Mínimo", maximo: "Máximo", itens: "Itens" };
let vezDosValores = 0; // a resposta do App que chega depois de outro bloco ser aberto é descartada

async function mostrarValoresProprios(b) {
  const vez = ++vezDosValores, raiz = $("#valores-proprios");
  const [editaveis, lacos, imagens] = await Promise.all([api().variaveis_editaveis(b.nome), api().lacos_editaveis(b.nome), api().condicoes_editaveis(b.nome)]);
  if (vez !== vezDosValores) return;
  for (const [campo, lista] of [["valores", editaveis], ["lacos", lacos], ["imagens", imagens]]) {
    const nomes = new Set(lista.map((v) => v.nome.toLowerCase()));
    const sobraram = Object.keys(b[campo] ?? {}).filter((n) => !nomes.has(n.toLowerCase()));
    if (!sobraram.length) continue; // de editável que sumiu ou deixou de ser editável: o salvar os recusaria para sempre
    for (const n of sobraram) delete b[campo][n];
    if (!Object.keys(b[campo]).length) delete b[campo];
    atualizarCartao(cartaoDe(b.id), b);
  }
  if (!editaveis.length && !lacos.length && !imagens.length) {
    raiz.replaceChildren(Object.assign(document.createElement("p"), { className: "dica", textContent: "Esse fluxo não tem nada editável." }));
    return;
  }
  const antes = editaveis.length + lacos.length;
  raiz.replaceChildren(...editaveis.map((v, i) => secaoDoValorProprio(b, v, i)), ...lacos.map((l, i) => secaoDoLacoProprio(b, l, editaveis.length + i)),
    ...imagens.map((c, i) => secaoDaCondicaoPropria(b, c, antes + i)));
}

/** A condição editável do fluxo de dentro: o valor próprio é outra área, marcada na resolução do fluxo de dentro, com o print dela (ADR 0008). */
function secaoDaCondicaoPropria(b, c, indice) {
  const id = b.id, secao = document.createElement("section");
  secao.className = "valor-proprio";
  secao.innerHTML = `<span class="titulo-valor"></span><span class="resumo-valor"></span>
    <img class="miniatura-referencia" alt="Imagem de referência do fluxo" hidden>
    <div class="campo-ciclos">
      <label class="chip"><input type="radio" name="uso-${indice}" value="fluxo">Usar o do fluxo</label>
      <label class="chip"><input type="radio" name="uso-${indice}" value="proprio">Valor próprio</label>
    </div>
    <div class="campo-valor ponto-da-cor"><output class="campo ponto-clique ponto-cor"></output>
      <img class="miniatura-referencia propria" alt="Imagem de referência própria" hidden>
      <button type="button" class="botao escolher-teclas"><span class="icone" aria-hidden="true">crop</span><span class="rotulo-marcar"></span></button></div>`;
  secao.querySelector(".titulo-valor").textContent = c.nome;
  secao.querySelector(".resumo-valor").textContent = `Imagem · ${c.modo === "existe" ? "Existe na área" : "A área é igual"} em ${c.x}, ${c.y}`;
  const doFluxo = secao.querySelector(".miniatura-referencia");
  if (c.miniatura) Object.assign(doFluxo, { src: c.miniatura, hidden: false });
  const area = secao.querySelector(".campo-valor"), propria = secao.querySelector(".propria");
  const mostrar = () => {
    const p = bloco(id)?.imagens?.[c.nome];
    secao.querySelector(".ponto-cor").textContent = p ? `X ${p.x} · Y ${p.y} · ${p.largura}×${p.altura}` : "Nenhuma área marcada";
    secao.querySelector(".rotulo-marcar").textContent = p ? "Tirar outro print" : "Marcar a área e tirar o print";
    propria.hidden = true;
    if (p) api().imagem_da_referencia(p.referencia).then((url) => { if (url) Object.assign(propria, { src: url, hidden: false }); });
  };
  const guardar = (valor) => {
    const b = bloco(id);
    if (!b) return;
    const imagens = { ...b.imagens };
    if (valor) imagens[c.nome] = valor; else delete imagens[c.nome];
    if (Object.keys(imagens).length) b.imagens = imagens; else delete b.imagens;
    atualizarCartao(cartaoDe(b.id), b);
    mostrar();
  };
  const marcar = (valor) => { secao.querySelector(`[value=${valor}]`).checked = true; area.hidden = valor === "fluxo"; };
  marcar(b.imagens?.[c.nome] ? "proprio" : "fluxo");
  mostrar();
  for (const r of secao.querySelectorAll("[type=radio]")) r.onchange = () => { marcar(r.value); if (r.value === "fluxo") guardar(null); };
  secao.querySelector(".escolher-teclas").onclick = () => marcarNaTela(false, (marcado) => {
    if (!marcado.area) return avisar("Arraste para marcar uma área.", true);
    const [x, y, largura, altura] = marcado.area;
    guardar({ x, y, largura, altura, referencia: marcado.referencia });
  }, true, c.resolucao);
  return secao;
}

/** O laço editável do fluxo de dentro: só o número muda (vezes, ou voltas ou segundos do limite), nunca o tipo do limite. */
const NUMERO_DO_LACO = { vezes: ["Vezes", 999], voltas: ["Voltas", 99999], segundos: ["Segundos", 86400] };
function secaoDoLacoProprio(b, l, indice) {
  const id = b.id, campo = l.tipo === "repetir" ? "vezes" : Object.keys(l.limite)[0];
  const doFluxo = l.tipo === "repetir" ? l.vezes : l.limite[campo], proprio = b.lacos?.[l.nome]?.[campo];
  const [rotulo, maximo] = NUMERO_DO_LACO[campo];
  const secao = document.createElement("section");
  secao.className = "valor-proprio";
  secao.innerHTML = `<span class="titulo-valor"></span><span class="resumo-valor"></span>
    <div class="campo-ciclos">
      <label class="chip"><input type="radio" name="uso-${indice}" value="fluxo">Usar o do fluxo</label>
      <label class="chip"><input type="radio" name="uso-${indice}" value="proprio">Valor próprio</label>
    </div>
    <div class="campo-valor"><label class="rotulo-campo"></label></div>`;
  secao.querySelector(".titulo-valor").textContent = l.nome;
  secao.querySelector(".resumo-valor").textContent = `Laço · ${l.tipo === "repetir" ? RESUMOS.repetir(l) : `limite de ${doFluxo} ${unidadeDe(doFluxo, campo)}`}`;
  const area = secao.querySelector(".campo-valor");
  const entrada = Object.assign(document.createElement("input"), { type: "number", className: "campo", min: 1, max: maximo, step: 1, inputMode: "numeric", value: proprio ?? doFluxo });
  area.querySelector("label").append(rotulo, entrada);
  const guardar = (valor) => {
    const b = bloco(id);
    if (!b) return;
    const lacos = { ...b.lacos };
    if (valor === null || valor === doFluxo) delete lacos[l.nome]; // só o número alterado vai no bloco
    else lacos[l.nome] = { [campo]: valor };
    if (Object.keys(lacos).length) b.lacos = lacos; else delete b.lacos;
    atualizarCartao(cartaoDe(b.id), b);
  };
  const ler = () => { const t = entrada.value.trim(); return t === "" || isNaN(t) ? t : Number(t); }; // o que não é número segue, para o App recusar com o motivo
  const marcar = (valor) => { secao.querySelector(`[value=${valor}]`).checked = true; area.hidden = valor === "fluxo"; };
  marcar(proprio === undefined ? "fluxo" : "proprio");
  entrada.oninput = () => guardar(ler());
  for (const r of secao.querySelectorAll("[type=radio]")) r.onchange = () => { marcar(r.value); guardar(r.value === "fluxo" ? null : ler()); };
  return secao;
}

function secaoDoValorProprio(b, v, indice) {
  const id = b.id;
  const proprio = b.valores?.[v.nome], campos = v.regra === "lista" ? ["itens"] : CAMPOS_DA_REGRA[v.regra];
  const secao = document.createElement("section");
  secao.className = "valor-proprio";
  secao.innerHTML = `<span class="titulo-valor"></span><span class="resumo-valor"></span>
    <div class="campo-ciclos">
      <label class="chip"><input type="radio" name="uso-${indice}" value="fluxo">Usar o do fluxo</label>
      <label class="chip"><input type="radio" name="uso-${indice}" value="proprio">Valor próprio</label>
    </div>
    <div class="campo-valor"></div>`;
  secao.querySelector(".titulo-valor").textContent = v.nome;
  secao.querySelector(".resumo-valor").textContent = `${v.tipo} · ${RESUMO_DA_REGRA[v.regra](v)}`;
  const area = secao.querySelector(".campo-valor"), entradas = {};
  const unidade = v.tipo === "date" ? " (dias)" : v.tipo === "time" ? ` (${v.unidade})` : "";
  for (const campo of campos) {
    const rotulo = document.createElement("label");
    rotulo.className = "rotulo-campo";
    const entrada = document.createElement(campo === "itens" ? "textarea" : "input");
    entrada.className = "campo";
    entrada.autocomplete = "off";
    entrada.spellcheck = false;
    if (campo === "itens") entrada.rows = 5;
    const atual = proprio && campo in proprio ? proprio[campo] : v[campo];
    entrada.value = campo === "itens" ? atual.map(mostrarValor).join("\n") : mostrarValor(atual ?? "");
    entrada.oninput = atualizar;
    entradas[campo] = entrada;
    rotulo.append(`${ROTULO_DO_CAMPO[campo]}${campo === "passo" ? unidade : ""}`, entrada);
    area.append(rotulo);
  }
  const marcar = (valor) => { secao.querySelector(`[value=${valor}]`).checked = true; area.hidden = valor === "fluxo"; };
  marcar(proprio ? "proprio" : "fluxo");
  const guardar = (campos_alterados) => {
    const b = bloco(id); // o do editor de agora: renomear uma variável troca `estado.blocos`
    if (!b) return;
    const valores = { ...b.valores };
    if (campos_alterados && Object.keys(campos_alterados).length) valores[v.nome] = campos_alterados;
    else delete valores[v.nome];
    if (Object.keys(valores).length) b.valores = valores; else delete b.valores;
    atualizarCartao(cartaoDe(b.id), b);
  };
  function atualizar() {
    const mudados = {};
    for (const [campo, entrada] of Object.entries(entradas)) {
      const lido = campo === "itens" ? lerItens(v.tipo, entrada.value) : lerTexto(entrada.value, campo, v.tipo);
      if (JSON.stringify(lido) !== JSON.stringify(v[campo])) mudados[campo] = lido;
    }
    guardar(mudados);
  }
  for (const r of secao.querySelectorAll("[type=radio]")) r.onchange = () => { marcar(r.value); if (r.value === "fluxo") guardar(null); else atualizar(); };
  return secao;
}

formVariavel.onsubmit = async (evento) => {
  evento.preventDefault();
  const regra = formVariavel.querySelector("[name=regra-variavel]:checked").value;
  const tipo = $("#variavel-tipo").value;
  const v = { nome: $("#variavel-nome").value.trim(), tipo, regra, ...Object.fromEntries(CAMPOS_DA_REGRA[regra].map((c) => [c, lerCampo(c, tipo)])) };
  if (regra === "lista") v.itens = lerItens(tipo);
  if (regra === "juncao") v.arrays = $("#v-arrays").value.split(",").map((n) => n.trim()).filter(Boolean);
  if (regra === "percorrer") Object.assign(v, { array: $("#v-array").value, ordem: $("#v-ordem").value });
  if (v.tipo === "time" && ["progressivo", "regressivo"].includes(regra)) v.unidade = $("#v-unidade").value;
  if ($("#v-editavel").checked && !$("#v-editavel").closest("label").hidden) v.editavel = true;
  const motivo = await api().motivo_da_variavel(v, estado.variaveis.filter((_, i) => i !== emEdicao));
  if (motivo) {
    erroVariavel.textContent = motivo;
    return balancar(formVariavel);
  }
  if (emEdicao === null) estado.variaveis.push(v);
  else {
    const antigo = estado.variaveis[emEdicao];
    estado.variaveis[emEdicao] = v;
    if (antigo.nome !== v.nome) {
      const origem = Object.keys(estado.renomeadas).find((o) => estado.renomeadas[o] === antigo.nome) ?? antigo.nome; // renomeada de novo: segue o nome de quando abriu
      estado.renomeadas[origem] = v.nome;
      estado.blocos = await api().renomear_variavel(estado.blocos, antigo.nome, v.nome); // blocos, textos e condições
      if (ehArray(antigo)) { // e as junções e as variáveis que o usam
        const troca = (n) => (n.toLowerCase() === antigo.nome.toLowerCase() ? v.nome : n);
        estado.variaveis = estado.variaveis.map((o) => (o.regra === "juncao" ? { ...o, arrays: o.arrays.map(troca) } : o.regra === "percorrer" ? { ...o, array: troca(o.array) } : o));
      }
      desenhar();
    }
  }
  fecharFormulario();
  mostrarVariaveis();
  $("#nova-variavel").focus();
};
for (const r of formVariavel.querySelectorAll("[name=regra-variavel]")) r.onchange = mostrarCamposDaRegra;
$("#variavel-tipo").onchange = () => {
  const tipo = $("#variavel-tipo").value;
  if (grupoDe(tipo) !== grupoDe(tipoDoFormulario)) preencherCampos({}, PADRAO_DOS_CAMPOS[grupoDe(tipo)]); // de outro grupo, os valores de antes não servem
  tipoDoFormulario = tipo;
  mostrarCamposDaRegra();
};
formVariavel.querySelector(".cancelar-variavel").onclick = () => { fecharFormulario(); $("#nova-variavel").focus(); };
$("#nova-variavel").onclick = () => abrirFormulario(null);
painelVariaveis.querySelector(".fechar").onclick = fecharVariaveis;

/** Apagar pede confirmação; uma variável em uso é recusada, dizendo onde. */
async function apagarVariavel(indice) {
  const { nome } = estado.variaveis[indice];
  const usos = await api().usos_da_variavel(estado.blocos, nome, estado.variaveis);
  if (usos.length) {
    recusaVariavel.querySelector("p").textContent = `Não dá para apagar “${nome}”: ela é usada em`;
    recusaVariavel.querySelector("ul").replaceChildren(...usos.map((u) => Object.assign(document.createElement("li"), { textContent: u })));
    recusaVariavel.hidden = false;
    return balancar(recusaVariavel);
  }
  modalApagarDecisao.querySelector("h2").textContent = "Apagar a variável";
  modalApagarDecisao.querySelector("p").textContent = `A variável ${nome} será apagada do fluxo.`;
  if (await abrir(modalApagarDecisao) !== "ok") return;
  estado.variaveis.splice(indice, 1);
  mostrarVariaveis();
}

/* marcar na tela: o App esconde o editor e abre o print; a página busca o resultado a cada 100 ms, como na escolha de teclas */
let buscaDaMarcacao = null;

function mostrarPonto(b) {
  $("#ponto-clique").textContent = b.x === null || b.x === undefined ? "Nenhum ponto marcado" : `X ${b.x} · Y ${b.y}`;
}

function mostrarClicarEm(b) {
  for (const r of painel.querySelectorAll("[name=procurar]")) r.checked = r.value === b.modo;
  for (const r of painel.querySelectorAll("[name=onde-clicar]")) r.checked = r.value === b.onde;
  $("#clicar-texto").hidden = b.modo !== "texto";
  $("#clicar-imagem").hidden = b.modo !== "imagem";
  $("#area-de-procura").hidden = b.modo === "texto" && b.onde !== "area";
  $("#texto-clicar").value = b.texto ?? "";
  $("#area-clicar").textContent = b.x === null || b.x === undefined ? "Nenhuma área marcada" : `X ${b.x} · Y ${b.y} · ${b.largura}×${b.altura}`;
  $("#tirar-print-clicar .rotulo-marcar").textContent = b.referencia ? "Tirar outro print" : "Tirar o print do elemento";
  const miniatura = $("#miniatura-clicar");
  miniatura.hidden = true;
  if (b.referencia) api().imagem_da_referencia(b.referencia).then((url) => { if (url && selecionado === b.id && b.referencia) { miniatura.src = url; miniatura.hidden = false; } });
  $("#semelhanca-clicar").value = b.semelhanca ?? "";
  $("#prazo-clicar").value = b.prazo ?? "";
}

for (const r of painel.querySelectorAll("[name=procurar]")) r.onchange = () => {
  const b = bloco(selecionado);
  if (b?.tipo !== "clicar_em" || b.modo === r.value) return;
  const { id, botao, duplo, prazo } = b;
  for (const k of Object.keys(b)) delete b[k];
  Object.assign(b, r.value === "texto" ? { tipo: "clicar_em", modo: "texto", texto: null, onde: "tela" } : ACOES.clicar_em.novo(), { id, botao, duplo, prazo });
  atualizarCartao(cartaoDe(id), b);
  mostrarClicarEm(b);
};
for (const r of painel.querySelectorAll("[name=onde-clicar]")) r.onchange = () => {
  const b = bloco(selecionado);
  if (b?.tipo !== "clicar_em" || b.onde === r.value) return;
  b.onde = r.value;
  if (b.onde === "area") Object.assign(b, { x: null, y: null, largura: null, altura: null });
  else delete b.x, delete b.y, delete b.largura, delete b.altura;
  atualizarCartao(cartaoDe(b.id), b);
  mostrarClicarEm(b);
};
$("#texto-clicar").oninput = () => ajustar({ texto: $("#texto-clicar").value.trim() === "" ? null : $("#texto-clicar").value });
$("#marcar-area-clicar").onclick = () => marcarNaTela(false, (marcado) => {
  const alvo = bloco(selecionado);
  if (alvo?.tipo !== "clicar_em") return;
  if (!marcado.area) return avisar("Arraste para marcar uma área.", true);
  [alvo.x, alvo.y, alvo.largura, alvo.altura] = marcado.area;
  atualizarCartao(cartaoDe(alvo.id), alvo);
  mostrarClicarEm(alvo);
});
$("#tirar-print-clicar").onclick = () => marcarNaTela(false, (marcado) => {
  const alvo = bloco(selecionado);
  if (alvo?.tipo !== "clicar_em") return;
  alvo.referencia = marcado.referencia;
  atualizarCartao(cartaoDe(alvo.id), alvo);
  mostrarClicarEm(alvo);
}, true);
$("#semelhanca-clicar").oninput = () => {
  const n = $("#semelhanca-clicar").value === "" ? NaN : Number($("#semelhanca-clicar").value);
  if (Number.isInteger(n) && n >= 1 && n <= 100) ajustar({ semelhanca: n });
};
$("#prazo-clicar").oninput = () => {
  const n = Math.round(Number($("#prazo-clicar").value) * 10) / 10;
  if ($("#prazo-clicar").value !== "" && n >= 0 && n <= 3600) ajustar({ prazo: n });
};
for (const campo of [$("#semelhanca-clicar"), $("#prazo-clicar")]) campo.onblur = () => { campo.value = bloco(selecionado)?.[campo.id === "prazo-clicar" ? "prazo" : "semelhanca"] ?? ""; };

/** Abre a janela de marcar e, quando o usuário marca, chama `aoMarcar` com o resultado. `cor`: pede também a cor do pixel (só de um ponto).
 * `referencia`: só vale uma área, e o App tira o print dela (o nome vem em `referencia`). */
async function marcarNaTela(cor, aoMarcar, referencia = false, resolucao = undefined) {
  if (buscaDaMarcacao !== null) return;
  const motivo = await api().iniciar_marcacao(resolucao ?? estado.resolucao, cor, referencia);
  if (motivo) return avisar(motivo, true);
  buscaDaMarcacao = setInterval(async () => {
    const marcado = await api().marcacao();
    if (!marcado) return;
    clearInterval(buscaDaMarcacao);
    buscaDaMarcacao = null;
    if (marcado.cancelada) return marcado.motivo && avisar(marcado.motivo, true);
    if (resolucao === undefined) estado.resolucao ??= marcado.resolucao; // o primeiro ponto define a resolução do fluxo; a área própria é do fluxo de dentro
    aoMarcar(marcado);
  }, 100);
}

$("#marcar-na-tela").onclick = () => {
  const b = bloco(selecionado);
  if (b) marcarNaTela(false, (marcado) => {
    const [x, y] = marcado.ponto ?? [marcado.area[0] + Math.floor(marcado.area[2] / 2), marcado.area[1] + Math.floor(marcado.area[3] / 2)];
    const alvo = bloco(b.id);
    if (!alvo) return;
    Object.assign(alvo, { x, y });
    atualizarCartao(cartaoDe(alvo.id), alvo);
    if (selecionado === alvo.id) mostrarPonto(alvo);
  });
};

/* a combinação de teclas: o App espera o aperto e a página o busca a cada 100 ms; Esc cancela */
let buscaDeTeclas = null;
const botaoTeclas = $("#escolher-teclas");

function mostrarTeclas(b) {
  botaoTeclas.toggleAttribute("data-escolhendo", buscaDeTeclas !== null);
  botaoTeclas.querySelector(".teclas-atuais").textContent = buscaDeTeclas !== null ? "Aperte as teclas…" : b.atalho?.nome ?? "Escolher teclas";
}

function cancelarEscolhaDeTeclas() {
  if (buscaDeTeclas === null) return false;
  clearInterval(buscaDeTeclas);
  buscaDeTeclas = null;
  api().cancelar_escolha();
  return true;
}

botaoTeclas.onclick = async () => {
  const b = bloco(selecionado);
  if (!b || cancelarEscolhaDeTeclas()) return b && mostrarTeclas(b);
  const motivo = await api().escolher_teclas();
  if (motivo) return avisar(motivo, true);
  const alvo = b.id;
  buscaDeTeclas = setInterval(async () => {
    const atalho = await api().teclas_escolhidas();
    if (!atalho || buscaDeTeclas === null) return;
    clearInterval(buscaDeTeclas);
    buscaDeTeclas = null;
    const escolhido = bloco(alvo);
    if (escolhido) Object.assign(escolhido, { atalho });
    if (escolhido) atualizarCartao(cartaoDe(alvo), escolhido);
    if (selecionado === alvo) mostrarTeclas(escolhido);
  }, 100);
  mostrarTeclas(b);
};

/* o quadro infinito: a vista é um deslocamento (x, y, em px da tela) e uma escala (z) aplicados ao #mundo */
const ZOOM_MIN = .25, ZOOM_MAX = 2;
const vista = { x: 0, y: 0, z: 1 };
const entre = (v, a, b) => Math.min(b, Math.max(a, v));

function aplicarVista(animar = false) {
  if (animar && !semMovimento.matches) {
    mundo.classList.add("deslizando");
    mundo.addEventListener("transitionend", () => mundo.classList.remove("deslizando"), { once: true });
  } else mundo.classList.remove("deslizando");
  mundo.style.transform = `translate(${vista.x}px, ${vista.y}px) scale(${vista.z})`;
  $("#zoom-valor").textContent = `${Math.round(vista.z * 100)}%`;
}

/** Onde um ponto da tela cai no quadro (em px do quadro). */
function paraOMundo(cx, cy) {
  const r = area.getBoundingClientRect();
  return [(cx - r.left - vista.x) / vista.z, (cy - r.top - vista.y) / vista.z];
}

/** A faixa da tela que o painel lateral não cobre. */
const larguraLivre = () => area.clientWidth - (document.body.hasAttribute("data-painel") ? 392 : 0);

/** Enquadra o fluxo inteiro (sem ampliar além de 100%) na área livre. */
function centralizar({ animar = true } = {}) {
  const margem = 56, largura = larguraLivre(), altura = area.clientHeight;
  const w = fila.offsetWidth, h = Math.max(fila.offsetHeight, 1);
  vista.z = entre(Math.min(1, (largura - 2 * margem) / w, (altura - 2 * margem) / h), ZOOM_MIN, ZOOM_MAX);
  vista.x = (largura - w * vista.z) / 2;
  vista.y = fila.offsetHeight ? Math.max(margem, (altura - h * vista.z) / 2) : margem;
  aplicarVista(animar);
}

/** Onde o elemento está em relação à fila principal, em px do quadro (os cartões dos ramos estão dentro de outros elementos posicionados). */
function naFila(el) {
  let x = 0, y = 0;
  for (; el && el !== fila; el = el.offsetParent) {
    x += el.offsetLeft;
    y += el.offsetTop;
  }
  return [x, y];
}

/** Leva a vista, se preciso, até o cartão ficar inteiro na área livre. */
function revelar(li) {
  if (!li) return;
  const margem = 28, largura = larguraLivre(), altura = area.clientHeight;
  const [lx, ly] = naFila(li);
  const x0 = lx * vista.z + vista.x, y0 = ly * vista.z + vista.y;
  const x1 = x0 + li.offsetWidth * vista.z, y1 = y0 + li.offsetHeight * vista.z;
  const ajuste = (a, b, tam) => (b - a > tam - 2 * margem ? (tam - (a + b)) / 2 : a < margem ? margem - a : b > tam - margem ? tam - margem - b : 0);
  const dx = ajuste(x0, x1, largura), dy = ajuste(y0, y1, altura);
  if (!dx && !dy) return;
  vista.x += dx;
  vista.y += dy;
  aplicarVista(true);
}

$("#centralizar").onclick = () => centralizar();

area.addEventListener("wheel", (evento) => {
  evento.preventDefault();
  if (evento.ctrlKey) { // Ctrl+roda (e o beliscar do touchpad): zoom em torno do cursor
    const r = area.getBoundingClientRect(), cx = evento.clientX - r.left, cy = evento.clientY - r.top;
    const z = entre(vista.z * Math.exp(-evento.deltaY * .002), ZOOM_MIN, ZOOM_MAX);
    vista.x = cx - (cx - vista.x) * z / vista.z;
    vista.y = cy - (cy - vista.y) * z / vista.z;
    vista.z = z;
  } else {
    vista.x -= evento.shiftKey && !evento.deltaX ? evento.deltaY : evento.deltaX;
    vista.y -= evento.shiftKey && !evento.deltaX ? 0 : evento.deltaY;
  }
  aplicarVista();
}, { passive: false });

/* arrastar o fundo move a vista */
area.addEventListener("pointerdown", (evento) => {
  if (evento.button !== 0 || evento.target.closest(".cartao, .rotulo-ramo, .vazio-ramo")) return;
  let x = evento.clientX, y = evento.clientY;
  area.classList.add("movendo");
  area.setPointerCapture(evento.pointerId);
  const mover = (e) => {
    vista.x += e.clientX - x;
    vista.y += e.clientY - y;
    x = e.clientX;
    y = e.clientY;
    aplicarVista();
  };
  const largar = () => {
    area.classList.remove("movendo");
    area.removeEventListener("pointermove", mover);
    area.removeEventListener("pointerup", largar);
    area.removeEventListener("pointercancel", largar);
  };
  area.addEventListener("pointermove", mover);
  area.addEventListener("pointerup", largar);
  area.addEventListener("pointercancel", largar);
});

/* arrastar um cartão (§2.14): começa ao mover mais de 10px, Esc cancela, as bordas rolam a vista, o alvo ganha contorno tracejado.
   O alvo é "uma posição numa fila"; cada fila é um [data-fila] com o caminho dela na árvore: [] é a principal, [2, "entao"] um ramo. */
let arrasto = null; // { li, lis (os cartões que vão juntos), grupo (se leva a Seleção), id, x0, y0, x, y, mundo0, ativo, quadro, alvo }
let acabouDeArrastar = false; // o clique que sobra do soltar não seleciona

/** A lista de blocos de uma fila, a partir do caminho: pares (posição do bloco, nome do ramo). */
function listaDe(caminho) {
  let lista = estado.blocos;
  for (let i = 0; i < caminho.length; i += 2) lista = lista[caminho[i]][caminho[i + 1]];
  return lista;
}

fila.addEventListener("pointerdown", (evento) => {
  const li = evento.target.closest(".cartao")?.closest(".bloco"); // pegar pelo ramo ou pelas linhas não arrasta a decisão
  if (evento.button !== 0 || arrasto || !li || evento.target.closest(".mais-bloco")) return;
  const id = Number(li.dataset.id), grupo = selecao.has(id);
  arrasto = { li, lis: grupo ? [...topos()].map((b) => cartaoDe(b.id)) : [li], grupo, id, x0: evento.clientX, y0: evento.clientY, x: evento.clientX, y: evento.clientY, mundo0: paraOMundo(evento.clientX, evento.clientY), ativo: false };
  document.addEventListener("pointermove", moverArrasto);
  document.addEventListener("pointerup", soltarArrasto);
  document.addEventListener("pointercancel", soltarArrasto);
});

function moverArrasto(evento) {
  arrasto.x = evento.clientX;
  arrasto.y = evento.clientY;
  if (!arrasto.ativo) {
    if (Math.hypot(arrasto.x - arrasto.x0, arrasto.y - arrasto.y0) <= 10) return;
    arrasto.ativo = true;
    fecharMenu();
    for (const l of arrasto.lis) l.classList.add("arrastando");
    document.body.classList.add("arrastando-bloco");
    arrasto.quadro = requestAnimationFrame(() => rolarNasBordas(arrasto, atualizarArrasto));
  }
  atualizarArrasto();
}

function atualizarArrasto() {
  const a = arrasto, [wx, wy] = paraOMundo(a.x, a.y);
  for (const l of a.lis) l.style.translate = `${wx - a.mundo0[0]}px ${wy - a.mundo0[1]}px`;
  a.alvo = alvoDeSoltura(wx, wy);
  for (const f of document.querySelectorAll("[data-fila]")) f.classList.toggle("alvo-queda", f === a.alvo.fila);
  marcador.classList.toggle("visivel", Boolean(a.alvo.marca));
  if (a.alvo.marca) Object.assign(marcador.style, { left: `${a.alvo.marca.left}px`, width: `${a.alvo.marca.width}px`, top: `${a.alvo.marca.top}px` });
}

/** A fila mais perto do ponto (nunca uma de dentro dos cartões arrastados) e o índice onde eles entram nela (sem contar eles). */
function alvoDeSoltura(wx, wy) {
  const filas = [...document.querySelectorAll("[data-fila]")].filter((f) => !arrasto.lis.some((l) => l.contains(f)));
  const distancia = (f) => {
    const [x, y] = naFila(f);
    return Math.hypot(Math.max(x - wx, 0, wx - x - f.offsetWidth), Math.max(y - wy, 0, wy - y - f.offsetHeight));
  };
  const el = filas.reduce((a, b) => (distancia(b) <= distancia(a) ? b : a)); // num empate vence a de dentro: vem depois no documento
  const [ex] = naFila(el);
  const cartoesDaFila = [...el.querySelectorAll(":scope > .bloco")].filter((li) => !arrasto.lis.includes(li));
  const topo = (li) => naFila(li)[1], fim = (li) => topo(li) + li.offsetHeight;
  const achado = cartoesDaFila.findIndex((li) => wy < topo(li) + li.offsetHeight / 2);
  const indice = achado < 0 ? cartoesDaFila.length : achado;
  let marca = null;
  if (cartoesDaFila.length) {
    const y = indice === 0 ? topo(cartoesDaFila[0]) - 23 : indice === cartoesDaFila.length ? fim(cartoesDaFila[indice - 1]) + 23 : (fim(cartoesDaFila[indice - 1]) + topo(cartoesDaFila[indice])) / 2;
    marca = { left: ex - 12, width: el.offsetWidth + 24, top: y - 2 };
  }
  const caminho = JSON.parse(el.dataset.fila);
  const atual = listaDe(caminho).findIndex((b) => b.id === arrasto.id);
  return { fila: el, caminho, indice, marca, mudou: arrasto.grupo || atual !== indice };
}

/** Perto da borda da área a vista anda sozinha (§2.14), no arrastar de cartões e na caixa da seleção. `gesto`: { x, y, quadro }. */
function rolarNasBordas(gesto, atualizar) {
  const r = area.getBoundingClientRect(), zona = 70;
  const empurrao = (v, a, b) => (v < a + zona ? (a + zona - v) : v > b - zona ? -(v - b + zona) : 0);
  const dx = empurrao(gesto.x, r.left, r.right), dy = empurrao(gesto.y, r.top, r.bottom);
  if (dx || dy) {
    const passo = (d) => Math.sign(d) * Math.min(18, 3 + Math.abs(d) / 3);
    vista.x += passo(dx);
    vista.y += passo(dy);
    aplicarVista();
    atualizar();
  }
  gesto.quadro = requestAnimationFrame(() => rolarNasBordas(gesto, atualizar));
}

function soltarArrasto(evento, cancelar = false) {
  const a = arrasto;
  arrasto = null;
  document.removeEventListener("pointermove", moverArrasto);
  document.removeEventListener("pointerup", soltarArrasto);
  document.removeEventListener("pointercancel", soltarArrasto);
  if (!a.ativo) return;
  cancelAnimationFrame(a.quadro);
  acabouDeArrastar = true;
  const liberar = () => setTimeout(() => (acabouDeArrastar = false)); // depois do clique que vem do soltar
  if (cancelar) addEventListener("pointerup", liberar, { once: true, capture: true }); // Esc: o mouse ainda está apertado
  else liberar();
  document.body.classList.remove("arrastando-bloco");
  marcador.classList.remove("visivel");
  for (const f of document.querySelectorAll("[data-fila]")) f.classList.remove("alvo-queda");
  const desfeito = cancelar || evento?.type === "pointercancel";
  if (!desfeito && a.alvo?.mudou) {
    const destino = listaDe(a.alvo.caminho), movidos = a.grupo ? [...topos()] : [bloco(a.id)]; // o destino antes de tirar os cartões: o caminho conta posições
    for (const b of movidos) {
      const { lista, indice } = achar(b.id);
      lista.splice(indice, 1);
    }
    destino.splice(a.alvo.indice, 0, ...movidos);
    for (const l of a.lis) l.classList.remove("arrastando");
    desenhar(); // o FLIP parte de onde os cartões foram soltos
    return;
  }
  for (const l of a.lis) {
    const de = l.style.translate;
    l.classList.remove("arrastando");
    l.style.translate = "";
    l.animate({ translate: [de, "0 0"] }, { duration: ms(400), easing: "cubic-bezier(0.34, 1.56, 0.64, 1)" });
  }
}

fila.addEventListener("click", (evento) => {
  if (!acabouDeArrastar) return;
  evento.stopPropagation();
  evento.preventDefault();
}, true);
document.addEventListener("keydown", (evento) => {
  if (evento.key !== "Escape" || !arrasto?.ativo && !caixa?.ativo) return;
  evento.preventDefault();
  evento.stopPropagation();
  if (arrasto) soltarArrasto(null, true);
  else soltarCaixa(null, true);
}, true);

/* a caixa da Seleção: arrastar com o botão direito no fundo. Começa ao mover mais de 10px; toca um cartão, mesmo em parte, e ele entra;
   Ctrl soma à seleção de antes; Esc cancela; as bordas rolam a vista. */
const caixaSelecao = $("#caixa-selecao");
let caixa = null; // { x0, y0, x, y (px da tela), mundo0 (o começo, preso ao quadro), base (a seleção somada), ids, ativo, quadro }
/** Os ids marcados agora: a Seleção, ou o bloco selecionado sozinho. */
const marcados = () => (selecao.size ? selecao : new Set(selecionado === null ? [] : [selecionado]));
function marcarCartoes(ids) {
  for (const li of fila.querySelectorAll(".bloco")) {
    const sim = ids.has(Number(li.dataset.id));
    li.querySelector(".cartao").toggleAttribute("data-selecionado", sim);
    li.querySelector(".selecionar-bloco").setAttribute("aria-pressed", sim);
  }
}
/** Os blocos da Seleção que não estão dentro de outro selecionado, na ordem do fluxo: são eles que se movem e se apagam. */
function* topos(lista = estado.blocos) {
  for (const b of lista) {
    if (selecao.has(b.id)) yield b;
    else for (const f of FILAS) if (b[f]) yield* topos(b[f]);
  }
}

area.addEventListener("contextmenu", (evento) => evento.preventDefault());
area.addEventListener("pointerdown", (evento) => {
  if (evento.button !== 2 || arrasto || caixa || evento.target.closest(".cartao")) return;
  const base = evento.ctrlKey ? new Set(marcados()) : new Set();
  caixa = { x0: evento.clientX, y0: evento.clientY, x: evento.clientX, y: evento.clientY, mundo0: paraOMundo(evento.clientX, evento.clientY), base, ids: base, ativo: false };
  document.addEventListener("pointermove", moverCaixa);
  document.addEventListener("pointerup", soltarCaixa);
  document.addEventListener("pointercancel", soltarCaixa);
});

function moverCaixa(evento) {
  caixa.x = evento.clientX;
  caixa.y = evento.clientY;
  if (!caixa.ativo) {
    if (Math.hypot(caixa.x - caixa.x0, caixa.y - caixa.y0) <= 10) return;
    caixa.ativo = true;
    fecharMenu();
    caixaSelecao.classList.add("visivel");
    caixa.quadro = requestAnimationFrame(() => rolarNasBordas(caixa, atualizarCaixa));
  }
  atualizarCaixa();
}

function atualizarCaixa() {
  const c = caixa, r = area.getBoundingClientRect();
  const ax = c.mundo0[0] * vista.z + vista.x + r.left, ay = c.mundo0[1] * vista.z + vista.y + r.top;
  const esq = Math.min(ax, c.x), dir = Math.max(ax, c.x), topo = Math.min(ay, c.y), baixo = Math.max(ay, c.y);
  Object.assign(caixaSelecao.style, { left: `${esq - r.left}px`, top: `${topo - r.top}px`, width: `${dir - esq}px`, height: `${baixo - topo}px` });
  c.ids = new Set(c.base);
  for (const li of fila.querySelectorAll(".bloco")) {
    const k = li.querySelector(".cartao").getBoundingClientRect();
    if (k.right >= esq && k.left <= dir && k.bottom >= topo && k.top <= baixo) c.ids.add(Number(li.dataset.id));
  }
  marcarCartoes(c.ids);
}

function soltarCaixa(evento, cancelar = false) {
  const c = caixa;
  caixa = null;
  document.removeEventListener("pointermove", moverCaixa);
  document.removeEventListener("pointerup", soltarCaixa);
  document.removeEventListener("pointercancel", soltarCaixa);
  if (!c.ativo) return;
  cancelAnimationFrame(c.quadro);
  caixaSelecao.classList.remove("visivel");
  if (cancelar || evento?.type === "pointercancel") return marcarCartoes(marcados());
  if (c.ids.size === 1) selecionar([...c.ids][0], { abrirPainel: !painel.inert });
  else {
    selecionar(null);
    selecao = c.ids;
    marcarCartoes(selecao);
  }
  $("#anuncio-selecao").textContent = c.ids.size ? `${c.ids.size} ${c.ids.size === 1 ? "bloco selecionado" : "blocos selecionados"}` : "Nenhum bloco selecionado";
}

/* adicionar, duplicar e apagar */
function adicionar(modelo, { abrirPainel = false } = {}) {
  let lista = estado.blocos, indice = lista.length; // sem seleção, no fim do fluxo
  if (selecionado !== null) {
    const achado = achar(selecionado);
    [lista, indice] = [achado.lista, achado.indice + 1]; // abaixo do selecionado, na fila dele
  } else if (ramoSelecionado) {
    lista = bloco(ramoSelecionado.id)[ramoSelecionado.ramo];
    indice = lista.length;
  }
  const novo = comId(modelo);
  lista.splice(indice, 0, novo);
  desenhar([novo.id]);
  selecionar(novo.id, { abrirPainel: abrirPainel || !painel.inert }); // clicar no cartão é que abre o painel; adicionar em sequência não o abre a cada bloco
  revelar(cartaoDe(novo.id));
}

function duplicar(id) {
  const { bloco: original, lista, indice } = achar(id);
  const copia = comId(structuredClone(semIds(original))); // cópia funda: as condições e os ramos de uma não são os da outra
  lista.splice(indice + 1, 0, copia);
  desenhar([copia.id]);
  selecionar(selecionado === null ? null : copia.id, { abrirPainel: !painel.inert });
}

async function apagar(id) {
  const original = bloco(id);
  if (!original) return;
  if (FILAS.some((f) => original[f]?.length)) {
    const laco = ehLaco(original);
    modalApagarDecisao.querySelector("h2").textContent = laco ? "Apagar o laço" : "Apagar a decisão";
    modalApagarDecisao.querySelector("p").textContent = laco ? "Os blocos que estão dentro deste laço também serão apagados." : "Os blocos que estão nos ramos desta decisão também serão apagados.";
    if (await abrir(modalApagarDecisao) !== "ok") return;
  }
  const li = cartaoDe(id);
  if (li) {
    await li.animate({ opacity: [1, 0], transform: ["none", "scale(.9)"] }, { duration: ms(250), easing: "ease-in-out", fill: "forwards" }).finished;
  }
  const achado = achar(id);
  if (!achado) return;
  achado.lista.splice(achado.indice, 1);
  if (selecionado !== null && !bloco(selecionado) || ramoSelecionado && !bloco(ramoSelecionado.id) || [...selecao].some((id) => !bloco(id))) selecionar(null); // o apagado, ou algo dentro dele, estava selecionado
  desenhar();
}

/** Apaga a Seleção de uma vez, sem perguntar. */
async function apagarSelecao() {
  const apagados = [...topos()];
  selecionar(null);
  await Promise.all(apagados.map((b) => cartaoDe(b.id)?.animate({ opacity: [1, 0], transform: ["none", "scale(.9)"] }, { duration: ms(250), easing: "ease-in-out", fill: "forwards" }).finished));
  for (const b of apagados) {
    const achado = achar(b.id);
    achado?.lista.splice(achado.indice, 1);
  }
  desenhar();
}

/* menu de ações: nasce do elemento que o abriu, com a cascata de entrada e de saída */
let ancoraDoMenu = null;
let versaoDoMenu = 0;

function abrirMenu(ancora, itens, referencia = ancora) {
  if (ancoraDoMenu === ancora) return fecharMenu({ foco: true });
  if (menu.matches(":popover-open")) menu.hidePopover();
  versaoDoMenu++;
  ancoraDoMenu = ancora;
  ancora.setAttribute("aria-expanded", "true");
  referencia.classList.add("aberto");
  menu.classList.remove("saindo");
  menu.replaceChildren(...itens.map(({ icone, titulo, acao, destrutiva }, i) => {
    const botao = document.createElement("button");
    botao.type = "button";
    botao.setAttribute("role", "menuitem");
    botao.className = `acao${destrutiva ? " destrutiva" : ""}`;
    botao.style.setProperty("--i", i);
    botao.innerHTML = '<span class="icone" aria-hidden="true"></span><span class="titulo"></span>';
    botao.querySelector(".icone").textContent = icone;
    botao.querySelector(".titulo").textContent = titulo;
    botao.onclick = async () => {
      await fecharMenu({ foco: false });
      acao();
    };
    return botao;
  }));
  menu.referencia = referencia;
  menu.setAttribute("aria-label", ancora.getAttribute("aria-label"));
  menu.showPopover();
  const caixa = ancora.getBoundingClientRect(), folga = 12;
  const { clientWidth: largura, clientHeight: altura } = document.documentElement;
  const w = menu.offsetWidth, h = menu.offsetHeight;
  const abaixo = caixa.bottom + 8 + h <= altura - folga;
  menu.dataset.sentido = abaixo ? "abaixo" : "acima";
  menu.style.left = `${Math.max(folga, Math.min(caixa.right - w, largura - w - folga))}px`;
  menu.style.top = `${abaixo ? caixa.bottom + 8 : Math.max(folga, caixa.top - 8 - h)}px`;
  menu.querySelector(".acao").focus({ preventScroll: true });
}

async function fecharMenu({ foco = false } = {}) {
  const ancora = ancoraDoMenu;
  if (!ancora) return;
  ancoraDoMenu = null;
  const versao = ++versaoDoMenu;
  ancora.setAttribute("aria-expanded", "false");
  menu.referencia?.classList.remove("aberto");
  if (foco) ancora.focus({ preventScroll: true });
  menu.classList.add("saindo");
  await Promise.all(menu.getAnimations({ subtree: true }).map((a) => a.finished.catch(() => {})));
  if (versao !== versaoDoMenu) return;
  menu.hidePopover();
  menu.classList.remove("saindo");
}

menu.addEventListener("keydown", (evento) => {
  const acoes = [...menu.querySelectorAll(".acao")], i = acoes.indexOf(document.activeElement);
  if (evento.key === "ArrowDown" || evento.key === "ArrowUp") {
    evento.preventDefault();
    acoes[(i + (evento.key === "ArrowDown" ? 1 : -1) + acoes.length) % acoes.length].focus();
  } else if (evento.key === "Tab") {
    evento.preventDefault();
    fecharMenu({ foco: true });
  }
});

$("#abrir-menu").onclick = (evento) => abrirMenu(evento.currentTarget, [
  { icone: "save", titulo: "Salvar", acao: salvar },
  { icone: "delete_sweep", titulo: "Descartar", acao: descartar, destrutiva: true },
]);

/* a torre de blocos */
let versaoDaTorre = 0;

function abrirTorre() {
  versaoDaTorre++;
  torre.classList.remove("saindo");
  if (torre.matches(":popover-open")) torre.hidePopover();
  mostrarCategorias();
  torre.showPopover();
  botaoMais.setAttribute("aria-expanded", "true");
  torre.querySelector("[data-categoria=gravacoes]").focus({ preventScroll: true });
}

async function fecharTorre({ foco = false } = {}) {
  if (!torre.matches(":popover-open") || torre.classList.contains("saindo")) return;
  const versao = ++versaoDaTorre;
  botaoMais.setAttribute("aria-expanded", "false");
  if (foco) botaoMais.focus({ preventScroll: true });
  torre.classList.add("saindo");
  await Promise.all(torre.getAnimations({ subtree: true }).map((a) => a.finished.catch(() => {})));
  if (versao !== versaoDaTorre) return;
  torre.hidePopover();
  torre.classList.remove("saindo");
}

function mostrarCategorias() {
  torre.querySelector(".categorias").hidden = false;
  for (const lista of torre.querySelectorAll("[data-de]")) lista.hidden = true;
}

botaoMais.onclick = () => (torre.matches(":popover-open") && !torre.classList.contains("saindo") ? fecharTorre() : abrirTorre());
torre.querySelector("[data-categoria=gravacoes]").onclick = async () => {
  await lerGravacoes();
  torre.querySelector(".categorias").hidden = true;
  torre.querySelector(".gravacoes").hidden = false;
  $("#busca-gravacoes").value = "";
  filtrarGravacoes();
  $("#busca-gravacoes").focus();
};
torre.querySelector("[data-categoria=fluxos]").onclick = async () => {
  await lerGravacoes();
  torre.querySelector(".categorias").hidden = true;
  torre.querySelector(".fluxos").hidden = false;
  $("#lista-fluxos .opcao")?.focus();
};
for (const voltar of torre.querySelectorAll(".voltar")) {
  voltar.onclick = () => {
    const categoria = voltar.closest("[data-de]").dataset.de;
    mostrarCategorias();
    torre.querySelector(`[data-categoria=${categoria}]`).focus();
  };
}
/** As opções de uma categoria da torre: cada uma adiciona o bloco novo e fecha a torre. */
const ofertasDe = (blocos) => Object.entries(blocos).map(([tipo, { oferta, novo }]) => {
  const opcao = document.createElement("button");
  opcao.type = "button";
  opcao.className = "opcao";
  opcao.setAttribute("aria-label", `Adicionar ${oferta}`);
  opcao.innerHTML = '<span class="icone" aria-hidden="true"></span><span class="texto"></span>';
  opcao.querySelector(".icone").textContent = ICONE_DO_BLOCO[tipo];
  opcao.querySelector(".texto").textContent = oferta;
  opcao.onclick = () => {
    fecharTorre({ foco: true });
    adicionar(novo(), { abrirPainel: tipo !== "print" });
  };
  return opcao;
});
$("#lista-acoes").replaceChildren(...ofertasDe(ACOES));
$("#lista-decisoes").replaceChildren(...ofertasDe(DECISOES));
$("#lista-lacos").replaceChildren(...ofertasDe(LACOS));
torre.querySelector("[data-categoria=variaveis]").onclick = () => {
  fecharTorre();
  abrirVariaveis();
  $("#nova-variavel").focus();
};
for (const categoria of ["decisoes", "lacos", "acoes"]) {
  torre.querySelector(`[data-categoria=${categoria}]`).onclick = () => {
    torre.querySelector(".categorias").hidden = true;
    torre.querySelector(`.${categoria}`).hidden = false;
    $(`#lista-${categoria} .opcao`).focus();
  };
}

function filtrarGravacoes() {
  const achou = filtrarOfertas(ofertas, $("#busca-gravacoes").value, "");
  $("#sem-resultado").hidden = achou || !ofertas.length;
}

$("#busca-gravacoes").oninput = filtrarGravacoes;
$("#busca-gravacoes").onkeydown = (evento) => {
  if (evento.key === "Enter") ofertas.find((o) => !o.opcao.hidden)?.opcao.click();
};

/** Lê as gravações e os fluxos que existem agora: a torre os oferece e os cartões apontam o que sumiu. */
async function lerGravacoes() {
  const [{ gravacoes }, { fluxos }, oferecidos] = await Promise.all([api().listar(), api().listar_fluxos(), api().fluxos_para_o_bloco(estado.original)]);
  existentes = new Set(gravacoes.map((g) => g.nome));
  fluxosExistentes = new Set(fluxos.map((f) => f.nome));
  $("#lista-fluxos").replaceChildren(...oferecidos.map(({ nome, icone }) => {
    const opcao = document.createElement("button");
    opcao.type = "button";
    opcao.className = "opcao";
    opcao.setAttribute("aria-label", `Adicionar ${nome}`);
    opcao.innerHTML = '<span class="icone" aria-hidden="true"></span><span class="texto"></span>';
    opcao.querySelector(".icone").textContent = icone || "account_tree";
    opcao.querySelector(".texto").textContent = nome;
    opcao.onclick = () => {
      fecharTorre({ foco: true });
      adicionar({ tipo: "fluxo", nome }, { abrirPainel: false });
    };
    return opcao;
  }));
  $("#lista-fluxos").hidden = !oferecidos.length;
  $("#sem-fluxos").hidden = oferecidos.length > 0;
  ofertas = gravacoes.map(({ nome, icone }) => {
    const opcao = document.createElement("button");
    opcao.type = "button";
    opcao.className = "opcao";
    opcao.setAttribute("aria-label", `Adicionar ${nome}`);
    opcao.innerHTML = '<span class="icone" aria-hidden="true"></span><span class="texto"></span>';
    opcao.querySelector(".icone").textContent = icone || "article";
    opcao.querySelector(".texto").textContent = nome;
    opcao.onclick = () => {
      fecharTorre({ foco: true });
      adicionar({ tipo: "gravacao", nome, velocidade: 1, ciclos: 1 });
    };
    return { opcao, nome: semAcento(nome) };
  });
  $("#lista-gravacoes").replaceChildren(...ofertas.map((o) => o.opcao));
  $("#lista-gravacoes").hidden = !gravacoes.length;
  $("#busca-gravacoes").hidden = !gravacoes.length;
  $("#sem-gravacoes").hidden = gravacoes.length > 0;
  for (const b of percorrer()) {
    const li = cartaoDe(b.id);
    if (li) atualizarCartao(li, b);
  }
}

/* ícone e nome */
function mostrarIcone() {
  $("#trocar-icone .icone").textContent = estado.icone;
}

$("#trocar-icone").onclick = async () => {
  seletorIcone.definir(estado.icone);
  if (await abrir(modalIcone) === "ok" && seletorIcone.valor) {
    estado.icone = seletorIcone.valor;
    mostrarIcone();
  }
};
$("#icone form").onsubmit = (evento) => {
  evento.preventDefault();
  modalIcone.close("ok");
};
campoNome.onkeydown = (evento) => { if (evento.key === "Enter") salvar(); };

/* salvar, descartar e fechar */
function destacar(caminho) {
  let b = estado.blocos[caminho[0]]; // [2, "entao", 0]: o bloco 2, o ramo dele e o bloco 0 do ramo
  for (let i = 1; b && i < caminho.length; i += 2) b = b[caminho[i]]?.[caminho[i + 1]];
  const li = cartaoDe(b?.id);
  if (!li) return;
  li.querySelector(".cartao").classList.add("recusado");
  revelar(li);
  li.animate({ translate: ["0", "-9px", "8px", "-5px", "3px", "0"] }, { duration: ms(400) });
}

function balancar(elemento) {
  elemento.animate({ translate: ["0", "-9px", "8px", "-5px", "3px", "0"] }, { duration: ms(400) });
}

/** Salva o fluxo. Devolve se salvou; senão o motivo aparece num aviso e, se é de um bloco, o cartão é destacado. */
async function salvar() {
  const { nome, icone, blocos, resolucao, variaveis } = JSON.parse(serializar());
  const recusa = await api().salvar_fluxo(nome, blocos, estado.original, icone, resolucao, variaveis, estado.renomeadas, estado.editaveisRenomeados);
  if (recusa) {
    const { motivo, caminho } = typeof recusa === "string" ? { motivo: recusa } : recusa;
    avisar(motivo, true);
    if (caminho) destacar(caminho);
    else if (/nome/i.test(motivo)) {
      campoNome.focus();
      balancar(campoNome);
    }
    return false;
  }
  if (agendado) conferir(); // a mudança ainda não conferida entra no Desfazer antes da foto do salvo
  estado.original = campoNome.value = nome;
  estado.renomeadas = {}; estado.editaveisRenomeados = {}; // o fluxo salvo é o novo ponto de partida dos nomes
  copias = copias.map((f) => JSON.stringify({ ...JSON.parse(f), renomeadas: {}, editaveisRenomeados: {} })); // desfazer depois de salvar não refaz a troca de nomes já gravada
  fotoAtual = foto();
  nenhumaAlteracao = serializar();
  avisar("Fluxo salvo.");
  return true;
}

function descartar() {
  if (!sujo()) return api().fechar_editor();
  return abrir(modalDescartar).then((resposta) => resposta === "ok" && api().fechar_editor());
}
modalApagarDecisao.querySelector("form").onsubmit = (evento) => {
  evento.preventDefault();
  modalApagarDecisao.close("ok");
};
modalDescartar.querySelector("form").onsubmit = (evento) => {
  evento.preventDefault();
  modalDescartar.close("ok");
};

/** O × da janela (o __main__ o cancela e chama isto): fecha direto ou pergunta o que fazer com as alterações. */
async function pedirFechar() {
  if (!sujo()) return api().fechar_editor();
  if (modalFechar.open) return;
  const resposta = await abrir(modalFechar);
  if (resposta === "salvar" && await salvar()) api().fechar_editor();
  else if (resposta === "descartar") api().fechar_editor();
}
modalFechar.querySelector(".descartar-alteracoes").onclick = () => modalFechar.close("descartar");
modalFechar.querySelector(".principal").value = "salvar";

/* teclado e foco: Delete e Esc deixam em paz quem está digitando */
const CAMPO_DE_TEXTO = 'input:not([type=range], [type=checkbox]), textarea, select, [contenteditable]';
addEventListener("keydown", (evento) => {
  if ((evento.ctrlKey || evento.metaKey) && evento.key.toLowerCase() === "s") {
    evento.preventDefault();
    salvar();
  } else if ((evento.ctrlKey || evento.metaKey) && !evento.shiftKey && evento.key.toLowerCase() === "z" && !document.querySelector("dialog[open]")) {
    evento.preventDefault(); // também num campo: o desfazer do campo não age à parte
    desfazer();
  } else if (evento.key === "Escape" && !document.querySelector("dialog[open]") && !evento.target.closest(CAMPO_DE_TEXTO)) {
    if (cancelarEscolhaDeTeclas()) mostrarTeclas(bloco(selecionado));
    else if (ancoraDoMenu) fecharMenu({ foco: true });
    else if (torre.matches(":popover-open")) fecharTorre({ foco: true });
    else if (!painelVariaveis.inert) fecharVariaveis();
    else if (selecionado !== null || ramoSelecionado || selecao.size) selecionar(null);
  } else if (evento.key === "Delete" && (selecionado !== null || selecao.size) && !evento.target.closest("input, textarea, select, [contenteditable]")) {
    if (selecao.size) apagarSelecao();
    else apagar(selecionado);
  }
});
document.addEventListener("pointerdown", (evento) => {
  if (ancoraDoMenu && !evento.target.closest("#menu, .mais-bloco, #abrir-menu")) fecharMenu();
  if (torre.matches(":popover-open") && !evento.target.closest("#torre, #novo-bloco")) fecharTorre();
  if (evento.button === 0 && (selecionado !== null || ramoSelecionado || selecao.size) && !evento.target.closest(".bloco, #painel, #painel-variaveis, #flutuantes, #torre, #menu, #sugestoes, #cabecalho, dialog, #aviso")) selecionar(null);
}, true);
addEventListener("resize", () => fecharMenu());
addEventListener("focus", () => lerGravacoes().catch(() => { /* fica a lista de antes */ }));

/** Chamada pelo Python. */
function aoNotificar(evento, dados) {
  if (evento === "tema") aplicar(dados);
}

async function iniciar() {
  try { aplicar(await api().tema()); } catch { /* fica o padrão */ }
  const dados = await api().dados_do_editor();
  if (!dados) return; // aberta sem o App ter pedido: nada a editar
  estado = { original: dados.original, icone: dados.icone, blocos: dados.blocos.map(comId), resolucao: dados.resolucao ?? null, variaveis: dados.variaveis ?? [], renomeadas: {}, editaveisRenomeados: {} };
  campoNome.value = dados.nome;
  mostrarIcone();
  await lerGravacoes().catch(() => { existentes = new Set([...percorrer()].map((b) => b.nome)); fluxosExistentes = existentes; });
  desenhar();
  centralizar({ animar: false });
  fotoAtual = foto();
  nenhumaAlteracao = serializar();
  if (!dados.original) campoNome.focus();
}

setTimeout(() => temaNaTela || aplicar(TEMA_PADRAO), 3000); // a ponte nunca chegou: mostra a página assim mesmo
if (window.pywebview?.api?.listar) iniciar();
else addEventListener("pywebviewready", iniciar);
