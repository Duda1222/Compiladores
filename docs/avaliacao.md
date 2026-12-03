# Avaliação do software (Tarefa 5)

Protocolo, método, literatura, resultados e limitações. O PDF entregue na tarefa tem o mesmo conteúdo. Dados brutos tratados: `resultados-avaliacao.md` (gerado por `scripts/analisar_avaliacao.py`); testes funcionais: `resultados-testes-funcionais.md`.

## 1. Contexto

O software educacional deste projeto analisa um programa em um subconjunto de Python em três fases (léxica, sintática e semântica) e mostra cada uma na tela: tokens, árvore sintática (AST), tabela de símbolos e diagnósticos. O diferencial é o **Impacto em Cascata**: o aluno edita o programa e vê até onde a mudança chegou, fase a fase, com a árvore **antes e depois** lado a lado. Na Etapa 5, cada erro semântico aponta o **nó da AST** onde ocorre, e um botão leva o aluno até ele.

Este documento define como o software será avaliado, quais evidências já existem e quais ainda dependem de pessoas. O registro técnico está no repositório (`docs/avaliacao.md`, `docs/resultados-testes-funcionais.md`, `docs/formulario-avaliacao.md`).

## 2. Síntese dos artigos pesquisados

Foram lidos os quatro trabalhos abaixo, nos textos completos, com os números citados conferidos no texto. Os três primeiros embasam a escolha do método; o quarto é um modelo de como um artigo do eixo de ensino de compiladores relata (e limita) a sua avaliação.

**[1] Clark, Dabkowski, Driscoll, Kennedy, Kloo e Shi (2021).** O artigo trata de como relatar a incerteza de escores da *System Usability Scale* (SUS) quando poucas pessoas respondem. A SUS, criada por Brooke (1996), é um questionário de dez itens cujo resultado vai de 0 a 100, e o estudo é resumido pela média dos escores individuais. Os autores mostram que, com amostra pequena, os intervalos de confiança usuais falham: os escores históricos têm assimetria negativa e ficam presos entre 0 e 100, então o limite superior do intervalo costuma ultrapassar 100. Propõem regras de decisão por tamanho de amostra: com 5 respondentes ou menos, nem o bootstrap expandido nem a distribuição t são confiáveis; com 6 a 8, o bootstrap expandido tem cobertura aceitável e respeita os limites; com 9 ou mais, a distribuição t respeita os limites. *Uso neste projeto:* é a razão de o script de análise escolher o método do intervalo de confiança pelo número de respondentes e de **não calcular** intervalo com 5 respostas ou menos, em vez de exibir um intervalo enganoso. Como o plano é ouvir de 8 a 15 colegas, este é o caso real. *Limite:* o artigo trata do cálculo do escore e do intervalo, não do que fazer com ele em ferramentas educacionais; a interpretação em faixas vem de [2].

**[2] Lourenço, Carmona e Lopes (2022).** Estudo metodológico que adaptou a SUS ao português do Brasil: duas traduções independentes, síntese, retrotradução por dois nativos, avaliação por comitê de oito especialistas (duas rodadas) e teste com 100 estudantes de graduação (61 de Enfermagem e 39 de Análise de Sistemas), que avaliaram o WhatsApp. O alfa de Cronbach foi 0,76 (aceitável). A análise fatorial sugeriu três domínios, mas os autores mantiveram a estrutura unidimensional original. As faixas de interpretação propostas são: até 20,5 (pior imaginável), 21 a 38,5 (pobre), 39 a 52,5 (média), 53 a 73,5 (boa), 74 a 85,5 (excelente) e 86 a 100 (melhor imaginável). *Uso:* os dez itens em português do formulário vêm da Tabela 1 deste artigo, e as faixas acima interpretam o escore. *Limite declarado pelos autores:* teste em uma única universidade privada, com amostra não aleatória e um só sistema.

**[3] Hundhausen, Douglas e Stasko (2002).** Meta-estudo de 24 estudos experimentais sobre visualização de algoritmos no ensino de computação. Resultado: efeitos mistos (11 dos 24 estudos tiveram resultado significativo). A teoria do construtivismo cognitivo foi a que melhor previu os resultados: atividades que exigem esforço ativo do aluno (prever, construir entradas, programar) superaram a visualização passiva. O conhecimento procedural foi mais sensível à intervenção do que o conceitual, e medir pré e pós-teste pareceu mais sensível do que só o pós-teste, com o alerta de que o pré-teste pode ensinar parte do conteúdo. Os autores concluem que importa mais *como o aluno usa* a visualização do que *o que ela mostra*, e sugerem medidas complementares como testes de usabilidade, questionários e estudos observacionais. *Uso:* é a razão de o protocolo incluir **tarefas ativas** (T1 a T3), em vez de perguntar só "você gostou?", e de a pergunta da novidade pedir que o aluno *demonstre* algo (dizer qual nó corresponde ao erro).

