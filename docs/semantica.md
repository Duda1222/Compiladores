# Análise semântica (Etapa 5)

Esta página define o escopo semântico do projeto, a tabela de símbolos, a estratégia de análise, a decisão sobre erros das fases anteriores, o contrato da API, o que a interface mostra e o que **não** foi implementado (com a justificativa de cada ausência). Código: `backend/semantico.py`. Testes: `backend/tests/test_semantico.py`, `backend/tests/test_api_semantico.py`, `frontend/tests/semantico-ui.test.js`.

## 1. O que é semântica neste subconjunto de Python

A gramática (Etapa 4) aceita `x = y + 1` mesmo que `y` nunca tenha sido definido, e aceita `x = 10 / 0`. Esses programas têm **forma** correta e **significado** problemático. A análise semântica examina o significado sobre a AST já construída.

O subconjunto não tem declarações, funções, listas, strings em expressões nem o tipo booleano como literal. Por isso o escopo semântico é pequeno de propósito: só entram regras que fazem sentido para o que a linguagem realmente tem.

### Tipos

| Tipo | Origem |
| --- | --- |
| `inteiro` | literal sem ponto; resultado de `+ - *` entre inteiros |
| `decimal` | literal com ponto; qualquer operação aritmética com um decimal; toda divisão `/` |
| `logico` | resultado de uma comparação (`< > <= >= == !=`) |
| `desconhecido` | resultado de uma expressão que já continha erro (ver §5) |

### Regras implementadas

| Regra | Gravidade | O que detecta |
| --- | --- | --- |
| `IDENTIFICADOR_NAO_DEFINIDO` | erro | variável usada antes de qualquer atribuição (com sugestão "Você quis dizer 'x'?" por proximidade de grafia) |
| `VARIAVEL_POSSIVELMENTE_NAO_DEFINIDA` | aviso | variável que só recebe valor em alguns caminhos (`if` sem `else`, corpo de `while`) e é usada depois |
| `OPERANDO_NAO_NUMERICO` | erro | operador aritmético (`+ - * /`, `-` unário) aplicado a valor lógico |
| `TIPOS_INCOMPARAVEIS` | erro | `< > <= >=` com valor lógico; `==`/`!=` entre tipos diferentes (lógico com número) |
| `DIVISAO_POR_ZERO` | erro | divisor cujo valor é a constante 0, inclusive `(3 - 3)`, calculada com frações exatas |
| `CONDICAO_NAO_BOOLEANA` | aviso | `if`/`while` cuja condição é um número em vez de uma comparação |
| `MUDANCA_DE_TIPO` | aviso | variável que passa de número para lógico (ou o inverso) |

Avisos não reprovam o programa: `sucesso` continua `true` quando só há avisos.

### Regras **não** implementadas, e por quê

| Ausência | Justificativa |
| --- | --- |
| Declaração e redeclaração de variáveis | Python não declara variáveis; a primeira atribuição as cria. Não há o que checar. |
| Escopos aninhados (bloco, função) | Python só tem escopo de função/módulo. Sem funções, existe um único escopo `global`; o campo `escopo` da tabela é sempre `"global"`. |
| Chamada de função, número de argumentos, `return` | A linguagem não tem funções. |
| Tipos de strings, listas, `None` | Não fazem parte do subconjunto (Etapa 1). |
| Detecção de laço infinito, código morto | Exigem análise de fluxo de controle e valores; fora do escopo semântico definido. |
| Valores de variáveis (execução simbólica) | Só constantes literais são avaliadas (para a divisão por zero). `x = 0` seguido de `10 / x` **não** é detectado, para evitar falsos positivos. |
| Conversão implícita de lógico para número | O Python converte `True` em 1; aqui é erro de propósito, para o aluno enxergar a diferença entre comparar e calcular. |

## 2. Tabela de símbolos

Uma entrada por variável, criada na primeira atribuição. Campos:

