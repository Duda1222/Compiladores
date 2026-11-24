#!/usr/bin/env bash
# Teste de implantação / ponta a ponta contra a aplicação em execução.
# Use com a aplicação de pé:  docker compose up --build -d
# Depois:                      ./scripts/smoke_test.sh
# Para outro endereço:         BASE_URL=http://localhost:8081 ./scripts/smoke_test.sh

set -u
BASE_URL="${BASE_URL:-http://localhost:8080}"
ESPERA_MAX="${ESPERA_MAX:-60}"

aprovados=0
reprovados=0

ok()   { echo "  [OK]    $1"; aprovados=$((aprovados + 1)); }
falha() { echo "  [FALHA] $1"; reprovados=$((reprovados + 1)); }

# Compara o status HTTP de uma requisição.
verificar_status() {
  local descricao="$1" esperado="$2"; shift 2
  local obtido
  obtido=$(curl -s -o /dev/null -w "%{http_code}" "$@")
  if [ "$obtido" = "$esperado" ]; then ok "$descricao (HTTP $obtido)"; else falha "$descricao (esperado $esperado, obtido $obtido)"; fi
}

# Verifica se o corpo da resposta contém um trecho.
verificar_corpo() {
  local descricao="$1" trecho="$2"; shift 2
  local corpo
  corpo=$(curl -s "$@")
  if printf '%s' "$corpo" | grep -qF -- "$trecho"; then ok "$descricao"; else falha "$descricao (trecho não encontrado: $trecho)"; fi
}

echo "Aguardando a aplicação em $BASE_URL (até ${ESPERA_MAX}s)..."
inicio=$(date +%s)
until curl -sf "$BASE_URL/api/health" > /dev/null 2>&1; do
  if [ $(( $(date +%s) - inicio )) -ge "$ESPERA_MAX" ]; then
    echo "A aplicação não respondeu a tempo. Verifique: docker compose ps / docker compose logs"
    exit 2
  fi
  sleep 2
done
echo "Aplicação disponível."

echo
echo "Frontend (servido pelo Nginx)"
verificar_status "página inicial responde" 200 "$BASE_URL/"
verificar_corpo  "página identifica o sistema" "Compilador Educacional" "$BASE_URL/"
verificar_corpo  "página identifica a linguagem Python" "Python" "$BASE_URL/"
verificar_status "css/estilo.css disponível" 200 "$BASE_URL/css/estilo.css"
verificar_status "js/app.js disponível" 200 "$BASE_URL/js/app.js"
verificar_status "js/exemplos.js disponível" 200 "$BASE_URL/js/exemplos.js"
verificar_status "js/tokens.js disponível" 200 "$BASE_URL/js/tokens.js"
verificar_status "js/resultado.js disponível" 200 "$BASE_URL/js/resultado.js"
verificar_status "js/sintatico.js disponível (Etapa 4)" 200 "$BASE_URL/js/sintatico.js"
verificar_status "js/cascata.js disponível" 200 "$BASE_URL/js/cascata.js"
verificar_status "js/experimentos.js disponível" 200 "$BASE_URL/js/experimentos.js"
verificar_status "css/cascata.css disponível" 200 "$BASE_URL/css/cascata.css"

echo
echo "Backend via proxy do Nginx (comunicação entre contêineres)"
verificar_corpo  "GET /api/health" '"status":"ok"' "$BASE_URL/api/health"
verificar_corpo  "GET /api/hello (regressão da Etapa 1)" "Hello, World!" "$BASE_URL/api/hello"

