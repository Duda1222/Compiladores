# Formulário de avaliação (texto completo)

Versão legível do formulário anônimo. Para criar o Google Forms automaticamente, use `docs/formulario/criar_formulario.gs` (instruções no próprio arquivo). Não há campo de nome nem de e-mail.

**Consentimento (obrigatório):** participação voluntária e anônima, sem dados pessoais, desistência a qualquer momento, uso apenas acadêmico e agrupado.

**Perfil:** P1 (ponto do curso: ainda não cursei / cursando / já cursei / outro); P2 (uso de Python: nunca / algumas vezes / frequência).

**Tarefas observáveis (múltipla escolha, com gabarito):**

| ID | Tarefa | Resposta correta |
| --- | --- | --- |
| T1 | Digitar `x = y + 1` e dizer que tipo de erro foi apontado | Erro semântico |
| T2 | Clicar em "Ver este nó na árvore" e dizer qual nó ficou destacado | Identificador y |
| T3 | No Impacto em Cascata, trocar `x + 1` por `x + 2` e dizer qual nó mudou no painel "Antes e depois" | Numero (de 1 para 2) |

**SUS em português do Brasil (itens 1 a 10, escala de 1 a 5):** versão de Lourenço, Carmona e Lopes (2022), conforme a Tabela 1 do artigo.

1. Eu acho que gostaria de usar esse sistema frequentemente.
2. Eu achei esse sistema desnecessariamente complexo.
3. Eu achei esse sistema fácil de usar.
4. Eu achei que precisaria de ajuda de uma pessoa técnica para ser capaz de usar esse sistema.
5. Eu achei que as várias funções desse sistema foram bem integradas.
6. Eu acho que o sistema apresenta muita inconsistência.
7. Eu imagino que a maioria das pessoas pode aprender a usar esse sistema rapidamente.
8. Eu achei esse sistema muito pesado para usar.
9. Eu me senti muito seguro usando o sistema.
10. Eu precisei aprender muitas coisas antes que pudesse utilizar esse sistema.

**Perguntas sobre a novidade (1 a 5, "discordo totalmente" a "concordo totalmente"):**

- **N1 (pergunta de avaliação principal):** Consegui dizer qual parte da árvore corresponde ao erro semântico mostrado.
- N2: O painel "Antes e depois" me ajudou a ver o que mudou na árvore ao editar o código.
- N3: A explicação "Como corrigir" me ajudou a entender o erro semântico.
- N4: As mensagens deixam claro se o erro é léxico, sintático ou semântico.

**Abertas (opcionais):** A1 (o que mais ajudou) e A2 (o que confundiu, faltou ou poderia melhorar).

Depois de coletar, exporte as respostas em CSV (Respostas > ícone da planilha > Arquivo > Baixar > .csv) e rode `python scripts/analisar_avaliacao.py respostas.csv`. O script procura as colunas pelo começo do título (SUS1 a SUS10, N1 a N4, T1 a T3, A1, A2), corrige T1 a T3 pelo gabarito acima e calcula o escore SUS, medianas, médias e percentuais.