| Campo | Significado |
| --- | --- |
| `nome` | identificador |
| `tipo` | tipo inferido (se houver mais de um ao longo do programa, o último; veja `tipos`) |
| `tipos` | todos os tipos que a variável pode ter |
| `escopo` | sempre `"global"` |
| `linha`, `coluna` | posição da primeira definição |
| `inicializado` | `true` (toda entrada nasce de uma atribuição) |
| `sempre_definida` | `false` se só recebe valor em alguns caminhos |
| `usado`, `usos` | se e quantas vezes foi lida |
| `atribuicoes` | quantas atribuições existem |
| `declaracao` | `{tipo, caminho}`: nó da AST onde a variável nasce |

## 3. Estratégia: percurso na AST (tree walk) com estado

O analisador percorre a AST uma única vez, em ordem de execução, carregando um **estado** `nome -> (sempre_definida, {tipos})`.

- **Atribuição:** avalia primeiro o lado direito, depois define o alvo. Assim `x = x + 1` com `x` indefinido é erro.
- **`if`/`else`:** analisa cada ramo a partir do mesmo estado e junta os resultados. Variável definida só em um ramo passa a ser "possivelmente definida".
- **`while`:** o corpo pode rodar zero vezes ou várias. O corpo é analisado em modo silencioso (sem emitir diagnósticos) para descobrir o que a iteração anterior deixa pronto, e depois em modo normal. Isso evita falso erro em programas válidos em que a variável é definida no fim do corpo e usada no começo da iteração seguinte.
- **Aninhamento:** a análise de duas passadas vale até o nível 2 de aninhamento de laços; abaixo disso usa uma aproximação conservadora. Sem esse limite o custo seria `2^profundidade` e o parser aceita até 25 blocos aninhados.
- **Escolha por árvore:** o `caminho` (lista de índices de filhos a partir da raiz) de cada diagnóstico permite achar o nó correspondente na AST exibida.

## 4. Decisão: o que acontece com erros léxicos e sintáticos

**A análise semântica não é executada se houver erro léxico ou sintático.** Motivos:

1. Com erro léxico não há sequência de tokens confiável; com erro sintático não há AST completa. Analisar uma árvore parcial inventaria erros que são só consequência do erro anterior.
2. Cada fase continua devolvendo os seus erros normalmente.

Como é comunicado: a resposta traz `semantico.executado = false`, `semantico.motivo` (`"lexico"` ou `"sintatico"`) e uma `mensagem`; a interface mostra o bloco "Análise semântica não executada" com a razão. Testado em `test_api_semantico.py` (`test_erro_lexico_impede_semantica`, `test_erro_sintatico_impede_semantica`) e em `semantico-ui.test.js`.

## 5. Como evitamos erros em cascata

- Uma expressão com erro recebe o tipo `desconhecido`, e `desconhecido` nunca gera novo erro de tipo. `x = y + 1` (com `y` indefinido) produz **um** erro, e `z = x * 2` depois dele não produz outro.
- Cada nome indefinido é reportado uma vez (`_indefinidos_avisados`).
- Diagnósticos saem em ordem de linha e coluna.
- Erros do mesmo tipo repetidos não se acumulam: a variável aparece uma única vez na tabela.

## 6. Contrato da API

`POST /api/analisar` mantém todos os campos das Etapas 3 e 4 (`sucesso`, `tokens`, `erros`, `avisos`, `resumo`, `lexico`, `sintatico`) e acrescenta:

```json
"semantico": {
  "executado": true,
  "sucesso": false,
  "tabelaSimbolos": [ { "nome": "x", "tipo": "desconhecido", "tipos": ["desconhecido"],
      "escopo": "global", "linha": 1, "coluna": 1, "inicializado": true,
      "sempre_definida": true, "usado": false, "usos": 0, "atribuicoes": 1,
      "declaracao": { "tipo": "Identificador", "caminho": [0, 0] } } ],
  "erros":  [ { "tipo": "ERRO_SEMANTICO", "gravidade": "erro",
      "regra": "IDENTIFICADOR_NAO_DEFINIDO", "titulo": "...",
      "linha": 1, "coluna": 5, "linha_fim": 1, "coluna_fim": 6,
      "mensagem": "...", "explicacao": "...", "sugestao": "...",
      "no": { "tipo": "Identificador", "caminho": [0, 1, 0] } } ],
  "avisos": [ ],
  "mensagem": "Análise semântica concluída com 1 erro semântico.",
  "resumo": { }
}
```