**[4] Graciano Junior, Grossert, Castello Branco Neto e Avila (2022), EduComp'22 (SBC).** "Ferramenta interativa para o ensino de compiladores": aplicação web com explicações e visualização das etapas de análise léxica e sintática. Os autores relatam que apenas 5 alunos usaram o sistema e preencheram o formulário, que por isso os resultados não foram incluídos, e apontam como causas o baixo engajamento (a disciplina não era ofertada no período), a pandemia e o número pequeno de respondentes. *Uso:* é um modelo de venue e de tema, e uma lição prática: o protocolo abaixo prevê recrutar além de uma turma, definir de antemão o número mínimo de respostas e registrar mesmo um resultado pequeno, com a limitação dita.

**Sobre a "dica de ouro".** Não sei em qual evento a autora pretende submeter; o EduComp (SBC) foi usado como modelo por tratar do mesmo tema, e a avaliação de ferramentas educacionais em eventos como o SBIE costuma combinar usabilidade (SUS) e percepção. Se o evento-alvo for outro, a lista do item 8 deve ser trocada pelos artigos dele.

## 3. Método escolhido e justificativa

O método é **misto e leve**, combinando quatro instrumentos, cada um respondendo a uma pergunta diferente:

| Instrumento | Pergunta que responde | Por que este |
| --- | --- | --- |
| Testes funcionais estruturados (25 casos) | O software faz o que promete com entradas válidas e inválidas? | Verifica corretude sem depender de pessoas; roda de novo a cada mudança. |
| Tarefas observáveis T1 a T3 (acerto/erro) | O aluno consegue *fazer* algo com a novidade? | Hundhausen et al. [3]: o uso ativo prevê melhor o efeito do que a opinião. |
| SUS em português (10 itens) | A interface é percebida como usável? | Lourenço et al. [2]: versão brasileira adaptada e com confiabilidade aceitável (alfa de Cronbach de 0,76). Clark et al. [1]: como relatar o escore com poucas respostas. |
| Perguntas Likert N1 a N4 e abertas A1 e A2 | A novidade foi percebida como útil? O que confundiu? | Mede a hipótese da novidade e capta o que a escala não prevê. |

**Por que não pré e pós-teste:** exigiria uma turma, um conteúdo de prova e um intervalo de tempo que o prazo não permite, e [3] alerta que o pré-teste pode ensinar parte do conteúdo. **Por que não avaliação heurística nem *think-aloud*:** pedem avaliadores treinados ou sessões individuais; ficam como trabalho futuro.

## 4. Pergunta de avaliação sobre a novidade

**Novidade:** o erro semântico aponta o nó da árvore que o aluno acabou de ver, e o painel mostra a árvore **antes e depois** de uma edição.

**Pergunta principal (N1, escala de 1 a 5):** "Consegui dizer qual parte da árvore corresponde ao erro semântico mostrado."
**Complementares:** N2 ("O painel 'Antes e depois' me ajudou a ver o que mudou na árvore"), N3 (utilidade do "Como corrigir") e N4 (clareza entre erro léxico, sintático e semântico). Cada pergunta de percepção é confrontada com a tarefa correspondente: **N1 com T2** e **N2 com T3**. Se a pessoa diz que conseguiu (N1 alto) mas errou T2, essa diferença é um achado, não um erro de coleta.

**Hipóteses definidas antes da coleta (podiam ser refutadas):** (H1) a maioria dos participantes acerta T2 e T3; (H2) a maioria concorda (4 ou 5) com N1 e N2. **Resultado:** H2 foi confirmada (65% e 69%); H1 **não** foi (42% e 31%). Detalhes no item 7.2.

## 5. Testes funcionais (executados)

Foram definidos e executados **25 casos** com ID, categoria, entrada, resultado esperado e resultado obtido: 4 entradas válidas, 3 com erro léxico, 3 com erro sintático, 6 semânticas (incluindo o caso em que um erro não deve gerar mensagens em cascata), 4 de limite (código vazio, só espaços, grande demais, corpo que não é JSON), 1 de segurança (HTML em comentário), 1 de regressão do contrato e 3 do Impacto em Cascata. **Resultado: 25 de 25 aprovados** contra o servidor em execução (registro completo, com o obtido em cada linha, em `docs/resultados-testes-funcionais.md`).

