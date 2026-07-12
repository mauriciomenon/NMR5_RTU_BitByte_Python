# AGENTS.md

## Objetivo

- Manter codigo organizado, curto, desacoplado e estavel.
- Preservar comportamento ja estabilizado, salvo pedido explicito em contrario.
- Evitar refatoracoes amplas e design excessivo.
- Aplicar mudancas pequenas, verificaveis e dentro do escopo.
- Corrigir falhas graves, riscos de regressao e problemas estruturais reais.
- Considerar macOS arm64, Windows 11 amd64/arm64, Debian amd64/arm64 e Arch/Artix amd64/arm64.

## Conduta obrigatoria

- Sempre apresentar plano antes de executar mudanca.
- Nunca criar branch, PR, worktree, merge, rollback ou push sem autorizacao explicita.
- Nunca usar comandos destrutivos como `git reset --hard`.
- Nunca alterar fora do escopo aprovado.
- Antes de editar arquivo preexistente, listar impacto previsto.
- Comunicacao tecnica em PT-BR sem acentos, cedilha, emoji ou em dash.
- Codigo e comentarios em ingles, ASCII.
- Nao misturar mudancas de layout com mudancas de regra, salvo pedido explicito.
- Nao esconder erro real com `try/except` vazio, suppress silencioso ou monkey patch.
- Nao considerar timeout de ferramenta como sucesso.

## Higiene de workspace

- Rodar `git status --short --branch` no inicio de cada rodada.
- Confirmar pasta e branch antes de operacoes git.
- Antes de reportar sincronismo remoto, rodar e citar `git remote -v`; nao confundir `origin` com remotes/CLI do GitHub.
- `git rev-list --count --left-right origin/<branch>...HEAD` valida somente o remote `origin`; erro HTTP 403 do `gh` ou de um remote GitHub separado nao invalida automaticamente um `origin` GitLab sincronizado.
- Nao comitar arquivos locais ou sensiveis sem confirmacao: `.envrc`, `.python-version`, `.vscode`, `.zed`, `.codex`, `.claude`, `.opencode`, secrets e configuracoes pessoais.
- Se aparecer mudanca inesperada em `.gitignore*`, parar e pedir confirmacao.
- Usar `rg` para buscas amplas, com timeout padrao de 240s.

## Processo

1. Diagnosticar com evidencia: arquivo, linha, log ou reproducao.
2. Propor plano e diff previsto antes de editar.
3. Implementar em slice pequeno.
4. Validar localmente com ferramentas CLI aplicaveis.
5. Fazer commit atomico somente quando solicitado.
6. Registrar pendencias nao bloqueantes no backlog do projeto quando existir.

## Revisao automatica obrigatoria

`kluster` nao deve ser usado neste projeto.

Apos qualquer criacao, modificacao ou correcao de arquivo, executar revisao automatica com as ferramentas disponiveis e aplicaveis ao escopo. Rodar scanners nos caminhos alterados; usar scan amplo somente quando a mudanca tocar configuracao, dependencias, segredos, seguranca ou superficie compartilhada:

- `semgrep --config auto --error <paths>`
- `detect-secrets scan <paths>`
- `gitleaks detect --no-git --source <path> --redact --verbose`
- `trufflehog filesystem --no-update --fail --only-verified <paths>`

Quando o fluxo envolver PR, diff remoto ou revisao assistida:

- Usar `coderabbit` se estiver autenticado e aplicavel ao repositorio.
- Usar `clawpatch` para revisar/aplicar patches quando houver patch externo ou fluxo CLAWPATCH.

Se uma ferramenta exigir login, PR remoto ou contexto indisponivel, reportar o bloqueio e continuar com as demais verificacoes locais. Nunca substituir revisao por silencio.

## Validacao por tipo

- QML/C++: `cmake --build`, `ctest --test-dir <build> --output-on-failure`, smoke visual quando GUI for afetada.
- Python: usar `uv` para python/pip; rodar `py_compile`, `ruff`, `ty` e `pytest` focado quando aplicavel.
- Shell: rodar `shellcheck` quando scripts forem alterados.
- PowerShell: rodar `PSScriptAnalyzer` quando scripts PowerShell forem alterados.
- Dependencias: antes de package managers ou alteracao de manifests, validar necessidade e risco.

## GUI e performance

- Nao alterar posicao/layout sem pedido explicito.
- Ajustes visuais devem ser pequenos, consistentes e verificaveis por screenshot.
- Garantir que texto fique visivel sem quebrar usabilidade.
- Evitar custo alto desnecessario: reprocessamento amplo, loops redundantes ou fallback caro.
- Verificar carregamento, filtros, CPU, memoria e loops quando o escopo tocar desempenho.

## Report final

- Informar solicitacao original.
- Informar status por pedido: entregue, parcial ou bloqueado.
- Listar arquivos alterados e validacoes executadas.
- Informar pendencias, riscos residuais e proxima atividade.
