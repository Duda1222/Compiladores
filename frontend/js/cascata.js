// Impacto em Cascata: o aluno edita o programa e acompanha a alteração
// atravessando as fases do compilador.
//
// A tela tem três partes: os dois editores (antes e depois), a régua de fases
// com o número de itens atingidos em cada uma, e o painel de detalhe da fase
// selecionada. As fases são reveladas em sequência, com um atraso curto entre
// elas, porque é a ordem que mostra que existe causalidade — atualizar tudo de
// uma vez só mostraria o resultado, não a propagação.

import { compararCodigos } from "./api.js";
import { EXPERIMENTOS, buscarExperimento } from "./experimentos.js";

const SVG_NS = "http://www.w3.org/2000/svg";

const ROTULO_FASE = {
  fonte: "Fonte",
  lexico: "Léxico",
  sintatico: "Sintático",
  ast: "AST",
};

const UNIDADE_FASE = {
  fonte: ["linha", "linhas"],
  lexico: ["token", "tokens"],
  sintatico: ["erro", "erros"],
  ast: ["nó", "nós"],
};

// Geometria da árvore, em unidades do viewBox do SVG.
const NO_LARGURA = 132;
const NO_ALTURA = 38;
const GAP_H = 16;
const GAP_V = 54;
const MARGEM = 16;
const FOLGA_ROLAGEM = 24;

const ATRASO_FASE = 420;
const ATRASO_NO = 45;

function cria(doc, tag, classe, texto) {
  const el = doc.createElement(tag);
  if (classe) el.className = classe;
  if (texto !== undefined && texto !== null) el.textContent = String(texto);
  return el;
}

function criaSvg(doc, tag, classe) {
  const el = doc.createElementNS(SVG_NS, tag);
  if (classe) el.setAttribute("class", classe);
  return el;
}

function plural(n, [singular, muitos]) {
  if (n === 1) return `1 ${singular}`;
  return `${n} ${muitos}`;
}

function semMovimento(doc) {
  const janela = doc.defaultView;
  if (!janela || typeof janela.matchMedia !== "function") return false;
  return janela.matchMedia("(prefers-reduced-motion: reduce)").matches === true;
}

// ---------------------------------------------------------------- rótulos

/** Detalhe curto de um nó da AST: o que distingue este nó de outro do mesmo tipo. */
export function detalheDoNo(no) {
  const a = no.atributos ?? {};
  if (a.nome !== undefined) return String(a.nome);
  if (a.lexema !== undefined) return String(a.lexema);
  if (a.operador !== undefined) return String(a.operador);
  return "";
}

// ------------------------------------------------------ antes e depois

/**
 * Projeta a árvore anotada (que mistura as duas versões) em uma das duas
 * versões reais do programa. "antes" esconde o que nasceu na alteração e
 * devolve aos nós alterados o conteúdo que tinham; "depois" esconde o que
 * sumiu. Devolve null quando o nó inteiro não existe naquele lado.
 */
export function projetarArvore(no, lado) {
  if (!no) return null;
  if (lado === "antes" && no.situacao === "novo") return null;
  if (lado === "depois" && no.situacao === "removido") return null;
  const copia = { ...no };
  if (lado === "antes" && no.antes) {
    copia.tipo = no.antes.tipo;
    copia.atributos = no.antes.atributos;
    delete copia.antes;
  }
  copia.filhos = (no.filhos ?? [])
    .map((f) => projetarArvore(f, lado))
    .filter((f) => f !== null);
  return copia;
}

// ----------------------------------------------------------------- layout

/**
 * Posiciona a árvore: cada folha ocupa uma coluna, cada pai fica centrado
 * sobre os filhos. Devolve os nós já com x e y, as arestas e o tamanho total.
 */
