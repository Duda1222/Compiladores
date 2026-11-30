# Formulário de avaliação (versão curta)

Formulário anônimo de 5 perguntas, cerca de 2 minutos, sem login. Para criar ou atualizar o Google Forms, use `docs/formulario/criar_formulario.gs`. O consentimento fica no texto de abertura ("ao responder, você concorda em participar"); não há campo de nome nem de e-mail.

| # | Pergunta | Tipo | Gabarito |
| --- | --- | --- | --- |
| T2 | Digitar `x = y + 1`, clicar em "Ver este nó na árvore" e dizer qual nó ficou destacado | múltipla escolha | Identificador y |
| T3 | No Impacto em Cascata, trocar `x + 1` por `x + 2` e dizer qual nó mudou no painel "Antes e depois" | múltipla escolha | Numero (de 1 para 2) |
| N1, N2 | N1: "Consegui dizer qual parte da árvore corresponde ao erro semântico." N2: "O painel 'Antes e depois' me ajudou a ver o que mudou na árvore." | grade, 1 a 5 | |
| SUS1 a SUS10 | Escala SUS em português do Brasil (Lourenço, Carmona e Lopes, 2022, Tabela 1) | grade, 1 a 5 | |
| A1 | Algo que ajudou, confundiu ou faltou? | texto, opcional | |

**SUS (itens 1 a 10):**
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

**Pergunta de avaliação da novidade:** N1 (confrontada com T2) e N2 (confrontada com T3).

**O que foi cortado e por quê:** perfil do respondente, a tarefa T1, as perguntas N3 e N4 e um dos campos abertos, para o formulário caber em cerca de 2 minutos. Consequência: não dá para comparar por experiência prévia (limitação registrada em `avaliacao.md`).

**Depois de coletar:** Respostas > ícone da planilha > Baixar .csv, e `python scripts/analisar_avaliacao.py respostas.csv`. O script lê as colunas de grade no formato do Forms (`Título [SUS1. ...]`), corrige T2 e T3 pelo gabarito e calcula SUS, medianas e acertos.
