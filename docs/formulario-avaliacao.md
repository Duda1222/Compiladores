# Formulário de avaliação (versão aplicada)

Formulário anônimo de 22 perguntas (cerca de 10 minutos), sem login, aplicado a colegas da disciplina. Criado no Google Forms por `docs/formulario/criar_formulario.gs`. Uma versão curta (5 perguntas) existe em `docs/formulario/criar_formulario_curta.gs`, mas **não foi a aplicada**. Não há campo de nome nem de e-mail; o consentimento é a primeira pergunta.

| # | Pergunta | Tipo | Gabarito |
| --- | --- | --- | --- |
| Consentimento | Participação voluntária e anônima | múltipla escolha | |
| P1, P2 | Perfil mínimo: cursando Compiladores? experiência com Python | múltipla escolha | |
| T1 | Tipo de erro de `x = y + 1` | múltipla escolha | Erro semântico |
| T2 | Nó destacado por "Ver este nó na árvore" para `x = y + 1` | múltipla escolha (com "Não consegui") | Identificador y |
| T3 | Nó que mudou no "Antes e depois" ao trocar `x + 1` por `x + 2` | múltipla escolha (com "Não consegui") | Numero (de 1 para 2) |
| SUS1 a SUS10 | Escala SUS em português do Brasil (Lourenço, Carmona e Lopes, 2022, Tabela 1) | grade, 1 a 5 | |
| N1 a N4 | N1 árvore x erro; N2 "Antes e depois"; N3 "Como corrigir"; N4 clareza do tipo de erro | grade, 1 a 5 | |
| A1, A2 | O que ajudou; o que confundiu ou faltou | texto, opcional | |

**Pergunta de avaliação da novidade:** N1 (confrontada com T2) e N2 (confrontada com T3).

**Depois de coletar:** Respostas > planilha > baixar .csv, e `python scripts/analisar_avaliacao.py respostas.csv`. O script lê as colunas de grade do Forms, corrige T1 a T3 pelo gabarito, calcula SUS com intervalo de confiança (regras de Clark et al., 2021), medianas, acertos, cruzamento percepção x desempenho e sensibilidade para respostas com SUS idêntico. Resultado em `resultados-avaliacao.md`.
