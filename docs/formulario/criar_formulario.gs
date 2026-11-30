/**
 * Formulário anônimo e CURTO de avaliação do software (Tarefa 5): 5 perguntas,
 * cerca de 2 minutos. Sem nome, sem e-mail, sem login.
 *
 * Como usar: script.google.com > Novo projeto > colar este arquivo > Executar
 * "criarFormulario" > autorizar. Os links aparecem em Execução > Registros.
 * Para trocar o conteúdo de um formulário que já existe (mantendo o link),
 * coloque o ID dele em ID_EXISTENTE e execute "atualizarFormulario".
 */
var ID_EXISTENTE = '';

function montar(f) {
  f.setTitle('Avaliação do software educacional de compiladores');
  f.setCollectEmail(false);
  f.setLimitOneResponsePerUser(false); // exigir login quebraria o anonimato
  f.setConfirmationMessage('Obrigada! Suas respostas ajudam a melhorar o software.');
  f.setDescription(
    'Avaliação anônima de um software educacional que mostra como um compilador analisa um programa. ' +
    'Leva cerca de 2 minutos. Não pedimos nome nem e-mail, a participação é voluntária e você pode ' +
    'parar a qualquer momento. As respostas serão usadas só em um trabalho acadêmico, de forma agrupada. ' +
    'Ao responder, você concorda em participar.');

  f.addMultipleChoiceItem()
    .setTitle('T2. Digite x = y + 1 no software e clique em "Ver este nó na árvore" no erro. Qual nó ficou destacado?')
    .setChoiceValues(['Programa', 'Atribuicao', 'Identificador y', 'Numero 1', 'Não consegui'])
    .setRequired(true);
  f.addMultipleChoiceItem()
    .setTitle('T3. No Impacto em Cascata, troque x + 1 por x + 2 e veja a fase AST ("Antes e depois"). Qual nó mudou?')
    .setChoiceValues(['Identificador x', 'Operador +', 'Numero (de 1 para 2)', 'Atribuicao', 'Não consegui'])
    .setRequired(true);

  var escala = ['1', '2', '3', '4', '5'];
  f.addGridItem()
    .setTitle('Sobre as novidades (1 = discordo totalmente, 5 = concordo totalmente)')
    .setRows([
      'N1. Consegui dizer qual parte da árvore corresponde ao erro semântico.',
      'N2. O painel "Antes e depois" me ajudou a ver o que mudou na árvore.'
    ])
    .setColumns(escala)
    .setRequired(true);

  f.addGridItem()
    .setTitle('Usabilidade (1 = discordo totalmente, 5 = concordo totalmente)')
    .setRows([
      'SUS1. Eu acho que gostaria de usar esse sistema frequentemente.',
      'SUS2. Eu achei esse sistema desnecessariamente complexo.',
      'SUS3. Eu achei esse sistema fácil de usar.',
      'SUS4. Eu achei que precisaria de ajuda de uma pessoa técnica para ser capaz de usar esse sistema.',
      'SUS5. Eu achei que as várias funções desse sistema foram bem integradas.',
      'SUS6. Eu acho que o sistema apresenta muita inconsistência.',
      'SUS7. Eu imagino que a maioria das pessoas pode aprender a usar esse sistema rapidamente.',
      'SUS8. Eu achei esse sistema muito pesado para usar.',
      'SUS9. Eu me senti muito seguro usando o sistema.',
      'SUS10. Eu precisei aprender muitas coisas antes que pudesse utilizar esse sistema.'
    ])
    .setColumns(escala)
    .setRequired(true);

  f.addParagraphTextItem().setTitle('A1. Algo que ajudou, confundiu ou faltou? (opcional)');
}

function criarFormulario() {
  var f = FormApp.create('Avaliação do software educacional de compiladores');
  montar(f);
  Logger.log('Editar: ' + f.getEditUrl());
  Logger.log('Enviar aos colegas: ' + f.getPublishedUrl());
}

function atualizarFormulario() {
  var f = FormApp.openById(ID_EXISTENTE);
  Logger.log('Respostas já recebidas (não serão apagadas): ' + f.getResponses().length);
  f.getItems().forEach(function (item) { f.deleteItem(item); });
  montar(f);
  Logger.log('Atualizado. Enviar aos colegas: ' + f.getPublishedUrl());
}