export function calcularLayout(raiz) {
  const nos = [];
  const arestas = [];
  let proximaColuna = 0;

  function visitar(no, profundidade, pai) {
    const atual = {
      no,
      profundidade,
      x: 0,
      y: MARGEM + profundidade * (NO_ALTURA + GAP_V),
    };
    nos.push(atual);

    const filhos = no.filhos ?? [];
    if (filhos.length === 0) {
      atual.x = MARGEM + proximaColuna * (NO_LARGURA + GAP_H);
      proximaColuna += 1;
    } else {
      const posicoes = filhos.map((f) => visitar(f, profundidade + 1, atual));
      const primeiro = posicoes[0].x;
      const ultimo = posicoes[posicoes.length - 1].x;
      atual.x = (primeiro + ultimo) / 2;
    }

    if (pai) arestas.push({ de: pai, para: atual });
    return atual;
  }

  if (raiz) visitar(raiz, 0, null);

  const larguraMax = nos.reduce((m, n) => Math.max(m, n.x + NO_LARGURA), 0);
  const alturaMax = nos.reduce((m, n) => Math.max(m, n.y + NO_ALTURA), 0);
  return {
    nos,
    arestas,
    largura: larguraMax + MARGEM,
    altura: alturaMax + MARGEM,
  };
}

// ------------------------------------------------------------ régua de fases

function chipDeFase(doc, fase, resumo, extra) {
  const chip = cria(doc, "button", "fase");
  chip.type = "button";
  chip.dataset.fase = fase;
  chip.setAttribute("aria-pressed", "false");

  const nome = cria(doc, "span", "fase__nome", ROTULO_FASE[fase]);
  const numero = cria(doc, "span", "fase__numero", String(resumo));
  const unidade = cria(doc, "span", "fase__unidade", UNIDADE_FASE[fase][resumo === 1 ? 0 : 1]);

  chip.append(nome, numero, unidade);
  if (extra) chip.appendChild(cria(doc, "span", "fase__extra", extra));
  if (resumo > 0) chip.classList.add("fase--atingida");
  return chip;
}

function construirFluxo(doc, dados) {
  const fluxo = cria(doc, "div", "fluxo");
  fluxo.setAttribute("role", "tablist");
  fluxo.setAttribute("aria-label", "Fases do compilador");

  dados.ordem.forEach((fase, i) => {
    if (i > 0) {
      const conduto = cria(doc, "div", "conduto");
      conduto.appendChild(cria(doc, "span", "conduto__fluxo"));
      fluxo.appendChild(conduto);
    }
    let extra = null;
    if (fase === "lexico" && dados.fases.lexico.deslocados > 0) {
      extra = `+${dados.fases.lexico.deslocados} deslocados`;
    }
    if (fase === "ast" && !dados.fases.sintatico.executado_depois) {
      extra = "não executada";
    }
    fluxo.appendChild(chipDeFase(doc, fase, dados.resumo[fase], extra));
  });
  return fluxo;
}

// ------------------------------------------------------- detalhe por fase

function detalheFonte(doc, fase) {
  const bloco = cria(doc, "div", "codigo-diff");
  for (const linha of fase.linhas) {
    const l = cria(doc, "div", `codigo-diff__linha codigo-diff__linha--${linha.situacao}`);
    l.appendChild(cria(doc, "span", "codigo-diff__numero", linha.numero ?? "–"));
    l.appendChild(cria(doc, "code", "codigo-diff__texto", linha.texto || " "));
    bloco.appendChild(l);
  }
  return bloco;
}

function detalheLexico(doc, fase) {
  const caixa = cria(doc, "div", "detalhe__corpo");
  const lista = cria(doc, "div", "tokens-diff");
  for (const token of fase.tokens) {
    const chip = cria(doc, "span", `token-chip token-chip--${token.situacao}`);
    chip.appendChild(cria(doc, "span", "token-chip__lexema", token.lexema || token.tipo));
    chip.appendChild(cria(doc, "span", "token-chip__tipo", token.tipo));
    let titulo = `${token.tipo} · linha ${token.linha}, coluna ${token.coluna}`;
    if (token.posicao_antes) {
      titulo += ` (antes: linha ${token.posicao_antes.linha}, coluna ${token.posicao_antes.coluna})`;
    }
    chip.title = titulo;
    lista.appendChild(chip);
  }
  caixa.appendChild(lista);

  if (fase.erros && fase.erros.afetados > 0) {
    caixa.appendChild(cria(doc, "p", "detalhe__nota", "Erros léxicos que mudaram:"));
    caixa.appendChild(listaDeErros(doc, fase.erros.erros));
  }
  return caixa;
}