Além disso, a suíte automatizada do projeto roda 730 testes de backend e 233 de frontend (210 sem o servidor real), todos aprovados, incluindo regressão das Etapas 1 a 4.

| Faixa | Casos | Aprovados |
| --- | --- | --- |
| Válidas | CF-01 a CF-04 | 4 |
| Inválidas (léxico, sintático) | CF-05 a CF-10 | 6 |
| Semânticas | CF-11 a CF-16 | 6 |
| Limites e segurança | CF-17 a CF-21 | 5 |
| Regressão e Cascata | CF-22 a CF-25 | 4 |

**O que isso prova e o que não prova:** os casos mostram que os comportamentos previstos funcionam. Não provam ausência de defeitos, e foram escolhidos pela própria autora.

## 6. Formulário com colegas

O formulário aplicado é anônimo (sem nome, e-mail nem login) e tem **22 perguntas**: consentimento, perfil mínimo (P1, P2), as três tarefas (T1, T2, T3), a SUS em português (10 itens), N1 a N4 e dois campos abertos (A1, A2). Foi criado no Google Forms por um script (`docs/formulario/criar_formulario.gs`), e o texto completo está em `docs/formulario-avaliacao.md` e no PDF do formulário entregue junto.

**Privacidade:** nenhum dado pessoal é pedido; a participação é voluntária e pode ser interrompida; as respostas são tratadas de forma agrupada e usadas apenas no trabalho. A exportação do Google Forms traz só o carimbo de data e hora, que não é usado na análise.

**Sobre o tamanho:** uma versão curta (5 perguntas) foi preparada (`criar_formulario_curta.gs`), mas a coleta foi feita com a versão longa. **Aplicação real:** 26 respostas entre 09h09 e 14h21 de 02/12/2026.

## 7. Resultados e análise

### 7.1 Já medido: testes funcionais
25 de 25 casos aprovados (item 5). Nenhuma falha foi encontrada nesta bateria; isso é um fato observado sobre estes casos.

### 7.2 Formulário com colegas (26 respostas)

Os dados abaixo saem do CSV exportado do Google Forms, processado por `python scripts/analisar_avaliacao.py`. Os números são **fatos observados**; a leitura vem depois, no item 7.3.

**Quem respondeu.** 26 pessoas, todas marcaram "estou cursando Compiladores". Experiência com Python: 2 nunca usaram, 19 já usaram algumas vezes e 5 usam com frequência.

**Usabilidade (SUS).** Média **69,8** (mediana 67,5; mínimo 42,5; máximo 100). Pela faixa de [2], 53 a 73,5 é "boa". Intervalo de confiança de 95% da média (distribuição t, conforme a regra de [1] para 9 respondentes ou mais): **61,7 a 77,9**. Quatro respostas têm os 10 itens do SUS idênticos, o que contradiz os itens invertidos e sugere resposta sem leitura; sem elas a média é 73,4 (n = 22), na mesma faixa. Médias por item: nos cinco itens positivos entre 3,85 e 4,23; nos cinco negativos entre 2,15 e 2,62.

**Novidade (escala de 1 a 5).**

| Item | Mediana | Média | Concordam (4 ou 5) |
| --- | --- | --- | --- |
| N1: consegui dizer qual parte da árvore corresponde ao erro semântico | 4 | 3,85 | 17 de 26 (65%) |
| N2: o painel "Antes e depois" me ajudou a ver o que mudou | 4 | 3,96 | 18 de 26 (69%) |
| N3: o "Como corrigir" me ajudou a entender o erro | 4 | 4,15 | 18 de 26 (69%) |
| N4: as mensagens deixam claro o tipo de erro | 5 | 4,19 | 18 de 26 (69%) |

**Tarefas.**

| Tarefa | Acertos | Marcaram "Não consegui" | Acerto entre quem tentou |
| --- | --- | --- | --- |
| T1: tipo de erro de `x = y + 1` | 7 de 26 (27%) | não havia a opção | não se aplica |
| T2: nó destacado pelo botão "Ver este nó na árvore" | 11 de 26 (42%) | 9 | 11 de 17 (65%) |
| T3: nó que mudou no "Antes e depois" | 8 de 26 (31%) | 12 | 8 de 14 (57%) |

Em T1, as 19 respostas erradas foram: erro léxico (9), nenhum erro (6) e erro sintático (4). Por pessoa, nas três tarefas: 11 pessoas acertaram nenhuma, 7 acertaram uma, 5 acertaram duas e 3 acertaram as três.

**Percepção x desempenho.** Entre quem concordou com N1 (4 ou 5), 7 de 17 acertaram T2; entre quem não concordou, 4 de 9. Entre quem concordou com N2, 4 de 18 acertaram T3; entre quem não concordou, 4 de 8.

