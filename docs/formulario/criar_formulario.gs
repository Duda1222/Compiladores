/**
 * Cria o formulário anônimo de avaliação do software (Tarefa 5).
 * Como usar: script.google.com > Novo projeto > colar este arquivo > Executar
 * "criarFormulario" > autorizar. O link do formulário aparece em Execução > Registros.
 * O formulário NÃO coleta e-mail nem nome (respostas anônimas).
 */
function criarFormulario() {
  var f = FormApp.create('Avaliação do software educacional de compiladores');
  f.setCollectEmail(false);
  f.setLimitOneResponsePerUser(false); // exigir login quebraria o anonimato
  f.setConfirmationMessage('Obrigada! Suas respostas ajudam a melhorar o software.');
  f.setDescription(
    'Este formulário faz parte da avaliação de um software educacional que mostra, passo a passo, ' +
    'como um compilador analisa um programa (léxico, sintático e semântico).\n\n' +
    'Privacidade: a participação é voluntária e anônima. Não pedimos nome, e-mail nem qualquer dado ' +
    'que identifique você. Você pode desistir a qualquer momento fechando a página. As respostas ' +
    'serão usadas somente em um trabalho acadêmico, de forma agrupada.\n\n' +
    'Tempo estimado: 10 a 12 minutos. Abra o software em outra aba: ' + 'COLE_AQUI_O_LINK_DO_SOFTWARE');

  f.addCheckboxItem().setTitle('Consentimento').setRequired(true)
    .setChoiceValues(['Li as informações acima e aceito participar de forma voluntária e anônima.']);

  f.addPageBreakItem().setTitle('Seu perfil (sem dados pessoais)');
  f.addMultipleChoiceItem().setTitle('P1. Em que ponto do curso você está?')
    .setChoiceValues(['Ainda não cursei Compiladores', 'Estou cursando Compiladores', 'Já cursei Compiladores', 'Outro']);
  f.addMultipleChoiceItem().setTitle('P2. Quanto você programa em Python?')
    .setChoiceValues(['Nunca', 'Já usei algumas vezes', 'Uso com frequência']);

  f.addPageBreakItem().setTitle('Parte 1: tarefas no software')
    .setHelpText('Digite o programa indicado na caixa de código do software e clique em Analisar.');
  f.addMultipleChoiceItem()
    .setTitle('T1. Digite:  x = y + 1  (sem definir y). Que tipo de erro o software apontou?')
    .setChoiceValues(['Erro léxico', 'Erro sintático', 'Erro semântico', 'Nenhum erro']).setRequired(true);
  f.addMultipleChoiceItem()
    .setTitle('T2. No erro do passo anterior, clique em "Ver este nó na árvore". Qual nó da árvore ficou destacado?')
    .setChoiceValues(['Programa', 'Atribuicao', 'Identificador y', 'Numero 1', 'Não consegui']).setRequired(true);
  f.addMultipleChoiceItem()
    .setTitle('T3. Na seção "Impacto em Cascata", coloque no Antes:  x = 1 (linha 1) e y = x + 1 (linha 2); ' +
              'no Depois troque o 1 da linha 2 por 2. Clique em Ver impacto, abra a fase AST e olhe o painel "Antes e depois". ' +
              'Qual nó mudou de valor?')
    .setChoiceValues(['Identificador x', 'Operador +', 'Numero (de 1 para 2)', 'Atribuicao', 'Não consegui']).setRequired(true);

  f.addPageBreakItem().setTitle('Parte 2: usabilidade (escala SUS, versão em português do Brasil)')
    .setHelpText('1 = discordo totalmente ... 5 = concordo totalmente. Pense no software como um todo.');
  var sus = [
    'Eu acho que gostaria de usar esse sistema frequentemente.',
    'Eu achei esse sistema desnecessariamente complexo.',
    'Eu achei esse sistema fácil de usar.',
    'Eu achei que precisaria de ajuda de uma pessoa técnica para ser capaz de usar esse sistema.',
    'Eu achei que as várias funções desse sistema foram bem integradas.',
    'Eu acho que o sistema apresenta muita inconsistência.',
    'Eu imagino que a maioria das pessoas pode aprender a usar esse sistema rapidamente.',
    'Eu achei esse sistema muito pesado para usar.',
    'Eu me senti muito seguro usando o sistema.',
    'Eu precisei aprender muitas coisas antes que pudesse utilizar esse sistema.'
  ];
  sus.forEach(function (t, i) {
    f.addScaleItem().setTitle('SUS' + (i + 1) + '. ' + t).setBounds(1, 5)
      .setLabels('Discordo totalmente', 'Concordo totalmente').setRequired(true);
  });

  f.addPageBreakItem().setTitle('Parte 3: as novidades do software');
  var nov = [
    ['N1', 'Consegui dizer qual parte da árvore corresponde ao erro semântico mostrado.'],
    ['N2', 'O painel "Antes e depois" me ajudou a ver o que mudou na árvore ao editar o código.'],
    ['N3', 'A explicação "Como corrigir" me ajudou a entender o erro semântico.'],
    ['N4', 'As mensagens deixam claro se o erro é léxico, sintático ou semântico.']
  ];
  nov.forEach(function (p) {
    f.addScaleItem().setTitle(p[0] + '. ' + p[1]).setBounds(1, 5)
      .setLabels('Discordo totalmente', 'Concordo totalmente').setRequired(true);
  });
  f.addParagraphTextItem().setTitle('A1. O que mais ajudou você a entender? (opcional)');
  f.addParagraphTextItem().setTitle('A2. O que confundiu, faltou ou poderia melhorar? (opcional)');

  Logger.log('Editar: ' + f.getEditUrl());
  Logger.log('Enviar aos colegas: ' + f.getPublishedUrl());
}