function listaDeErros(doc, erros) {
  const ul = cria(doc, "ul", "erros-diff");
  for (const erro of erros) {
    const li = cria(doc, "li", `erros-diff__item erros-diff__item--${erro.situacao}`);
    li.appendChild(cria(doc, "strong", null, erro.situacao === "removido" ? "sumiu" : "surgiu"));
    const texto = erro.mensagem ?? erro.encontrado ?? "erro";
    li.appendChild(cria(doc, "span", null, ` ${texto} (linha ${erro.linha}, coluna ${erro.coluna})`));
    ul.appendChild(li);
  }
  return ul;
}

function detalheSintatico(doc, fase) {
  const caixa = cria(doc, "div", "detalhe__corpo");
  if (!fase.executado_depois) {
    caixa.appendChild(
      cria(
        doc,
        "p",
        "detalhe__aviso",
        "O parser não foi executado nesta versão: há erros léxicos a corrigir antes.",
      ),
    );
    return caixa;
  }
  if (fase.afetados === 0) {
    const texto =
      fase.total_depois === 0
        ? "Nenhum erro sintático, antes ou depois."
        : "Os mesmos erros sintáticos de antes, sem alteração.";
    caixa.appendChild(cria(doc, "p", "detalhe__nota", texto));
    return caixa;
  }
  caixa.appendChild(listaDeErros(doc, fase.erros));
  return caixa;
}

function detalheAst(doc, fase) {
  const caixa = cria(doc, "div", "detalhe__corpo");

  if (!fase.disponivel || !fase.arvore) {
    const texto =
      fase.desfecho === "nao_executada"
        ? "Esta fase não chegou a ser executada: o parser só recebe os tokens quando a análise léxica termina sem erros."
        : "Não há árvore para comparar nesta execução.";
    caixa.appendChild(cria(doc, "p", "detalhe__aviso", texto));
    return caixa;
  }

  const aviso = {
    destruida: "O programa deixou de compilar: a árvore abaixo é a que existia antes.",
    criada: "O programa voltou a compilar: esta árvore não existia antes.",
  }[fase.desfecho];
  if (aviso) caixa.appendChild(cria(doc, "p", "detalhe__aviso", aviso));

  caixa.appendChild(legendaDaArvore(doc));

  const barra = cria(doc, "div", "arvore__modos");
  const btnLado = cria(doc, "button", "arvore__modo", "Antes e depois");
  const btnUnida = cria(doc, "button", "arvore__modo", "Árvore única");
  btnLado.type = "button";
  btnUnida.type = "button";
  barra.append(btnLado, btnUnida);
  caixa.appendChild(barra);

  const vista = cria(doc, "div", "arvore__vista");
  caixa.appendChild(vista);

  function painel(lado, titulo) {
    const raiz = projetarArvore(fase.arvore, lado);
    const col = cria(doc, "figure", `arvore__painel arvore__painel--${lado}`);
    col.appendChild(cria(doc, "figcaption", "arvore__legenda", titulo));
    if (raiz) {
      col.appendChild(desenharArvore(doc, raiz, `Árvore sintática ${titulo.toLowerCase()}`));
    } else {
      col.appendChild(
        cria(doc, "p", "detalhe__aviso", lado === "antes"
          ? "Antes da alteração não havia árvore: o programa não compilava."
          : "Depois da alteração não há árvore: o programa deixou de compilar.")
      );
    }
    return col;
  }

  function mostrar(modo) {
    btnLado.setAttribute("aria-pressed", modo === "lado" ? "true" : "false");
    btnUnida.setAttribute("aria-pressed", modo === "unica" ? "true" : "false");
    btnLado.classList.toggle("arvore__modo--ativo", modo === "lado");
    btnUnida.classList.toggle("arvore__modo--ativo", modo === "unica");
    vista.dataset.modo = modo;
    if (modo === "lado") {
      vista.replaceChildren(painel("antes", "Antes"), painel("depois", "Depois"));
    } else {
      vista.replaceChildren(desenharArvore(doc, fase.arvore));
    }
    vista.dispatchEvent(new doc.defaultView.CustomEvent("arvore-trocada", { bubbles: true }));
  }
  btnLado.addEventListener("click", () => mostrar("lado"));
  btnUnida.addEventListener("click", () => mostrar("unica"));
  mostrar("lado");
  return caixa;
}

