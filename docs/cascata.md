# Impacto em Cascata

Implementação: `backend/cascata.py` (motor), `POST /api/cascata` (contrato),
`frontend/js/cascata.js` + `frontend/js/experimentos.js` + `frontend/css/cascata.css` (tela).

## 1. O que a funcionalidade mostra

O aluno edita o mesmo programa duas vezes — a versão **antes** e a versão **depois** — e
a tela mostra até onde aquela edição chegou: quantas linhas do fonte mudaram, quantos
tokens o scanner devolveu diferentes, quantos erros sintáticos surgiram ou sumiram e
quantos nós da AST foram atingidos. As quatro fases aparecem na mesma ordem em que o
compilador as executa (`fonte → léxico → sintático → AST`), e a animação percorre essa
ordem para deixar claro que uma fase alimenta a seguinte.

A pergunta que a funcionalidade responde é "trocar este caractere mexeu em **o quê**?".
Trocar `1` por `2` muda um token e um nó; trocar `+` por `*` reescreve um ramo inteiro da
árvore; apagar os dois-pontos derruba o parser e a AST deixa de existir.

## 2. Identidade estável

Comparar duas execuções só é útil se "o mesmo nó" continuar sendo o mesmo nó entre elas.
Posição no arquivo não serve: inserir uma linha no topo muda a linha e a coluna de tudo
que vem depois, e a tela acusaria o programa inteiro como alterado.

- **Tokens:** a chave é `(tipo, lexema)`, e o alinhamento usa `difflib.SequenceMatcher`
  sobre essa chave. Um token que só desceu de linha é reconhecido como o mesmo token.
- **AST:** cada nó recebe um `hash` de subárvore — `sha1` de `tipo`, atributos ordenados e
  os hashes dos filhos, sem linha nem coluna. Duas subárvores com o mesmo formato têm o
  mesmo hash em qualquer posição do arquivo.
- **Erros:** a chave é a 6-upla `(fase, tipo, lexema, mensagem, encontrado, esperado)`.
  Erros léxicos não têm `encontrado`/`esperado`, e sem o resto da upla todos eles
  colidiriam num só.

## 3. Três decisões que mudam o número exibido

**Deslocamento não é impacto.** Inserir uma linha empurra o resto do arquivo para baixo.
Se isso contasse, a inserção de uma linha apareceria como "13 tokens atingidos" e a
alteração verdadeira se perderia no ruído. O número em destaque soma apenas
`alterado + novo + removido`; o total de deslocados é reportado à parte, como informação
secundária.

**Substituição conta uma vez.** Trocar uma linha por outra é uma alteração, não uma
remoção somada a uma inserção. Para o opcode `replace` o motor conta
`max(i2 - i1, j2 - j1)`, e não a soma dos dois lados.

**Epicentro e onda são coisas diferentes.** Numa subárvore inteira que surgiu ou sumiu,
só a raiz é o ponto da edição (`origem: "proprio"`); os filhos vieram junto
(`origem: "descendente"`). Sem essa distinção uma inserção pintaria dez nós como dez
epicentros. Na tela o epicentro é rosa e pulsa; a onda — o caminho até a raiz — é âmbar.

## 4. A barreira léxica

O parser só roda quando a análise léxica termina sem erros (decisão registrada em
[`sintatico.md`](sintatico.md), seção 5). Quando a versão **depois** tem erro léxico, não
existe AST nova para comparar, e mostrar a árvore antiga seria mentir sobre o que o
compilador fez. Nesse caso a fase da AST volta com `desfecho: "nao_executada"`,
`disponivel: false`, `arvore: null` e contagem zerada, a resposta traz um campo
`barreira` explicando por quê, e a narrativa não cita a AST.

Os desfechos possíveis da fase da AST:

| `desfecho`      | Quando acontece                                     |
| --------------- | --------------------------------------------------- |
| `comparada`     | as duas versões compilaram; houve diferença nó a nó |
| `criada`        | o programa não compilava antes e passou a compilar  |
| `destruida`     | o programa compilava antes e deixou de compilar     |
| `ausente`       | nenhuma das duas versões compilou                   |
| `nao_executada` | erro léxico na versão depois: o parser não rodou    |

