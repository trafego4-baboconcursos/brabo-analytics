## Documentation (`docs/`)

`docs/` is an Obsidian vault. It is the project's long-term memory: **a conversation that
changed something and was not written here did not happen.**

### How to find something — do NOT read the whole vault

1. Search `docs/README.md` first with `rg -i -m 8 "termo" docs/README.md`. Its **Mapa de roteamento** is a generated `question -> file`
   table. Open only what it points at.
2. Still unsure? Read just the frontmatter of candidates (`head -14`), never whole files:
   ```bash
   head -14 docs/**/*.md          # titulo / area / status / atualizado / responde
   grep -rl "responde" docs/ | xargs grep -l "palavra-chave"
   ```
3. Follow `relacionados:` to hop between docs instead of scanning directories.
4. **Never read a launch diary whole.** `MUDANCAS_PES-SET-26.md` alone is 240 KB / 130 items.
   Each doc over 30 KB carries a generated `<!-- SUMARIO -->` callout listing every item.
   Read the summary (~10% of the file), then pull only the section you need:
   ```bash
   grep -n "^### 47\." docs/performance/lancamentos/PES-SET-26/MUDANCAS_PES-SET-26.md
   sed -n '1688,1710p'  docs/performance/lancamentos/PES-SET-26/MUDANCAS_PES-SET-26.md
   ```
   To append a new item, read the last section for the numbering — not the whole file.
5. **Launches with a `diario/` folder (from PI-NOV-26 on, since 2026-11-10): one diary per stage.**
   - `MUDANCAS_<LAUNCH>.md` becomes an **index** and gets no entries.
   - Entries go at the **end** of `diario/DIARIO_<LAUNCH>_<0-PLANEJAMENTO|1-PRE-QUALI|2-CAPTACAO|3-REMARKETING|4-CARRINHO|9-GERAL>.md`.
   - Which stage: the one in the name of the campaign you touched. With no campaign, the stage on air that day.
     CPA/tCPA/lead while pre-quali and captação overlap counts as captação (`PQ-1`). Daily budget or anything
     cross-stage goes to `9-GERAL`.
   - Header: `### (DD/MM/AA HHhMM) <title> — autor: <Name>`, with no number. The author is the **person who
     acted**: Murilo pausing by hand is `autor: Murilo`.
   - Never edit the top or old entries. Several people append at once, and `merge=union` only works for appends.
   - Full rules: `C:/dev/brabo-brain/AGENTS.md`. Closed launches keep the old single `MUDANCAS_` format.

Reading three whole docs to answer one question means the routing failed — fix the
`responde:` keys of the doc that should have matched.

### Frontmatter contract (every `.md` in `docs/` has it)

```yaml
---
titulo: "..."                  # H1 of the doc
area: sistema|negocio|operacao|performance|lancamento|projeto|analise|historico|indice
status: vigente|pendente|arquivado
atualizado: YYYY-MM-DD         # bump on every edit
responde:                      # routing keys: questions this doc answers
  - "..."
relacionados:                  # optional, "[[WIKILINK]]" entries
  - "[[OUTRO_DOC]]"
---
```

A new doc without frontmatter, or not linked from an index, **fails validation**.

### Structure
```
docs/
  README.md                    <- vault home: routing map + where-to-write table
  sistema/                     <- ARQUITETURA, METODOLOGIA_EXTRACAO_DADOS, DESIGN_SYSTEM
  negocio/                     <- BRABO_ANALYTICS_APRESENTACAO_EXEC, BRIEFING_BRABO
  operacao/                    <- CHECKLIST_DEPLOY_SEGURANCA, RESTAURAR_MAQUINA_NOVA
  performance/                 <- ad-ops; index in INDICE_PERFORMANCE.md
    lancamentos/[LAUNCH]/      <- MUDANCAS_[LAUNCH].md + one-offs for that launch
    playbooks/                 <- reusable methods
    perpetuo/                  <- always-on campaigns, outside any launch
                                  (there is no separate analises/ folder: every analysis
                                   lives with the launch it is about, or in playbooks/)
  projetos/                    <- agreed but NOT yet implemented; index INDICE_PROJETOS.md
  historico/                   <- archived; index INDICE_HISTORICO.md
    codigo-legado/             <- retired code
```

