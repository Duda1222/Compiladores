// Experimentos do Impacto em Cascata.
//
// Um campo de texto livre produz, na maioria das vezes, edições sem graça: ou
// mudam um token e param ali, ou deslocam o arquivo inteiro e viram ruído. Os
// casos instrutivos são poucos e específicos, e é por isso que eles vêm
// prontos aqui. Cada experimento declara o que o aluno deve reparar.

export const EXPERIMENTOS = [
  {
    id: "um-digito",
    titulo: "1. Um dígito, uma onda inteira",
    repare:
      "Trocar 1 por 2 muda um único nó da árvore — mas todo o caminho dele até a raiz é marcado como afetado. É a cascata subindo.",
    antes: "x = 10\nwhile x > 0:\n    x = x - 1\n",
    depois: "x = 10\nwhile x > 0:\n    x = x - 2\n",
  },
  {
    id: "precedencia",
    titulo: "2. Parênteses reescrevem a árvore",
    repare:
      "Os tokens quase não mudam, mas a AST se reorganiza: a multiplicação deixa de ser a operação de cima. Precedência é estrutura, não texto.",
    antes: "y = 2 + 3 * 4\n",
    depois: "y = (2 + 3) * 4\n",
  },
  {
    id: "linha-nova",
    titulo: "3. Linha nova não é linha alterada",
    repare:
      "Inserir uma linha no topo empurra todo o resto para baixo. Os tokens aparecem como deslocados, não como alterados, e a subárvore antiga continua intacta.",
    antes: "x = 1\ny = 2\n",
    depois: "z = 0\nx = 1\ny = 2\n",
  },
  {
    id: "operador-relacional",
    titulo: "4. Trocar o operador da condição",
    repare:
      "O nó de comparação muda de atributo sem mudar de tipo. Compare com o experimento 2: ali a forma da árvore mudou, aqui só o conteúdo de um nó.",
    antes: "x = 5\nwhile x != 0:\n    x = x - 1\n",
    depois: "x = 5\nwhile x > 0:\n    x = x - 1\n",
  },
  {
    id: "quebra-parser",
    titulo: "5. Um caractere derruba o parser",
    repare:
      "Apagar o operando deixa os tokens quase iguais, mas o parser falha e a AST desaparece por completo. Erro sintático não é erro local.",
    antes: "x = 1\n",
    depois: "x = \n",
  },
  {
    id: "barreira-lexica",
    titulo: "6. A cascata para na barreira",
    repare:
      "Um símbolo inválido interrompe o pipeline na análise léxica: o parser nem chega a ser executado, então não existe AST para comparar.",
    antes: "x = 1\n",
    depois: "x = 1 @ 2\n",
  },
  {
    id: "indentacao",
    titulo: "7. Indentação é token em Python",
    repare:
      "Tirar os quatro espaços não muda nenhuma palavra do programa, mas remove INDENT e DEDENT — e sem bloco o while deixa de ter corpo.",
    antes: "x = 3\nwhile x > 0:\n    x = x - 1\n",
    depois: "x = 3\nwhile x > 0:\nx = x - 1\n",
  },
];

/** Busca um experimento pelo id; devolve ``null`` se não existir. */
export function buscarExperimento(id) {
  return EXPERIMENTOS.find((e) => e.id === id) ?? null;
}