## 5. Contrato da API

```
POST /api/cascata
Content-Type: application/json

{"codigo_antes": "x = 1\n", "codigo_depois": "x = 2\n"}
```

Resposta (resumida):

```json
{
  "recebido": true,
  "ordem": ["fonte", "lexico", "sintatico", "ast"],
  "resumo": { "fonte": 1, "lexico": 2, "sintatico": 0, "ast": 3 },
  "narrativa": "A alteração atingiu 1 linha → 2 tokens → 3 nós da AST. ...",
  "barreira": null,
  "fases": {
    "fonte": { "linhas": [...], "contagem": {...}, "afetados": 1 },
    "lexico": { "tokens": [...], "contagem": {...}, "afetados": 2, "deslocados": 0 },
    "sintatico": { "erros": [...], "afetados": 0, "executado_depois": true },
    "ast": {
      "arvore": { "tipo": "Programa", "situacao": "alterado", "origem": "descendente", "hash": "…", "filhos": [...] },
      "contagem": {...}, "afetados": 3, "epicentros": 1, "total_nos": 5,
      "disponivel": true, "desfecho": "comparada"
    }
  }
}
```

As situações possíveis de cada item são `igual`, `deslocado`, `alterado`, `novo` e
`removido`. Um item `alterado` guarda em `antes` o valor que tinha na versão anterior.

Validação: os dois campos passam pelas mesmas regras de `POST /api/analisar`
(`validar_corpo`), e a mensagem de erro nomeia o campo com problema. Ausente ou de tipo
errado → 400; vazio ou só espaços → 422; acima de `TAMANHO_MAXIMO` → 413.

## 6. A tela

- **Experimentos prontos** (`experimentos.js`): sete pares antes/depois escolhidos para
  mostrar comportamentos diferentes — um dígito trocado, precedência reescrita, linha
  inserida, operador relacional, programa que quebra o parser, barreira léxica e
  indentação removida. Cada um traz uma linha de "Repare:" dizendo o que observar.
- **Régua de fases:** quatro números ligados por condutos que acendem na ordem do
  compilador. Clicar numa fase abre o detalhe dela.
- **Árvore:** SVG desenhado em `cascata.js`. Folhas ocupam colunas sequenciais e cada pai
  fica centrado sobre os filhos. Os nós surgem das folhas para a raiz, com atraso por
  profundidade — a onda sobe, como a cascata que o nome promete.
- **Acessibilidade:** a animação é enfeite, nunca requisito. Com
  `prefers-reduced-motion: reduce` tudo aparece de uma vez, e os testes rodam com
  `{ animar: false }`. Cada nó tem `<title>` com tipo, valor e valor anterior.

Detalhe de implementação que custou caro: em SVG a propriedade CSS `transform` sobrepõe o
atributo `transform` do elemento. Animar `transform` na revelação jogava todos os nós para
a origem do `viewBox`. Só a opacidade é animada.

## 7. Testes

| O que cobre                                                                                                                | Arquivo                         | Casos |
| -------------------------------------------------------------------------------------------------------------------------- | ------------------------------- | ----- |
| Motor: diferença de fonte, tokens, erros e AST; identidade estável; epicentro × onda; barreira; desfechos; endpoint e validação | `backend/tests/test_cascata.py` | 30    |
| Tela: layout da árvore, SVG, régua de fases, troca de fase, barreira, deslocamento à parte e integração com o endpoint       | `frontend/tests/cascata.test.js` | 23    |

As fixtures do frontend saem do backend real: `backend/tests/gerar_fixtures.py` grava
`frontend/tests/fixtures/cascatas.json` com cinco casos (`propaga`, `insercao`,
`barreira_lexica`, `arvore_destruida`, `sem_mudanca`). A tela nunca é testada contra um
JSON escrito à mão.