echo
echo "Contrato de POST /api/analisar"
JSON=(-H "Content-Type: application/json")
verificar_status "código válido" 200 -X POST "${JSON[@]}" -d '{"codigo":"x = 10"}' "$BASE_URL/api/analisar"
verificar_corpo  "resposta confirma recebimento" '"recebido":true' -X POST "${JSON[@]}" -d '{"codigo":"x = 10"}' "$BASE_URL/api/analisar"
verificar_corpo  "scanner: lista de tokens" '"tipo":"IDENTIFICADOR"' -X POST "${JSON[@]}" -d '{"codigo":"x = 10"}' "$BASE_URL/api/analisar"
verificar_corpo  "scanner: literal inteiro reconhecido" '"tipo":"LITERAL_INTEIRO"' -X POST "${JSON[@]}" -d '{"codigo":"x = 10"}' "$BASE_URL/api/analisar"
verificar_corpo  "scanner: sucesso true sem erros" '"sucesso":true' -X POST "${JSON[@]}" -d '{"codigo":"x = 10"}' "$BASE_URL/api/analisar"
verificar_status "scanner: código com erro léxico (HTTP 200)" 200 -X POST "${JSON[@]}" -d '{"codigo":"x = 10 @ 2"}' "$BASE_URL/api/analisar"
verificar_corpo  "scanner: erro léxico reportado" '"tipo":"ERRO_LEXICO"' -X POST "${JSON[@]}" -d '{"codigo":"x = 10 @ 2"}' "$BASE_URL/api/analisar"
verificar_corpo  "scanner: sucesso false com erro" '"sucesso":false' -X POST "${JSON[@]}" -d '{"codigo":"x = 10 @ 2"}' "$BASE_URL/api/analisar"
verificar_corpo  "scanner: INDENT/DEDENT em blocos" '"tipo":"INDENT"' -X POST "${JSON[@]}" -d '{"codigo":"if x:\n    y = 1\n"}' "$BASE_URL/api/analisar"
# Etapa 4: análise sintática e AST
verificar_corpo  "parser: bloco lexico preservado" '"lexico":{' -X POST "${JSON[@]}" -d '{"codigo":"x = 10"}' "$BASE_URL/api/analisar"
verificar_corpo  "parser: AST do programa" '"tipo":"Programa"' -X POST "${JSON[@]}" -d '{"codigo":"x = 10 + 5 * 2"}' "$BASE_URL/api/analisar"
verificar_corpo  "parser: nó de atribuição" '"tipo":"Atribuicao"' -X POST "${JSON[@]}" -d '{"codigo":"x = 10"}' "$BASE_URL/api/analisar"
verificar_corpo  "parser: nó de condicional" '"tipo":"Condicional"' -X POST "${JSON[@]}" -d '{"codigo":"if x:\n    y = 1\n"}' "$BASE_URL/api/analisar"
verificar_status "parser: erro sintático (HTTP 200)" 200 -X POST "${JSON[@]}" -d '{"codigo":"x = 10 +"}' "$BASE_URL/api/analisar"
verificar_corpo  "parser: erro sintático reportado" '"tipo":"ERRO_SINTATICO"' -X POST "${JSON[@]}" -d '{"codigo":"x = 10 +"}' "$BASE_URL/api/analisar"
verificar_corpo  "parser: ast nula quando há erro" '"ast":null' -X POST "${JSON[@]}" -d '{"codigo":"x = = 3"}' "$BASE_URL/api/analisar"
verificar_corpo  "parser: não executa com erro léxico" '"executado":false' -X POST "${JSON[@]}" -d '{"codigo":"x = 10 @ 2"}' "$BASE_URL/api/analisar"
verificar_status "texto vazio" 422 -X POST "${JSON[@]}" -d '{"codigo":""}' "$BASE_URL/api/analisar"
verificar_status "somente espaços" 422 -X POST "${JSON[@]}" -d '{"codigo":"   \n  "}' "$BASE_URL/api/analisar"
verificar_status "campo ausente" 400 -X POST "${JSON[@]}" -d '{"outro":"x"}' "$BASE_URL/api/analisar"
verificar_status "JSON malformado" 400 -X POST "${JSON[@]}" -d '{codigo: x' "$BASE_URL/api/analisar"
verificar_status "método não permitido" 405 "$BASE_URL/api/analisar"

echo
echo "Contrato de POST /api/cascata (Impacto em Cascata)"
CASCATA_OK='{"codigo_antes":"x = 1\n","codigo_depois":"x = 2\n"}'
CASCATA_BARREIRA='{"codigo_antes":"x = 1\n","codigo_depois":"x = 1 @ 2\n"}'
verificar_status "duas versões válidas" 200 -X POST "${JSON[@]}" -d "$CASCATA_OK" "$BASE_URL/api/cascata"
verificar_corpo  "resumo das quatro fases" '"resumo":{' -X POST "${JSON[@]}" -d "$CASCATA_OK" "$BASE_URL/api/cascata"
verificar_corpo  "narrativa da cascata" '"narrativa":' -X POST "${JSON[@]}" -d "$CASCATA_OK" "$BASE_URL/api/cascata"
verificar_corpo  "AST comparada nó a nó" '"desfecho":"comparada"' -X POST "${JSON[@]}" -d "$CASCATA_OK" "$BASE_URL/api/cascata"
verificar_corpo  "erro léxico barra a cascata" '"desfecho":"nao_executada"' -X POST "${JSON[@]}" -d "$CASCATA_BARREIRA" "$BASE_URL/api/cascata"
verificar_status "um dos lados vazio" 422 -X POST "${JSON[@]}" -d '{"codigo_antes":"x = 1","codigo_depois":""}' "$BASE_URL/api/cascata"
verificar_status "campo ausente na cascata" 400 -X POST "${JSON[@]}" -d '{"codigo_antes":"x = 1"}' "$BASE_URL/api/cascata"

echo
echo "Resumo: $aprovados aprovados, $reprovados reprovados."
[ "$reprovados" -eq 0 ]
