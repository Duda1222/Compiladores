# Resultados dos testes funcionais (Tarefa 5)

Execução de 2026-12-02 com `python scripts/testes_funcionais.py`, contra: cliente de teste do Flask (sem rede).
Cada linha traz o resultado **obtido** na execução, não o esperado copiado.

**Resumo:** 25 de 25 casos aprovados, nenhum reprovado.

| ID | Categoria | Entrada | Resultado esperado | Resultado obtido | Situação |
| --- | --- | --- | --- | --- | --- |
| CF-01 | Válida | `x = 10` (atribuição simples) | sem erros em nenhuma fase | HTTP 200; léxico, sintático e semântico sem erros | aprovado |
| CF-02 | Válida | `a = 2 + 3 * 4` com `b = (a - 1) / 2` | sem erros em nenhuma fase | HTTP 200; léxico, sintático e semântico sem erros | aprovado |
| CF-03 | Válida | `while` com contador definido antes | sem erros em nenhuma fase | HTTP 200; léxico, sintático e semântico sem erros | aprovado |
| CF-04 | Válida | `if`/`else` com variável definida nos dois ramos | sem erros em nenhuma fase | HTTP 200; léxico, sintático e semântico sem erros | aprovado |
| CF-05 | Inválida (léxico) | `x = 10 @ 2` | erro léxico em 1:8; fases seguintes não executam | HTTP 200; erro léxico em 1:8; parser e semântica não executados | aprovado |
| CF-06 | Inválida (léxico) | `x = 3.` (decimal sem dígitos) | erro léxico em 1:5 | HTTP 200; erro léxico em 1:5; parser e semântica não executados | aprovado |
| CF-07 | Inválida (léxico) | indentação inconsistente no 3º comando | erro léxico de indentação (3:1) | HTTP 200; erro léxico em 3:1; parser e semântica não executados | aprovado |
| CF-08 | Inválida (sintático) | `x = 10 +` (operando faltando) | erro sintático em 1:9; semântica não executa | HTTP 200; 1 erro(s) sintático(s), primeiro em 1:9; semântica não executada | aprovado |
| CF-09 | Inválida (sintático) | `if x = 3:` (= no lugar de ==) | erro sintático; semântica não executa | HTTP 200; 1 erro(s) sintático(s), primeiro em 1:6; semântica não executada | aprovado |
| CF-10 | Inválida (sintático) | `else` sem `if` | erro sintático em 1:1 | HTTP 200; 1 erro(s) sintático(s), primeiro em 1:1; semântica não executada | aprovado |
| CF-11 | Inválida (semântico) | `x = y + 1` (y nunca definida) | IDENTIFICADOR_NAO_DEFINIDO em 1:5 | sintaxe ok; IDENTIFICADOR_NAO_DEFINIDO (1:5) | aprovado |
| CF-12 | Inválida (semântico) | `x = 10 / 0` | DIVISAO_POR_ZERO em 1:10 | sintaxe ok; DIVISAO_POR_ZERO (1:10) | aprovado |
| CF-13 | Inválida (semântico) | soma com valor lógico (`ok + 1`) | OPERANDO_NAO_NUMERICO | sintaxe ok; OPERANDO_NAO_NUMERICO (2:5) | aprovado |
| CF-14 | Inválida (semântico) | comparar lógico com número de ordem (`ok < 3`) | TIPOS_INCOMPARAVEIS | sintaxe ok; TIPOS_INCOMPARAVEIS (2:5) | aprovado |
| CF-15 | Aviso (semântico) | variável definida só no `if` e usada depois | VARIAVEL_POSSIVELMENTE_NAO_DEFINIDA (aviso) | sintaxe ok; VARIAVEL_POSSIVELMENTE_NAO_DEFINIDA (4:5) | aprovado |
| CF-16 | Semântico | erro em cadeia: `x = y + 1`, `z = x * 2`, `w = z < 3` | um único erro (sem cascata de mensagens) | 1 erro semântico (z e w não geram erros em cascata) | aprovado |
| CF-17 | Limite | código vazio | HTTP 422 | HTTP 422; sem stack trace | aprovado |
| CF-18 | Limite | código só com espaços e quebras de linha | HTTP 422 | HTTP 422; sem stack trace | aprovado |
| CF-19 | Limite | código maior que o limite (200 mil caracteres) | HTTP 413 ou 422, sem stack trace | HTTP 413; sem stack trace | aprovado |
| CF-20 | Limite | corpo da requisição que não é JSON | HTTP 400, 415 ou 422 | HTTP 400 | aprovado |
| CF-21 | Segurança | HTML e `<script>` dentro de comentário | comentário ignorado pelo scanner; resposta JSON, sem token do script | HTTP 200; o conteúdo do comentário foi ignorado pelo scanner (nenhum token 'script'); a resposta é JSON | aprovado |
| CF-22 | Regressão | resposta de `x = 1` mantém os campos das Etapas 3 e 4 | todos os campos presentes | todos os campos das Etapas 3, 4 e 5 presentes | aprovado |
| CF-23 | Cascata | mudar `x + 1` para `x + 2` | AST comparável, epicentro no número | HTTP 200; AST comparável, 1 nó(s) no epicentro, 4 afetados | aprovado |
| CF-24 | Cascata | introduzir erro léxico na versão nova | AST do 'depois' não executada (barreira) | HTTP 200; desfecho da AST: nao_executada | aprovado |
| CF-25 | Cascata | versão 'antes' vazia | HTTP 422 | HTTP 422 | aprovado |

Limite desta bateria: são casos escolhidos pela autora; eles mostram que os comportamentos previstos funcionam, não que não existam outros defeitos.