**Respostas abertas** (uma em cada campo): "As mensagens com a regra violada, o 'por quê' e o 'como corrigir', e o botão que leva ao nó da árvore" (o que ajudou) e "A página fica longa e com muita informação de uma vez; dividir em abas ou recolher seções deixaria mais leve" (o que confundiu).

### 7.3 Interpretação fundamentada

- **A percepção foi positiva e o desempenho foi baixo.** A usabilidade ficou na faixa "boa" e dois terços concordaram que a novidade ajudou, mas só 42% acertaram T2 e 31% acertaram T3, e 11 de 26 pessoas não acertaram nenhuma tarefa. Isso contraria a hipótese H1. Não é possível afirmar, com estes dados, que a novidade ajuda o aluno a *fazer* a tarefa; só que ele *diz* que ajuda.
- **A percepção não acompanhou o desempenho.** Quem concordou com N1 acertou T2 quase na mesma proporção de quem não concordou (7 de 17 contra 4 de 9), e quem concordou com N2 acertou menos T3 (4 de 18) do que quem não concordou (4 de 8). Com grupos tão pequenos, a diferença não permite concluir nada além de que as duas medidas não andaram juntas. Isso é coerente com o alerta de [3]: o que o aluno faz com a visualização prevê mais o efeito do que a opinião dele sobre ela.
- **O erro em T1 sugere que o problema pode estar antes da novidade.** Treze pessoas responderam "léxico", "sintático" ou "nenhum erro" para um programa que o software marca como erro semântico. Os dados não dizem por quê. As hipóteses plausíveis, não testadas aqui, são: parte das pessoas respondeu sem executar o software (o protocolo não registrou se cada uma o usou por conta própria ou viu a tela de outra pessoa); a tela longa escondeu a mensagem (um comentário aponta que a página tem informação demais); ou a diferença entre os tipos de erro não ficou clara. Para T2 e T3, 9 e 12 pessoas escolheram "Não consegui", o que também pode indicar dificuldade de encontrar o botão e o painel.
- **Respostas sem leitura inflam a percepção.** Quatro pessoas marcaram os 10 itens do SUS iguais. Concordar com tudo é um viés conhecido em questionários; a média sem elas fica em 73,4, então o resultado do SUS é robusto a isso.
- **O que se pode afirmar:** neste grupo de 26 colegas da mesma disciplina, a usabilidade percebida foi boa (SUS 69,8; IC 61,7 a 77,9) e a maioria disse que as novidades ajudam. **O que não se pode afirmar:** que elas melhoram a aprendizagem ou a capacidade de localizar um erro na árvore; os dados de desempenho apontam no sentido contrário.
- **O que fazer a seguir:** reduzir a quantidade de informação por tela (recolher seções, como sugeriu um colega), tornar o botão "Ver este nó na árvore" mais visível, guiar a primeira tarefa e repetir a avaliação registrando se cada pessoa usou o software.

**Modelo de análise (a preencher quando houver respostas), separando três coisas:**

| Tipo | O que entra | Exemplo de redação |
| --- | --- | --- |
| Fato observado | escores, medianas, acertos | "X de n acertaram T2." |
| Percepção relatada | Likert e abertas | "N respondentes disseram que o painel ajudou." |
| Interpretação fundamentada | leitura ligada aos dados e à literatura | "O acerto em T3 sugere que o antes e depois é legível, o que é coerente com [3] ao envolver uma tarefa ativa; com n pequeno, não generaliza." |

## 8. Limitações e ameaças à validade

