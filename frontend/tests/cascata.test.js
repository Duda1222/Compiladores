// Testes do Impacto em Cascata: layout da árvore, renderização do palco e
// ligação com o DOM. Os testes passam { animar: false } para não depender de
// temporizadores — a animação é enfeite, a estrutura é o que precisa valer.

import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import path from "node:path";

import {
  calcularLayout,
  desenharArvore,
  detalheDoNo,
  iniciarCascata,
  projetarArvore,
  renderizarCascata,
} from "../js/cascata.js";
import { EXPERIMENTOS, buscarExperimento } from "../js/experimentos.js";
import { criarDom, fetchFalso, respostaFalsa, textoDe } from "./ajudantes.js";

const CASCATAS = JSON.parse(
  readFileSync(
    path.join(path.dirname(fileURLToPath(import.meta.url)), "fixtures", "cascatas.json"),
    "utf8",
  ),
);

function montar(nome = "propaga", fetchFn) {
  const dom = criarDom();
  const doc = dom.window.document;
  const f =
    fetchFn ?? fetchFalso(() => respostaFalsa(200, CASCATAS[nome].resposta));
  const api = iniciarCascata(doc, { fetchFn: f, animar: false });
  return {
    doc,
    f,
    api,
    experimentos: doc.getElementById("experimentos"),
    repare: doc.getElementById("cascata-repare"),
    antes: doc.getElementById("cascata-antes"),
    depois: doc.getElementById("cascata-depois"),
    botao: doc.getElementById("btn-cascata"),
    palco: doc.getElementById("cascata-palco"),
  };
}

function renderizar(nome) {
  const dom = criarDom();
  const doc = dom.window.document;
  const palco = doc.getElementById("cascata-palco");
  const controle = renderizarCascata(doc, palco, CASCATAS[nome].resposta, { animar: false });
  return { doc, palco, controle };
}

// ------------------------------------------------------------- experimentos
test("todo experimento tem antes diferente de depois e uma dica", () => {
  assert.ok(EXPERIMENTOS.length >= 5);
  for (const exp of EXPERIMENTOS) {
    assert.notEqual(exp.antes, exp.depois, exp.id);
    assert.ok(exp.repare.length > 20, exp.id);
    assert.equal(buscarExperimento(exp.id), exp);
  }
});

test("ids dos experimentos são únicos", () => {
  const ids = EXPERIMENTOS.map((e) => e.id);
  assert.equal(new Set(ids).size, ids.length);
});

// -------------------------------------------------------------------- layout
test("cada folha ocupa uma coluna e o pai fica centrado sobre os filhos", () => {
  const arvore = CASCATAS.propaga.resposta.fases.ast.arvore;
  const { nos } = calcularLayout(arvore);
  const porNo = new Map(nos.map((n) => [n.no, n]));

  for (const { no, x } of nos) {
    const filhos = no.filhos ?? [];
    if (filhos.length === 0) continue;
    const xs = filhos.map((f) => porNo.get(f).x);
    const esperado = (Math.min(...xs) + Math.max(...xs)) / 2;
    assert.ok(Math.abs(x - esperado) < 0.01, `${no.tipo} fora do centro`);
  }
});

test("a profundidade determina a altura e a raiz fica no topo", () => {
  const { nos } = calcularLayout(CASCATAS.propaga.resposta.fases.ast.arvore);
  const raiz = nos.find((n) => n.profundidade === 0);
  assert.equal(raiz.no.tipo, "Programa");
  for (const n of nos) assert.ok(n.y >= raiz.y);
});

test("árvore vazia não quebra o layout", () => {
  const vazio = calcularLayout(null);
  assert.deepEqual(vazio.nos, []);
  assert.deepEqual(vazio.arestas, []);
});

test("detalheDoNo prefere nome, depois lexema, depois operador", () => {
  assert.equal(detalheDoNo({ atributos: { nome: "x" } }), "x");
  assert.equal(detalheDoNo({ atributos: { lexema: "10" } }), "10");
  assert.equal(detalheDoNo({ atributos: { operador: "+" } }), "+");
  assert.equal(detalheDoNo({ atributos: {} }), "");
  assert.equal(detalheDoNo({}), "");
});

// --------------------------------------------------------------------- SVG
test("a árvore desenhada tem um grupo por nó e marca o epicentro", () => {
  const dom = criarDom();
  const doc = dom.window.document;
  const ast = CASCATAS.propaga.resposta.fases.ast;
  const svg = desenharArvore(doc, ast.arvore);

  const grupos = svg.querySelectorAll(".no");
  assert.equal(grupos.length, ast.total_nos);

  const epicentros = svg.querySelectorAll(".no--epicentro");
  assert.equal(epicentros.length, ast.epicentros);
  assert.equal(textoDe(epicentros[0]).includes("Numero"), true);
});