function legendaDaArvore(doc) {
  const legenda = cria(doc, "ul", "legenda");
  const itens = [
    ["epicentro", "ponto da alteração"],
    ["alterado", "arrastado pela cascata"],
    ["novo", "surgiu"],
    ["removido", "sumiu"],
    ["igual", "intacto"],
  ];
  for (const [chave, texto] of itens) {
    const li = cria(doc, "li", "legenda__item");
    li.appendChild(cria(doc, "span", `legenda__cor legenda__cor--${chave}`));
    li.appendChild(cria(doc, "span", null, texto));
    legenda.appendChild(li);
  }
  return legenda;
}

function classeDoNo(no) {
  const classes = ["no", `no--${no.situacao}`];
  if (no.situacao !== "igual" && no.origem === "proprio") classes.push("no--epicentro");
  return classes.join(" ");
}

/** Desenha a AST anotada como SVG, com um grupo por nó e por aresta. */
export function desenharArvore(doc, raiz, rotulo = "Árvore sintática com os nós afetados destacados") {
  const layout = calcularLayout(raiz);
  const svg = criaSvg(doc, "svg", "arvore");
  svg.setAttribute("viewBox", `0 0 ${layout.largura} ${layout.altura}`);
  svg.setAttribute("role", "img");
  svg.setAttribute("aria-label", rotulo);
  // Tamanho natural, sempre: sem isso uma árvore de quatro nós seria esticada
  // até a largura do painel e os nós ficariam gigantes. Árvore larga rola.
  svg.setAttribute("width", String(layout.largura));
  svg.setAttribute("height", String(layout.altura));

  const camadaArestas = criaSvg(doc, "g", "arvore__arestas");
  const camadaNos = criaSvg(doc, "g", "arvore__nos");
  svg.append(camadaArestas, camadaNos);

  for (const { de, para } of layout.arestas) {
    const x1 = de.x + NO_LARGURA / 2;
    const y1 = de.y + NO_ALTURA;
    const x2 = para.x + NO_LARGURA / 2;
    const y2 = para.y;
    const meio = (y1 + y2) / 2;
    const caminho = criaSvg(doc, "path", `aresta aresta--${para.no.situacao}`);
    caminho.setAttribute("d", `M ${x1} ${y1} C ${x1} ${meio}, ${x2} ${meio}, ${x2} ${y2}`);
    caminho.dataset.profundidade = String(para.profundidade);
    camadaArestas.appendChild(caminho);
  }

  for (const item of layout.nos) {
    const { no, x, y, profundidade } = item;
    const grupo = criaSvg(doc, "g", classeDoNo(no));
    grupo.dataset.profundidade = String(profundidade);
    grupo.dataset.x = String(x);
    grupo.setAttribute("transform", `translate(${x} ${y})`);

    const caixa = criaSvg(doc, "rect", "no__caixa");
    caixa.setAttribute("width", String(NO_LARGURA));
    caixa.setAttribute("height", String(NO_ALTURA));
    caixa.setAttribute("rx", "9");
    grupo.appendChild(caixa);

    const tipo = criaSvg(doc, "text", "no__tipo");
    tipo.setAttribute("x", "10");
    tipo.setAttribute("y", "16");
    tipo.textContent = no.tipo;
    grupo.appendChild(tipo);

    const detalhe = detalheDoNo(no);
    if (detalhe) {
      const valor = criaSvg(doc, "text", "no__valor");
      valor.setAttribute("x", "10");
      valor.setAttribute("y", "30");
      valor.textContent = detalhe;
      grupo.appendChild(valor);
    }

    const titulo = criaSvg(doc, "title");
    const partes = [`${no.tipo}${detalhe ? ` ${detalhe}` : ""}`, no.regra];
    if (no.antes) {
      const antigo = no.antes.atributos ?? {};
      const valorAntigo = antigo.lexema ?? antigo.nome ?? antigo.operador;
      if (valorAntigo !== undefined) partes.push(`antes: ${valorAntigo}`);
    }
    titulo.textContent = partes.filter(Boolean).join(" — ");
    grupo.appendChild(titulo);

    camadaNos.appendChild(grupo);
  }

  const rolagem = cria(doc, "div", "arvore__rolagem");
  rolagem.appendChild(svg);
  return rolagem;
}