- **Amostra de conveniência e homogênea:** 26 colegas, todos cursando a mesma disciplina; não representa estudantes em geral e não permite comparar quem já cursou e quem não cursou. Mesmo limite dos autores de [2] e [4].
- **Condição de uso não registrada:** não se sabe se cada pessoa usou o software diretamente ou acompanhou outra pessoa; isso afeta a leitura de T1, T2 e T3.
- **Respostas sem leitura:** 4 de 26 marcaram o SUS inteiro igual; foram mantidas na análise, com a sensibilidade informada.
- **Desempenho medido por múltipla escolha:** acertar T2 ou T3 ao acaso tem chance de 20% a 25% (cinco opções em T2 e quatro em T3, mais "Não consegui"); os acertos incluem palpites.
- **Hipótese de H1 refutada, mas por causa incerta:** o baixo acerto pode vir da novidade, do formulário (muito longo, 22 perguntas) ou do modo de aplicação; os dados não separam essas causas.
- **Viés de gentileza:** colegas tendem a avaliar bem o trabalho de quem conhecem. Mitigação: anonimato, tarefas com gabarito (que não dependem de gentileza) e comparar a nota com os acertos.
- **Validade interna:** sem grupo de controle nem pré-teste; **não é possível afirmar que o software melhora a aprendizagem**, apenas descrever usabilidade percebida e capacidade de realizar tarefas.
- **Intervalo de confiança frágil:** com 5 respondentes ou menos o script não calcula intervalo, porque [1] mostra que nenhum método simples é confiável; com 6 a 8 o intervalo é largo.
- **Validade de construto:** a SUS mede usabilidade, não compreensão do conteúdo; N1 e N2 são itens criados por nós e **não validados**.
- **Ambiente:** cada pessoa usa seu navegador e tela; não há controle de ruído.
- **Tarefas curtas e fechadas:** T2 e T3 usam exemplos escolhidos pela autora e múltipla escolha; um acerto pode ser palpite (25% a 33% de chance).
- **Autoavaliação dos testes funcionais:** os casos foram escritos pela mesma pessoa que implementou o software.
- **Conclusão de novidade limitada:** nas fontes lidas não apareceu uma ferramenta que una diagnóstico semântico ligado ao nó da AST e comparação antes/depois da árvore; isso é uma hipótese, não prova de ineditismo.

## 9. Protocolo de avaliação (passo a passo)

1. **Preparar:** confirmar que o software está no ar (link) e que os 25 testes funcionais passam (`python scripts/testes_funcionais.py`).
2. **Criar o formulário:** rodar `criar_formulario.gs` e colar o link do software na descrição.
3. **Recrutar** de 8 a 15 colegas por mais de um canal, explicando que é voluntário e anônimo.
4. **Aplicar:** cada pessoa abre o software em uma aba e o formulário em outra e responde (a versão longa leva cerca de 10 minutos), sem ajuda da autora (se perguntarem algo, anotar a dúvida como achado, sem explicar).
5. **Exportar** o CSV e rodar `python scripts/analisar_avaliacao.py`.
6. **Analisar** separando fato, percepção e interpretação (item 7.2) e registrar as respostas abertas sem retocá-las.
7. **Relatar** os limites do item 8 junto de cada conclusão. Se houvesse menos de 5 respostas, dizer isso explicitamente (como em [4]) em vez de omitir; neste caso houve 26.

## 10. Referências

1. CLARK, N.; DABKOWSKI, M.; DRISCOLL, P. J.; KENNEDY, D.; KLOO, I.; SHI, H. Empirical decision rules for improving the uncertainty reporting of small sample System Usability Scale scores. *International Journal of Human–Computer Interaction*, 2021 (versão aceita, pré-impressão). arXiv:2101.00455. https://arxiv.org/abs/2101.00455
2. LOURENÇO, D. F.; CARMONA, E. V.; LOPES, M. H. B. M. Tradução e adaptação transcultural da System Usability Scale para o português do Brasil. *Aquichan*, v. 22, n. 2, e2228, 2022. DOI: 10.5294/aqui.2022.22.2.8. Acesso aberto: https://aquichan.unisabana.edu.co/index.php/aquichan/article/view/16497
3. HUNDHAUSEN, C. D.; DOUGLAS, S. A.; STASKO, J. T. A meta-study of algorithm visualization effectiveness. *Journal of Visual Languages & Computing*, v. 13, n. 3, p. 259–290, 2002. DOI: 10.1006/S1045-926X(02)00028-9.
4. GRACIANO JUNIOR, W.; GROSSERT, I. T. S.; CASTELLO BRANCO NETO, W.; AVILA, A. (grafia do último sobrenome conforme citações do mesmo grupo; conferir no PDF) Ferramenta interativa para o ensino de compiladores. In: *Anais do II Simpósio Brasileiro de Educação em Computação (EduComp'22)*. Porto Alegre: SBC, 2022. Acesso aberto: https://sol.sbc.org.br/index.php/educomp/article/view/19217
5. BROOKE, J. SUS: a "quick and dirty" usability scale. In: JORDAN, P. W. et al. (Eds.). *Usability Evaluation in Industry*. London: Taylor & Francis, 1996. p. 189–194. (Citado a partir de [1] e [2]; não lido na íntegra.)

*Nota sobre os anexos:* os quatro artigos foram lidos em PDF completo e podem ser anexados à tarefa: [1] no arXiv (gratuito), [2] na revista Aquichan (acesso aberto), [3] em cópia obtida pela autora e [4] nos anais da SBC (acesso aberto). A versão oficial de [3] é paga, então confira a regra de uso antes de redistribuir o PDF.