test("o número de arestas é o de nós menos a raiz", () => {
  const dom = criarDom();
  const doc = dom.window.document;
  const ast = CASCATAS.propaga.resposta.fases.ast;
  const svg = desenharArvore(doc, ast.arvore);
  assert.equal(svg.querySelectorAll(".aresta").length, ast.total_nos - 1);
});

// ------------------------------------------------------------------- palco
test("o palco mostra a narrativa e as quatro fases", () => {
  const { palco } = renderizar("propaga");
  assert.equal(
    textoDe(palco.querySelector(".palco__narrativa")),
    CASCATAS.propaga.resposta.narrativa,
  );
  const chips = palco.querySelectorAll(".fase");
  assert.equal(chips.length, 4);
  assert.deepEqual(
    Array.from(chips).map((c) => c.dataset.fase),
    ["fonte", "lexico", "sintatico", "ast"],
  );
});

test("cada fase exibe o número de itens atingidos", () => {
  const { palco } = renderizar("propaga");
  const resumo = CASCATAS.propaga.resposta.resumo;
  for (const chip of palco.querySelectorAll(".fase")) {
    const numero = Number(chip.querySelector(".fase__numero").textContent);
    assert.equal(numero, resumo[chip.dataset.fase]);
  }
});

test("sem animação o palco já abre na fase mais funda atingida", () => {
  const { palco } = renderizar("propaga");
  const ativa = palco.querySelector(".fase--ativa");
  assert.equal(ativa.dataset.fase, "ast");
  assert.ok(palco.querySelector(".arvore"));
});

test("clicar numa fase troca o painel de detalhe", () => {
  const { palco } = renderizar("propaga");
  const lexico = palco.querySelector('.fase[data-fase="lexico"]');
  lexico.dispatchEvent(new palco.ownerDocument.defaultView.Event("click"));
  assert.ok(palco.querySelector(".tokens-diff"));
  assert.equal(palco.querySelector(".fase--ativa").dataset.fase, "lexico");
  assert.equal(lexico.getAttribute("aria-pressed"), "true");
});

test("a barreira léxica é anunciada e a fase da AST marcada como não executada", () => {
  const { palco } = renderizar("barreira_lexica");
  assert.ok(palco.querySelector(".palco__barreira"));
  const ast = palco.querySelector('.fase[data-fase="ast"]');
  assert.equal(textoDe(ast.querySelector(".fase__extra")), "não executada");
});

test("deslocamento aparece como informação à parte, não como impacto", () => {
  const { palco } = renderizar("insercao");
  const lexico = palco.querySelector('.fase[data-fase="lexico"]');
  const extra = textoDe(lexico.querySelector(".fase__extra"));
  assert.match(extra, /deslocados/);
  const deslocados = CASCATAS.insercao.resposta.fases.lexico.deslocados;
  assert.ok(deslocados > 0);
  assert.equal(Number(lexico.querySelector(".fase__numero").textContent), 4);
});

test("sem mudança o palco diz que nada mudou", () => {
  const { palco } = renderizar("sem_mudanca");
  assert.match(textoDe(palco.querySelector(".palco__narrativa")), /Nada mudou/);
});

test("árvore mais larga que o painel avisa que dá para arrastar", () => {
  // jsdom não faz layout: toda medida é zero. A janela é descartada ao fim do
  // teste, então dá para fingir as medidas no protótipo sem sujar os demais.
  const { doc, palco, controle } = renderizar("propaga");
  const proto = doc.defaultView.HTMLElement.prototype;
  Object.defineProperty(proto, "clientWidth", { configurable: true, get: () => 300 });
  Object.defineProperty(proto, "scrollWidth", { configurable: true, get: () => 900 });
  controle.mostrarFase("ast");
  assert.ok(palco.querySelector(".arvore__dica"));
  assert.ok(
    palco.querySelector(".arvore__rolagem").classList.contains("arvore__rolagem--rolavel"),
  );
});

test("árvore que cabe no painel não ganha aviso de arrastar", () => {
  const { palco } = renderizar("propaga");
  assert.equal(palco.querySelector(".arvore__dica"), null);
});

test("árvore destruída é anunciada no detalhe da AST", () => {
  const { palco, controle } = renderizar("arvore_destruida");
  controle.mostrarFase("ast");
  assert.match(textoDe(palco.querySelector(".detalhe__aviso")), /deixou de compilar/);
});

// -------------------------------------------------------------- integração
test("escolher um experimento preenche os dois lados e mostra a dica", () => {
  const ctx = montar();
  ctx.experimentos.value = "precedencia";
  ctx.api.aoEscolherExperimento();
  const exp = buscarExperimento("precedencia");
  assert.equal(ctx.antes.value, exp.antes);
  assert.equal(ctx.depois.value, exp.depois);
  assert.match(textoDe(ctx.repare), /^Repare:/);
});