const DETALHE_POR_FASE = {
  fonte: detalheFonte,
  lexico: detalheLexico,
  sintatico: detalheSintatico,
  ast: detalheAst,
};

// ------------------------------------------------------------- renderização

/**
 * Monta o palco inteiro dentro de ``palco`` e devolve um controle com
 * ``parar()`` (cancela a animação) e ``mostrarFase(nome)``.
 */
export function renderizarCascata(doc, palco, dados, opcoes = {}) {
  const animar = opcoes.animar !== false && !semMovimento(doc);
  const temporizadores = [];
  palco.replaceChildren();
  palco.classList.remove("palco--vazio");

  const narrativa = cria(doc, "p", "palco__narrativa", dados.narrativa);
  palco.appendChild(narrativa);

  if (dados.barreira) {
    palco.appendChild(cria(doc, "p", "palco__barreira", dados.barreira));
  }

  const fluxo = construirFluxo(doc, dados);
  palco.appendChild(fluxo);

  const detalhe = cria(doc, "div", "detalhe");
  const titulo = cria(doc, "h3", "detalhe__titulo");
  const corpo = cria(doc, "div", "detalhe__area");
  detalhe.append(titulo, corpo);
  palco.appendChild(detalhe);

  const chips = Array.from(fluxo.querySelectorAll(".fase"));

  function mostrarFase(nome) {
    const fase = dados.fases[nome];
    titulo.textContent = `${ROTULO_FASE[nome]} — ${plural(dados.resumo[nome], UNIDADE_FASE[nome])} ${
      dados.resumo[nome] === 1 ? "atingido" : "atingidos"
    }`;
    corpo.replaceChildren(DETALHE_POR_FASE[nome](doc, fase));
    for (const chip of chips) {
      const ativo = chip.dataset.fase === nome;
      chip.classList.toggle("fase--ativa", ativo);
      chip.setAttribute("aria-pressed", ativo ? "true" : "false");
      if (ativo) trazerChipParaVista(chip);
    }
    if (nome === "ast") {
      marcarRolavel(corpo);
      centralizarEpicentro(corpo);
      if (animar) revelarArvore(corpo);
      // Ao alternar entre "antes e depois" e "árvore única" o desenho é refeito.
      corpo.addEventListener("arvore-trocada", () => {
        marcarRolavel(corpo);
        centralizarEpicentro(corpo);
      });
    }
  }

  // Num celular as quatro fases não cabem lado a lado e a régua rola. A fase
  // ativa é justamente a que o aluno precisa ver, então a rolagem vai até ela.
  function trazerChipParaVista(chip) {
    const largura = fluxo.clientWidth || 0;
    if (fluxo.scrollWidth <= largura) return;
    fluxo.scrollLeft = Math.max(0, chip.offsetLeft + chip.offsetWidth / 2 - largura / 2);
  }

  // Numa tela estreita a árvore não cabe inteira. Sem aviso o aluno acha que
  // ela foi cortada, então a borda esmaecida e a dica dizem que há mais ao lado.
  function marcarRolavel(area) {
    area.querySelector(".arvore__dica")?.remove();
    let algumaRola = false;
    for (const rolagem of area.querySelectorAll(".arvore__rolagem")) {
      const rola = rolagem.scrollWidth > rolagem.clientWidth + FOLGA_ROLAGEM;
      rolagem.classList.toggle("arvore__rolagem--rolavel", rola);
      algumaRola = algumaRola || rola;
    }
    if (!algumaRola) return;
    area.appendChild(cria(doc, "p", "arvore__dica", "Arraste a árvore para os lados para ver o resto."));
  }

  // Numa árvore larga o epicentro pode nascer fora da área visível, e o aluno
  // veria um painel de nós intactos. A rolagem vai até ele.
  function centralizarEpicentro(area) {
    for (const rolagem of area.querySelectorAll(".arvore__rolagem")) {
      const epicentro = rolagem.querySelector(".no--epicentro");
      if (!epicentro) continue;
      const x = Number(epicentro.dataset.x ?? 0);
      const largura = rolagem.clientWidth || 0;
      rolagem.scrollLeft = Math.max(0, x + NO_LARGURA / 2 - largura / 2);
    }
  }

  function revelarArvore(area) {
    const grupos = Array.from(area.querySelectorAll(".no, .aresta"));
    for (const g of grupos) {
      const profundidade = Number(g.dataset.profundidade ?? 0);
      g.style.setProperty("--atraso", `${profundidade * ATRASO_NO}ms`);
      g.classList.add("por-revelar");
    }
    const t = setTimeout(() => {
      for (const g of grupos) g.classList.add("revelado");
    }, 20);
    temporizadores.push(t);
  }

  for (const chip of chips) {
    chip.addEventListener("click", () => mostrarFase(chip.dataset.fase));
  }

  // A fase mais funda que a alteração alcançou é onde o aluno quer parar.
  const alcancadas = dados.ordem.filter((f) => dados.resumo[f] > 0);
  const destino = alcancadas.length ? alcancadas[alcancadas.length - 1] : "fonte";

  if (!animar) {
    for (const chip of chips) chip.classList.add("fase--revelada");
    fluxo.querySelectorAll(".conduto").forEach((c) => c.classList.add("conduto--cheio"));
    mostrarFase(destino);
    return { parar() {}, mostrarFase };
  }

  const condutos = Array.from(fluxo.querySelectorAll(".conduto"));
  dados.ordem.forEach((fase, i) => {
    const t = setTimeout(() => {
      chips[i].classList.add("fase--revelada");
      if (i > 0) condutos[i - 1].classList.add("conduto--cheio");
      mostrarFase(fase);
    }, i * ATRASO_FASE);
    temporizadores.push(t);
  });
  const tFinal = setTimeout(() => mostrarFase(destino), dados.ordem.length * ATRASO_FASE);
  temporizadores.push(tFinal);

  return {
    parar() {
      for (const t of temporizadores) clearTimeout(t);
    },
    mostrarFase,
  };
}