Sem execução: `{"executado": false, "motivo": "lexico" | "sintatico", "sucesso": false, "tabelaSimbolos": [], "erros": [], "avisos": [], "mensagem": "..."}`. O nome `tabelaSimbolos` (camelCase) segue o enunciado; os demais campos do projeto usam snake_case por herança das etapas anteriores.

## 7. Interface

- **Tabela de símbolos:** nome, tipo, escopo, linha, coluna, inicializado, usado, e botão para ver a declaração na árvore.
- **Diagnósticos:** linha e coluna, regra violada, mensagem, trecho do código com o ponto exato marcado, "Por quê", "Como corrigir" e o tipo do nó da AST.
- **Distinção entre os três tipos de erro** sem depender só de cor: cada bloco tem título próprio ("Erro léxico", "Erro sintático", "Erro semântico"), o semântico usa o símbolo ✖ para erro e ⚠ para aviso (borda tracejada), e o texto do rótulo sempre aparece.
- **Relação com a AST:** o botão "Ver este nó na árvore" abre os ramos recolhidos, rola até o nó e o contorna (com a marca ➜ além da cor).
- **Sem stack trace:** falhas viram mensagens didáticas; o servidor não devolve rastros de pilha.
- Todo texto é inserido com `textContent`, nunca com `innerHTML`.

## 8. Fluxo

```mermaid
flowchart TD
  A[Código do aluno] --> B[Validação de entrada]
  B -->|inválida| X[HTTP 422, mensagem didática]
  B --> C[Scanner]
  C -->|erros léxicos| L[Devolve erros léxicos; parser e semântica NÃO rodam]
  C --> D[Parser LL]
  D -->|erros sintáticos| S[Devolve erros sintáticos; semântica NÃO roda]
  D --> E[AST]
  E --> F[Análise semântica: percurso na AST com estado]
  F --> G[Tabela de símbolos + diagnósticos]
  G --> H[Interface: tabela, diagnósticos, ligação com a AST]
```

## 9. Testes

| Tipo | Arquivo | O que cobre |
| --- | --- | --- |
| Unitário por regra (positivo e negativo) | `test_semantico.py` | cada uma das 7 regras dispara no programa ruim e não dispara no correto; campos do diagnóstico; sugestão; tabela; cascata; aninhamento profundo |
| Endpoints | `test_api_semantico.py` | contrato, preservação das Etapas 3 e 4, não execução por erro léxico/sintático, sem stack trace, determinismo |
| Casos documentados | `test_casos_etapa4.py` (CT-S01, CT-S02) | agora ativos |
| Interface | `semantico-ui.test.js` | tabela, diagnósticos, rótulos distintos, `<mark>` no lugar certo, ligação com a AST, não execução, sem HTML injetado |
| Consistência entre visões | `semantico-ui.test.js` | a seção semântica vem depois da sintática e antes da contagem; a árvore referenciada é a mesma da seção sintática |
| Regressão Etapas 1 a 4 | toda a suíte anterior | continua passando sem alterações |

## 10. Novidade desta etapa e pergunta de avaliação

**Novidade registrada:** o diagnóstico semântico é **ancorado na AST que o aluno acabou de ver**: cada erro aponta o nó da árvore, e o botão "Ver este nó na árvore" leva até ele. Junto disso, o painel do Impacto em Cascata passou a mostrar a árvore **antes e depois** lado a lado. Não se afirma ineditismo mundial; há ferramentas educacionais com mensagens de erro didáticas. A afirmação é limitada: nas fontes lidas para este projeto não apareceu uma ferramenta que una (a) diagnóstico semântico ligado ao nó da AST e (b) comparação antes/depois da árvore na mesma tela. Isso é uma hipótese a ser avaliada, não um resultado.

**Pergunta de avaliação:** "Depois de usar o botão 'Ver este nó na árvore', você consegue dizer **qual parte da árvore** corresponde ao erro semântico mostrado?" (escala de 1 a 5 e campo aberto). Complementar: "O painel 'Antes e depois' ajudou você a ver o que mudou na árvore ao editar o código?". O plano completo está em `docs/avaliacao.md`.
