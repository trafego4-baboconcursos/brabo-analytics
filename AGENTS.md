# Brabo Analytics

Painel de lançamentos da Brabo. PBB (Banco do Brasil, inclui o prefixo PBC), PES (TJ-SP) e PI (INSS). APIs → ETL → Supabase → frontend/db_readers/ → FastAPI + Jinja2.

## Working Language

- Prefer Portuguese when communicating with the project owner.
- Keep code, commands, identifiers, and environment variable names exactly as implemented.
- Do not expose secrets from `.env` or logs in summaries, commits, docs, or chat.
- Before editing or diagnosing a file, read the actual file contents. Do not infer structure from filenames or old memory.
- If an API/tool call fails, report the error promptly and ask how to proceed instead of retrying silently in loops.

## Coding Guidelines

- Read the surrounding code before making changes.
- Follow existing module boundaries and local patterns.
- Keep edits scoped to the requested behavior.
- Do not refactor unrelated code while fixing a specific issue.
- Prefer structured parsing and existing helper APIs over ad hoc string manipulation.
- Add focused tests when behavior changes, especially for attribution, launch discovery, auth, or ETL transformations.
- Do not revert user changes unless explicitly asked.
- Avoid destructive git or filesystem commands unless the user clearly requested them.
- Never commit `.env`, Google client secret JSON files, YouTube tokens, CSV exports under `analises/` or `active-campaign/`, or files containing lead/customer PII.
- Official workspace path is `C:\dev\workspace-mmm`; if a session opens in an old OneDrive path, stop and switch to this workspace before committing or running operational changes.

## Antes de agir

Leia as regras aplicáveis em `guias-ia/` antes de executar a tarefa. Combine os temas envolvidos. Busque pelo título em arquivos longos.

- Para comandos e instalação, consulte [comandos](guias-ia/comandos.md). Para testes, [verificação](guias-ia/verificacao.md).
- Para bancos, lançamentos e fluxo de dados, consulte [arquitetura](guias-ia/arquitetura.md). Analytics usa SUPABASE_DB_URL. Operacional usa SUPABASE_USERS_URL. Hotmart e TMB são somente leitura salvo autorização explícita.
- Para painel, login e usuários, leia [frontend](guias-ia/frontend.md). Preserve papéis e isolamento por produto.
- Para importações e scheduler, leia [ETL](guias-ia/etl.md). Para integrações, credenciais e Drive, leia [APIs](guias-ia/apis.md).
- Para análises, UTMs, nomenclatura e atribuição, leia [atribuição](guias-ia/atribuicao.md). Preserve ADXXX e diferencie conversões da plataforma de vendas confirmadas.
- Para mídia, verba ou campanhas, leia também [ads](guias-ia/ads.md) e C:/dev/brabo-brain/AGENTS.md antes de agir. Confirme conta, produto, lançamento, tipo e escopo antes de alterações. Novos anúncios pausados por padrão. Verifique por ID. Para dados recentes consulte as plataformas primeiro. Confira todas as contas e campanhas ativas e pausadas antes de calcular verba.
- Para migração de memória, leia [memória](guias-ia/memoria.md).

## Documentation (`docs/`)

Comece pelo mapa com `rg -i -m 8 "termo" docs/README.md`. Consulte só as seções relevantes. Antes de documentar ou concluir uma mudança, siga [as regras de registro](guias-ia/documentacao.md), inclusive a tabela “Registering a conversation”. Registre no mesmo turno. Após editar docs/, rode `python scripts/check_docs.py --atualizar-mapa` e resolva erros. Para docs/performance e docs/marketing siga também o AGENTS.md do Brabo Brain.