### `docs/performance` and `docs/marketing` live in `brabo-brain` (since 2026-11-10)
Both are **Windows junctions** to `C:\dev\brabo-brain\performance` and `\marketing`, a separate **private**
repo (`trafego4-baboconcursos/brabo-brain`) shared by the whole marketing + operational team. Paths in
scripts, memory and wikilinks are unchanged, and this repo's git never sees them (`docs/*` is ignored).
- Recording there means a commit **in brabo-brain**. Use forward slashes, because Git Bash eats the backslashes.
  Stage only your own files, never `add -A`, since other sessions share the clone:
  ```bash
  git -C C:/dev/brabo-brain add <your files> && git -C C:/dev/brabo-brain commit -m "..."
  git -C C:/dev/brabo-brain pull --rebase --autostash && git -C C:/dev/brabo-brain push
  ```
  - If the rebase conflicts: `git -C C:/dev/brabo-brain rebase --abort`, then tell the user. Never leave the
    clone mid-rebase.
  - `performance/` goes straight to `main`.
  - `marketing/` (the shared KPI ruler, which overrides local definitions) goes through a **worktree**
    (`git worktree add C:/dev/brabo-brain-pr/<x> -b marketing/<x> origin/main`), then `gh pr create`, then
    approval by Michel, Julia or Murilo.
  - The AI never approves or merges a PR.
- Rules for any AI in that repo: `C:/dev/brabo-brain/AGENTS.md`. Diary entries carry **author and time**.
- **Keep the brabo-brain clone on `main`, and never switch branches in it.** The junction shows whatever
  branch is checked out there.
- `gh` lives at `C:\Program Files\GitHub CLI\gh.exe`. Fresh shells may not have it on PATH yet.
- On a new machine: clone brabo-brain to `C:\dev\brabo-brain`, then `mklink /J docs\performance ...` and
  `mklink /J docs\marketing ...` (see `RESTAURAR_MAQUINA_NOVA.md`).

### Registering a conversation — where the outcome goes

Do this **in the same turn** as the change, not "later". Each row is a trigger:

| what happened in the conversation | write it to |
|---|---|
| ad-ops action or analysis for a launch (via API **or** done by hand in the platform) | `performance/lancamentos/[LAUNCH]/diario/DIARIO_[LAUNCH]_<ETAPA>.md` (new entry at the end, with author) when the launch has `diario/`; otherwise `MUDANCAS_[LAUNCH].md` — new dated item. Then commit in brabo-brain |
| a method that will repeat on other launches | `performance/playbooks/` (new doc or update existing) |
| a decision covered by a rule | cite the rule ID (`ORC-2`, `META-3`…) from `REGRAS_DECISAO.md` in the item |
| a rule proved wrong, or a new rule emerged | fix/add it in `performance/playbooks/REGRAS_DECISAO.md` with the incident that taught it |
| a launch closed (carrinho fechou) | run `performance/playbooks/FECHAMENTO_LANCAMENTO.md` — measure actions with `scripts/efeito_acao.py`, then write the `## Fechamento — aprendizado` section |
| system behaviour changed (code, data flow, a fixed bug) | `sistema/ARQUITETURA.md` + bump the date in `negocio/BRABO_ANALYTICS_APRESENTACAO_EXEC.md` |
| how a metric is extracted/attributed changed | `sistema/METODOLOGIA_EXTRACAO_DADOS.md` |
| something agreed but not built yet | new doc in `projetos/` + a row in `INDICE_PROJETOS.md` |
| a `projetos/` item shipped | move the doc to `historico/`, drop its row from `INDICE_PROJETOS.md`, and document the result where the table above says |
| decision/investigation that changes nothing yet | the `MUDANCAS_` of the launch it concerns, else a dated doc in `historico/` |

Analyses count, not just actions: if the user asked for an analysis, it becomes an item in the
launch's `MUDANCAS_` — a chat answer alone is not a record.

### Rules
- Never create a new doc without checking whether an existing one should be updated instead.
- Edit in place. Never create a second file with a date in the name to "version" a doc.
- Filenames must be unique across the whole vault (`[[links]]` resolve by name, not path) and
  must not contain `[` or `]` — brackets break wikilink syntax. Keep the launch code in the
  filename even inside `lancamentos/[LAUNCH]/`.
- Every new doc: frontmatter + linked from the index of its area.
- Never archive an open plan in `historico/` — that is how the TikTok/CAPI plans got lost.
- `BRABO_ANALYTICS_APRESENTACAO_EXEC.md` must always reflect the current state of the system.
- Module-level `README.md` (`frontend/`, `config/launches/`) stay next to their code.
- After touching `docs/`, run:
  ```bash
  python scripts/check_docs.py --atualizar-mapa
  ```
  It validates frontmatter, unique names, wikilinks and reachability, and regenerates both the
  routing map and the `SUMARIO` of every doc over 30 KB. Treat a non-zero exit as a broken build.