test("comparar envia os dois códigos ao endpoint da cascata", async () => {
  const ctx = montar();
  ctx.antes.value = "x = 1\n";
  ctx.depois.value = "x = 2\n";
  await ctx.api.aoComparar();

  assert.equal(ctx.f.chamadas.length, 1);
  const { url, init } = ctx.f.chamadas[0];
  assert.equal(url, "/api/cascata");
  assert.deepEqual(JSON.parse(init.body), {
    codigo_antes: "x = 1\n",
    codigo_depois: "x = 2\n",
  });
  assert.ok(ctx.palco.querySelector(".fluxo"));
});

test("lado vazio não chega a chamar o servidor", async () => {
  const ctx = montar();
  ctx.antes.value = "   ";
  ctx.depois.value = "x = 2\n";
  await ctx.api.aoComparar();
  assert.equal(ctx.f.chamadas.length, 0);
  assert.match(textoDe(ctx.palco), /Preencha os dois lados/);
});

test("falha de comunicação vira mensagem, não exceção", async () => {
  const ctx = montar("propaga", fetchFalso(() => Promise.reject(new Error("sem rede"))));
  ctx.antes.value = "x = 1\n";
  ctx.depois.value = "x = 2\n";
  await ctx.api.aoComparar();
  assert.ok(ctx.palco.classList.contains("palco--erro"));
});

test("o seletor lista todos os experimentos", () => {
  const ctx = montar();
  // +1 pela opção de placeholder já presente no HTML.
  assert.equal(ctx.experimentos.options.length, EXPERIMENTOS.length + 1);
});

// ------------------------------------------------------------ antes e depois
function contar(no, filtro) {
  return (filtro(no) ? 1 : 0) + (no.filhos ?? []).reduce((a, f) => a + contar(f, filtro), 0);
}

test("a projeção 'antes' não contém nós novos e a 'depois' não contém removidos", () => {
  for (const nome of Object.keys(CASCATAS)) {
    const arvore = CASCATAS[nome].resposta.fases.ast.arvore;
    if (!arvore) continue;
    const antes = projetarArvore(arvore, "antes");
    const depois = projetarArvore(arvore, "depois");
    if (antes) assert.equal(contar(antes, (n) => n.situacao === "novo"), 0, nome);
    if (depois) assert.equal(contar(depois, (n) => n.situacao === "removido"), 0, nome);
  }
});

test("projetar 'antes' devolve o conteúdo antigo dos nós alterados", () => {
  const raiz = {
    tipo: "Programa", situacao: "alterado", origem: "descendente",
    filhos: [{ tipo: "Numero", atributos: { lexema: "2" }, situacao: "alterado",
      origem: "proprio", antes: { tipo: "Numero", atributos: { lexema: "1" } }, filhos: [] }],
  };
  assert.equal(projetarArvore(raiz, "antes").filhos[0].atributos.lexema, "1");
  assert.equal(projetarArvore(raiz, "depois").filhos[0].atributos.lexema, "2");
  assert.equal(raiz.filhos[0].atributos.lexema, "2", "não altera a árvore original");
});

test("inserção: a árvore 'antes' tem menos nós que a 'depois'", () => {
  const arvore = CASCATAS.insercao.resposta.fases.ast.arvore;
  const n = (t) => contar(t, () => true);
  assert.ok(n(projetarArvore(arvore, "antes")) < n(projetarArvore(arvore, "depois")));
});

test("o detalhe da AST mostra dois painéis, antes e depois, por padrão", () => {
  const { palco, controle } = renderizar("propaga");
  controle.mostrarFase("ast");
  const paineis = palco.querySelectorAll(".arvore__painel");
  assert.equal(paineis.length, 2);
  assert.match(textoDe(paineis[0].querySelector("figcaption")), /Antes/);
  assert.match(textoDe(paineis[1].querySelector("figcaption")), /Depois/);
  assert.equal(palco.querySelectorAll(".arvore").length, 2);
});

test("o botão 'Árvore única' troca para um só desenho e volta", () => {
  const { palco, controle } = renderizar("propaga");
  controle.mostrarFase("ast");
  const [lado, unica] = palco.querySelectorAll(".arvore__modo");
  unica.click();
  assert.equal(palco.querySelectorAll(".arvore").length, 1);
  assert.equal(unica.getAttribute("aria-pressed"), "true");
  lado.click();
  assert.equal(palco.querySelectorAll(".arvore").length, 2);
  assert.equal(lado.getAttribute("aria-pressed"), "true");
});

test("árvore destruída: o painel 'depois' explica que não há árvore", () => {
  const { palco, controle } = renderizar("arvore_destruida");
  controle.mostrarFase("ast");
  const depois = palco.querySelector(".arvore__painel--depois");
  assert.equal(depois.querySelector(".arvore"), null);
  assert.match(textoDe(depois), /deixou de compilar/);
  assert.ok(palco.querySelector(".arvore__painel--antes .arvore"));
});