// --------------------------------------------------------------- inicialização

export function iniciarCascata(doc = document, opcoes = {}) {
  const el = {
    experimentos: doc.getElementById("experimentos"),
    repare: doc.getElementById("cascata-repare"),
    antes: doc.getElementById("cascata-antes"),
    depois: doc.getElementById("cascata-depois"),
    botao: doc.getElementById("btn-cascata"),
    palco: doc.getElementById("cascata-palco"),
  };
  if (!el.botao || !el.palco) return null;

  for (const exp of EXPERIMENTOS) {
    const op = doc.createElement("option");
    op.value = exp.id;
    op.textContent = exp.titulo;
    el.experimentos.appendChild(op);
  }

  let controle = null;

  function mensagem(tipo, texto) {
    controle?.parar();
    controle = null;
    el.palco.replaceChildren();
    el.palco.className = `palco palco--${tipo}`;
    el.palco.appendChild(cria(doc, "p", "palco__mensagem", texto));
  }

  function aoEscolherExperimento() {
    const exp = buscarExperimento(el.experimentos.value);
    if (!exp) {
      el.repare.textContent = "";
      return;
    }
    el.antes.value = exp.antes;
    el.depois.value = exp.depois;
    el.repare.textContent = `Repare: ${exp.repare}`;
    mensagem("vazio", "Clique em Ver impacto para acompanhar a propagação.");
  }

  async function aoComparar() {
    const antes = el.antes.value;
    const depois = el.depois.value;
    if (antes.trim() === "" || depois.trim() === "") {
      mensagem("erro", "Preencha os dois lados: a versão de antes e a de depois.");
      return;
    }

    el.botao.disabled = true;
    mensagem("carregando", "Compilando as duas versões…");
    try {
      const r = await compararCodigos(antes, depois, opcoes);
      if (r.tipo === "sucesso") {
        controle?.parar();
        el.palco.className = "palco";
        controle = renderizarCascata(doc, el.palco, r.dados, opcoes);
      } else {
        mensagem("erro", r.mensagem);
      }
    } catch {
      mensagem("erro", "Ocorreu um erro inesperado. Tente novamente em instantes.");
    } finally {
      el.botao.disabled = false;
    }
  }

  el.experimentos.addEventListener("change", aoEscolherExperimento);
  el.botao.addEventListener("click", aoComparar);

  mensagem("vazio", "Escolha um experimento ou edite os dois lados e clique em Ver impacto.");
  return { aoComparar, aoEscolherExperimento };
}

if (typeof document !== "undefined" && document.getElementById("btn-cascata")) {
  iniciarCascata(document);
}
