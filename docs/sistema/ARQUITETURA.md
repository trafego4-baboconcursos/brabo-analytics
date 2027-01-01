---
titulo: "Arquitetura do Brabo Analytics — 2026-11-03"
area: sistema
status: vigente
atualizado: 2026-12-30
responde:
  - "por que a miniatura do criativo abre um video do youtube no lugar do anuncio do meta"
  - "por que video que so roda no youtube aparece sem miniatura no analytics"
  - "como gerar token do ga4 com permissao de edicao"
  - "onde fica o monitor de boas-vindas no dia de abertura do carrinho"
  - "por que codigo_sck e codigo_src da hotmart estao vazios"
  - "como a pagina de matricula repassa src e sck para o checkout da hotmart"
  - "por que comprador nao recebeu o email de boas-vindas"
  - "por que comprador do carrinho nao aparece na pagina de boas-vindas"
  - "como agendar pausa de anuncio no etl"
  - "como o tiktok ads entra no banco"
  - "onde fica o token da api do tiktok"
  - "como o sistema funciona por dentro"
  - "onde fica o encurtador de links (substituto do bitly)"
  - "como o encurtador de links grava cliques e redireciona"
  - "por que o aviso do etl recomputa so parte do cache"
  - "onde fica a materializacao da pesquisa nova"
  - "por que o egress do banco operacional (comercial_project) era alto"
  - "onde fica o css e o js do dashboard"
  - "como pegar regressao visual no frontend"
  - "por que o navegador serve css velho depois do deploy"
  - "fluxo de dados"
  - "onde ficam os backups feitos antes de alterar o banco"
  - "responsabilidade de cada arquivo"
  - "onde fica o calendario e por que"
  - "cache, scheduler, seguranca"
  - "pagina acusa falha em Meta e Google mas o problema e outro"
  - "senha com # na url do banco"
  - "por que /vendas aparece sem dados"
  - "como a venda entra na pagina de campanhas de e-mail"
  - "por que clique de e-mail vinha inflado"
  - "salvei no wizard e nao apareceu no debriefing"
  - "por que a verba configurada demora pra aparecer"
  - "quais campos o wizard grava em launch_config"
  - "por que o previsto do WhatsApp aparece zerado"
  - "quando subir o SNAPSHOT_VERSION"
  - "de onde vem a pagina de afiliados"
  - "por que a pagina de afiliados aparece vazia"
  - "quais campos de afiliado a hotmart entrega"
  - "por que o debriefing quebrou depois de mexer no dbf"
  - "como regravar o baseline de caracterizacao sem perder o resto"
  - "por que read_launch_config e volatil no teste"
  - "por que o dia 1 hora a hora aparece zerado no comparativo"
  - "quem pode mudar a ordem padrao das secoes de uma pagina"
relacionados:
  - "[[METODOLOGIA_EXTRACAO_DADOS]]"
  - "[[DESIGN_SYSTEM]]"
---

# Arquitetura do Brabo Analytics — 2026-09-14

<!-- SUMARIO:INICIO -->

> [!abstract]- Sumario - 115 itens (gerado por `scripts/check_docs.py --atualizar-mapa`)
>
>
> **Ano global do sistema (2026-10-22)**
>
>
> **Período livre nas páginas com filtro de data (2026-10-23)**
>
>
> **Vigia do debriefing: snapshot de lançamento ativo velho (2026-10-23)**
>
>
> **Alerta de orçamento: lançamento em andamento sem etapas (2026-10-23)**
>
>
> **Alerta de orçamento no Google Chat (2026-12-29)**
>
>
> **Funil de respondentes do /pesquisas: 6 etapas, desenhado no Figma (2026-10-23)**
>
>
> **Aulas ao vivo do YouTube entram sozinhas no ETL (2026-10-23)**
>
>
> **Encurtador de links (menu "Links", 2026-10-29)**
>
>
> **Estrutura de Arquivos**
>
>
> **God Module Split (S1–S9 em 2026-07-01; encerrado em 2026-09-15)**
>
> - [[ARQUITETURA#S10 — fim do shim (2026-09-15)|S10 — fim do shim (2026-09-15)]]
>
> **Banco operacional fora do ar: a página culpa Meta e Google (2026-10-01)**
>
>
> **Operação de ads — `scripts/ads/` (2026-09-29)**
>
>
> **Engajamento de e-mail desce ao contato — e vira venda (2026-09-22)**
>
>
> **Nome de campanha congelado e etapa gravada na escrita (2026-09-21)**
>
> - [[ARQUITETURA#Perfil de classificação da Black (2026-09-21)|Perfil de classificação da Black (2026-09-21)]]
>
> **Snapshot de lançamento fechado nunca reaquece sozinho (2026-09-21)**
>
>
> **Fluxo de Dados**
>
>
> **Responsabilidades por Arquivo**
>
> - [[ARQUITETURA#`frontend/app.py` (~125 linhas)|`frontend/app.py` (~125 linhas)]]
> - [[ARQUITETURA#`frontend/auth.py`|`frontend/auth.py`]]
> - [[ARQUITETURA#`frontend/cache.py`|`frontend/cache.py`]]
> - [[ARQUITETURA#`frontend/services/fetch.py` (~348 linhas)|`frontend/services/fetch.py` (~348 linhas)]]
> - [[ARQUITETURA#`frontend/core.py` (~339 linhas)|`frontend/core.py` (~339 linhas)]]
> - [[ARQUITETURA#`frontend/services/debriefing.py` (~363 linhas)|`frontend/services/debriefing.py` (~363 linhas)]]
> - [[ARQUITETURA#`frontend/formatters.py`|`frontend/formatters.py`]]
> - [[ARQUITETURA#`frontend/services/attribution.py`|`frontend/services/attribution.py`]]
> - [[ARQUITETURA#`frontend/routes/*.py`|`frontend/routes/*.py`]]
>
> **Cache (frontend)**
>
>
> **ETL Scheduler**
>
>
> **Segurança**
>
>
> **Testes**
>
> - [[ARQUITETURA#1. Unitários — sem banco, rodam sempre|1. Unitários — sem banco, rodam sempre]]
> - [[ARQUITETURA#2. Fumaça (`-m smoke`) — precisa de banco|2. Fumaça (`-m smoke`) — precisa de banco]]
> - [[ARQUITETURA#3. Caracterização (`-m caracterizacao`) — precisa de banco|3. Caracterização (`-m caracterizacao`) — precisa de banco]]
> - [[ARQUITETURA#4. Visual (`-m visual`) — precisa de banco **e** do Chromium do Playwright|4. Visual (`-m visual`) — precisa de banco **e** do Chromium do Playwright]]
>
> **Python 3.14 no servidor e pandas travado (2026-11-26)**
>
>
> **Rodar os testes escrevia no banco de producao (2026-09-16)**
>
> - [[ARQUITETURA#Reincidiu no mesmo dia, com três servidores (2026-09-16)|Reincidiu no mesmo dia, com três servidores (2026-09-16)]]
> - [[ARQUITETURA#O escritor que não estava nesta máquina — a tabela virou monotônica (2026-09-16)|O escritor que não estava nesta máquina — a tabela virou monotônica (2026-09-16)]]
>
> **A rede congelou o bug que existia para pegar (2026-09-16)**
>
>
> **Os dois modos da rede de caracterização — e qual vale de fato (2026-09-16)**
>
>
> **A rede de caracterização precisou distinguir rede ruim de regressão (2026-09-16)**
>
>
> **S12 — sales.py dividido por plataforma (2026-09-15)**
>
>
> **S11 — attribution.py dividido por responsabilidade (2026-09-15)**
>
>
> **/debriefing em 500 — campo removido do contexto, mantido no template (2026-09-15/16)**
>
>
> **Ordem não determinística em listas ordenadas por contagem (2026-09-15)**
>
> - [[ARQUITETURA#O mesmo defeito em `read_hotmart_recompra`|O mesmo defeito em `read_hotmart_recompra`]]
> - [[ARQUITETURA#A regra|A regra]]
>
> **Bugs Corrigidos (2026-06-25)**
>
> - [[ARQUITETURA#`SyntaxError` no parâmetro array da query TMB|`SyntaxError` no parâmetro array da query TMB]]
> - Internal Server Error por falhas no banco de dados (sessão 2026-06-25 #2)
>
> **Bugs Corrigidos (2026-06-24)**
>
> - [[ARQUITETURA#`DatetimeFieldOverflow` no Hotmart e TMB|`DatetimeFieldOverflow` no Hotmart e TMB]]
>
> **Venda por versão de landing page — `ad_copy_textos` como ponte (2026-09-19)**
>
> - [[ARQUITETURA#Três coisas que a tabela deliberadamente NÃO faz|Três coisas que a tabela deliberadamente NÃO faz]]
> - [[ARQUITETURA#Limites conhecidos|Limites conhecidos]]
>
> **Legendas dos criativos — `ad_transcricoes` (2026-09-17)**
>
> - [[ARQUITETURA#O que a `hook_confiavel` protege|O que a `hook_confiavel` protege]]
> - [[ARQUITETURA#Vendas não entram na view|Vendas não entram na view]]
>
> **Desligamento do Typeform e sistema de pesquisa interno (2026-08-31)**
>
> - [[ARQUITETURA#/pesquisas sem venda mostrava só o total (2026-10-23)|/pesquisas sem venda mostrava só o total (2026-10-23)]]
>
> **Calendário de lançamentos — fonte das datas-padrão (2026-09-14)**
>
>
> **Calendário — linha do tempo editável (vis-timeline, 2026-09-16)**
>
>
> **Documentação como sistema (2026-09-14)**
>
>
> **Egress do Supabase — cruzamento de telefone dos grupos otimizado (2026-09-14)**
>
>
> **Egress do Supabase — os cruzamentos que baixavam a base inteira (2026-09-14)**
>
> - [[ARQUITETURA#O que foi feito, por ordem de impacto|O que foi feito, por ordem de impacto]]
> - [[ARQUITETURA#Como validar mudança de reader sem regressão|Como validar mudança de reader sem regressão]]
>
> **Histórico de lançamentos por lead — tags do Active Campaign (2026-09-14)**
>
>
> **Cadastrados em lançamentos anteriores — nova seção no /debriefing (2026-09-19)**
>
>
> **Atribuição por criativo — o sorteio do UTM e as vendas "sem veiculação" (2026-09-14)**
>
> - [[ARQUITETURA#O sorteio do UTM representante|O sorteio do UTM representante]]
> - [[ARQUITETURA#Pré-Qualificação aparecendo como "sem veiculação"|Pré-Qualificação aparecendo como "sem veiculação"]]
> - [[ARQUITETURA#O que sobra: renomeação de campanha/anúncio|O que sobra: renomeação de campanha/anúncio]]
>
> **Eventos de tráfego — a juncão entre o diário e a métrica (2026-09-14)**
>
> - [[ARQUITETURA#Como conferir se as correções de egress estão valendo|Como conferir se as correções de egress estão valendo]]
> - [[ARQUITETURA#Anotações no gráfico (`/verba`)|Anotações no gráfico (`/verba`)]]
> - [[ARQUITETURA#Contexto medido por evento|Contexto medido por evento]]
>
> **Dados das aulas no YouTube — duas fontes, uma tabela (2026-09-15)**
>
> - [[ARQUITETURA#Página `/aulas-ao-vivo`|Página `/aulas-ao-vivo`]]
>
> **Código de anúncio e imagem de criativo (15/09/26)**
>
> - [[ARQUITETURA#Convenção de nome por lançamento|Convenção de nome por lançamento]]
> - [[ARQUITETURA#De onde vem a imagem do criativo|De onde vem a imagem do criativo]]
>
> **Egress — contagens de e-mail que desciam como lista (2026-09-15)**
>
> - [[ARQUITETURA#Pendência: `read_typeform` do PI-AGO-26 falha ~50% das vezes|Pendência: `read_typeform` do PI-AGO-26 falha ~50% das vezes]]
>
> **Saúde do Lançamento — nota 0-100 no Debriefing (2026-09-15/16)**
>
> - [[ARQUITETURA#A trava por ROAS (16/09/26) — nota é uma coisa, rótulo é outra|A trava por ROAS (16/09/26) — nota é uma coisa, rótulo é outra]]
>
> **Wizard de Configurações — o que era gravado, e o que a página via (2026-09-16)**
>
> - [[ARQUITETURA#1. `/debriefing` não lê `launch_config` — lê o snapshot|1. `/debriefing` não lê `launch_config` — lê o snapshot]]
> - [[ARQUITETURA#2. O save era overwrite da linha inteira, não patch|2. O save era overwrite da linha inteira, não patch]]
> - [[ARQUITETURA#3. Número inválido virava `NULL` em silêncio|3. Número inválido virava `NULL` em silêncio]]
> - [[ARQUITETURA#4. Escrita de config sem checagem de papel|4. Escrita de config sem checagem de papel]]
> - [[ARQUITETURA#5. A etapa "WhatsApp" não existia no wizard|5. A etapa "WhatsApp" não existia no wizard]]
>
> **Preview de landing page via thum.io (2026-09-16)**
>
>
> **`SNAPSHOT_VERSION`: por que virou teste (2026-09-16)**
>
> - [[ARQUITETURA#O teste que cobra|O teste que cobra]]
> - [[ARQUITETURA#O outro lado: campo que ninguém produz|O outro lado: campo que ninguém produz]]
> - [[ARQUITETURA#Previsto e realizado tinham que somar as mesmas coisas (2026-09-16)|Previsto e realizado tinham que somar as mesmas coisas (2026-09-16)]]
> - [[ARQUITETURA#Resumo do que protege o quê|Resumo do que protege o quê]]
>
> **Mobile: scroll horizontal em vez de esconder colunas (2026-09-16)**
>
>
> **Accordion: título em 2 linhas, ícone maior — mudança única, ~30 páginas (2026-09-16)**
>
>
> **Título sem "Captação/Pré-Quali/Meta/Google/YouTube/TikTok" no texto — vira badge (2026-09-16)**
>
>
> **plat_badge() migrou pra fora do Debriefing + extensão pra 11 páginas (2026-09-16/17)**
>
>
> **Bug corrigido: etapa "Replay" do Meta sempre caía em "Outros" (2026-09-16)**
>
>
> **"Vendas Hora a Hora" do dia 1 zerava sem product_ids no launch_config (2026-09-17)**
>
> - [[ARQUITETURA#Segundo caso, no dia da abertura: TMB entra sem `lancamento_id`|Segundo caso, no dia da abertura: TMB entra sem `lancamento_id`]]
> - [[ARQUITETURA#O Hotmart guarda a data como epoch em milissegundos|O Hotmart guarda a data como epoch em milissegundos]]
> - [[ARQUITETURA#O cache da página é de 60 min — no dia da abertura isso aparece|O cache da página é de 60 min — no dia da abertura isso aparece]]
> - [[ARQUITETURA#O aquecimento gravava numa chave que a rota nunca lia|O aquecimento gravava numa chave que a rota nunca lia]]
>
> **Card "O Paradoxo" do /comparativo — ordem e gasto por plataforma (2026-09-17)**
>
>
> **Método de pagamento vinha em dois idiomas e virava dois cards (2026-09-17)**
>
> - [[ARQUITETURA#À vista x parcelado por método (2026-09-17)|À vista x parcelado por método (2026-09-17)]]
> - [[ARQUITETURA#As duas seções de pagamento viraram uma (2026-09-17)|As duas seções de pagamento viraram uma (2026-09-17)]]
> - [[ARQUITETURA#Pendência: o painel soma 30 vendas a mais que o próprio cabeçalho|Pendência: o painel soma 30 vendas a mais que o próprio cabeçalho]]
>
> **Página de Afiliados — `/afiliados` (2026-09-18)**
>
> - [[ARQUITETURA#Só Hotmart|Só Hotmart]]
> - [[ARQUITETURA#A casa fica de fora — e por quê|A casa fica de fora — e por quê]]
> - [[ARQUITETURA#Janela do carrinho e o aviso de "fora da janela"|Janela do carrinho e o aviso de "fora da janela"]]
> - [[ARQUITETURA#Perpétuo|Perpétuo]]
> - [[ARQUITETURA#Histórico de UTM por lançamento (`lead_utm_lancamento`)|Histórico de UTM por lançamento (`lead_utm_lancamento`)]]
> - [[ARQUITETURA#Aluno × não aluno nos grupos (`frontend/db_readers/whatsapp_alunos.py`, 08/10/26)|Aluno × não aluno nos grupos (`frontend/db_readers/whatsapp_alunos.py`, 08/10/26)]]
> - [[ARQUITETURA#Alerta de orçamento na Black (`etl/budget_alert.py`, 08/10/26)|Alerta de orçamento na Black (`etl/budget_alert.py`, 08/10/26)]]
> - [[ARQUITETURA#Vigia do ETL (`frontend/services/vigia_etl.py`)|Vigia do ETL (`frontend/services/vigia_etl.py`)]]
> - [[ARQUITETURA#`/whatsapp` na Black: dois blocos, Vitalícia e Base Forte (10/10/26)|`/whatsapp` na Black: dois blocos, Vitalícia e Base Forte (10/10/26)]]
> - [[ARQUITETURA#As páginas passaram a ler o ESTADO, não a `leads` (08/10/26)|As páginas passaram a ler o ESTADO, não a `leads` (08/10/26)]]
> - [[ARQUITETURA#Trigger do histórico de UTM (`etl/historico_utm_trigger.py`) — INSTALADO em 08/10/26|Trigger do histórico de UTM (`etl/historico_utm_trigger.py`) — INSTALADO em 08/10/26]]
> - [[ARQUITETURA#Trava da atribuição (`atribuicao_congelada`)|Trava da atribuição (`atribuicao_congelada`)]]
> - [[ARQUITETURA#Lista de cadastrados do lançamento (Meta + Google, job diário)|Lista de cadastrados do lançamento (Meta + Google, job diário)]]
> - [[ARQUITETURA#Apelidos de armazenamento (`APELIDOS_ARMAZENAMENTO`)|Apelidos de armazenamento (`APELIDOS_ARMAZENAMENTO`)]]
>
> **"Conversões" da landing page contavam disparo de evento, não pessoa (2026-09-18)**
>
>
> **Egress — o backup do Typeform materializado (2026-09-18)**
>
> - [[ARQUITETURA#O que foi feito|O que foi feito]]
> - [[ARQUITETURA#Duas armadilhas na conversão|Duas armadilhas na conversão]]
> - [[ARQUITETURA#Efeito colateral corrigido: top de estados desempatado|Efeito colateral corrigido: top de estados desempatado]]
>
> **Print da landing page: captura própria no lugar do thum.io (2026-09-18)**
>
>
> **Landing pages do PBB nunca apareceram na tabela — o nome da LP não tem o "P" (2026-09-18)**
>
> - [[ARQUITETURA#Print: recortar na largura do viewport, não na do documento|Print: recortar na largura do viewport, não na do documento]]
> - [[ARQUITETURA#Segunda rodada: não precisamos dos valores, só do e-mail (2026-09-18)|Segunda rodada: não precisamos dos valores, só do e-mail (2026-09-18)]]
> - [[ARQUITETURA#O passo que faltava: CLUSTER|O passo que faltava: CLUSTER]]
> - [[ARQUITETURA#Armadilha que eu mesmo criei e corrigi|Armadilha que eu mesmo criei e corrigi]]
>
> **ETL — cadência por natureza do dado (2026-09-18)**
>
> - [[ARQUITETURA#Por que não uniformemente de hora em hora|Por que não uniformemente de hora em hora]]
> - [[ARQUITETURA#Dois cuidados que o desenho embute|Dois cuidados que o desenho embute]]
> - [[ARQUITETURA#Rede de testes contra os dois apagões de setembro|Rede de testes contra os dois apagões de setembro]]
>
> **"Form performance" do Typeform (Starts/Submissions/Completion rate/Tempo) no debriefing (2026-09-17)**
>
>
> **Conta do Meta fora do ETL, e as armadilhas do backfill (2026-09-18)**
>
> - [[ARQUITETURA#Quatro armadilhas do backfill longo|Quatro armadilhas do backfill longo]]
>
> **CSS e JS saíram do `base.html` para `/static` (2026-09-21)**
>
>
> **Visualização salva "perdia" seções em outro lançamento (2026-09-21)**
>
> - [[ARQUITETURA#Datas de cadastro dos leads — resolvido (2026-09-21)|Datas de cadastro dos leads — resolvido (2026-09-21)]]
>
> **/pesquisas entra no acordeão padrão (2026-09-22)**
>
>
> **/google-audiences e /meta-audiences entram no acordeão padrão (2026-09-22)**
>
>
> **/leads: "compradores sem CRM" era falso, e a página ganhou anúncio (2026-09-22)**
>
>
> **O upsert de `leads` apagava coluna que o ETL não conhece (2026-09-22)**
>
>
> **Integracao YouTube Analytics API e Multi-Token por Canal (2026-09-22)**
>
> - [[ARQUITETURA#Mudan?as Implementadas|Mudan?as Implementadas]]
> - [[ARQUITETURA#Verificação do acesso (2026-09-22)|Verificação do acesso (2026-09-22)]]
> - [[ARQUITETURA#Duas armadilhas encontradas no roteamento de token|Duas armadilhas encontradas no roteamento de token]]
>
> **Egress — refresh seletivo pós-ETL, vendas sem `SELECT *`, pesquisa nova materializada (2026-09-30)**
>
> - [[ARQUITETURA#1. O aviso do ETL recomputava tudo, a cada 30 min|1. O aviso do ETL recomputava tudo, a cada 30 min]]
> - [[ARQUITETURA#2. Vendas: `SELECT *` de 66 colunas e histórico inteiro por chamada|2. Vendas: `SELECT *` de 66 colunas e histórico inteiro por chamada]]
> - [[ARQUITETURA#3. Pesquisa nova materializada|3. Pesquisa nova materializada]]
> - [[ARQUITETURA#Como conferir se valeu|Como conferir se valeu]]
> - [[ARQUITETURA#Vendas da Black no dashboard (10/10/26)|Vendas da Black no dashboard (10/10/26)]]
>
> **Auditoria das LPs dos anúncios + GTM/PageSpeed (2026-10-10)**
>
> - [[ARQUITETURA#Carregamento da página em /meta + LP por anúncio (2026-10-10)|Carregamento da página em /meta + LP por anúncio (2026-10-10)]]
> - [[ARQUITETURA#Página /landing-pages + lista oficial + auditoria agendada (2026-10-11)|Página /landing-pages + lista oficial + auditoria agendada (2026-10-11)]]
> - [[ARQUITETURA#Criativos da Black por expert e Validado × Novo (11/10/26)|Criativos da Black por expert e Validado × Novo (11/10/26)]]
> - [[ARQUITETURA#Menu e Captação por trilha na Black (11/10/26)|Menu e Captação por trilha na Black (11/10/26)]]
> - [[ARQUITETURA#Snapshot do debriefing com carrinho aberto (15/10/26)|Snapshot do debriefing com carrinho aberto (15/10/26)]]
> - [[ARQUITETURA#Páginas de venda com carrinho aberto: cache de 5 min (15/10/26)|Páginas de venda com carrinho aberto: cache de 5 min (15/10/26)]]
> - [[ARQUITETURA#Google Ads API v22 → v23 (20/10/26)|Google Ads API v22 → v23 (20/10/26)]]
> - [[ARQUITETURA#Deploy automático no push do `main` (21/10/26)|Deploy automático no push do `main` (21/10/26)]]
> - [[ARQUITETURA#Vendas por anúncio na Black (27/10/26)|Vendas por anúncio na Black (27/10/26)]]
>
> **Grupos de WhatsApp — modelo novo por eventos (27/10/26)**
>
>
> **Faxina da raiz do repositório e `outputs/` separado (2026-10-28)**
>
>
> **Distribuição: vence o expert que aparece primeiro no nome (2026-10-28)**
>
> - [[ARQUITETURA#Card "% com anúncio identificado" da Captação e o cache que deixava o número velho (2026-10-29)|Card "% com anúncio identificado" da Captação e o cache que deixava o número velho (2026-10-29)]]
> - [[ARQUITETURA#WhatsApp por etapa na Captação + comparativo antes da captação (2026-10-29)|WhatsApp por etapa na Captação + comparativo antes da captação (2026-10-29)]]
> - [[ARQUITETURA#Criativo "rastreado por UTM" não herda mais o gasto de campanha com anúncios próprios (2026-10-29)|Criativo "rastreado por UTM" não herda mais o gasto de campanha com anúncios próprios (2026-10-29)]]
> - [[ARQUITETURA#Página `/publicos`: públicos em uso por lançamento (2026-10-30)|Página `/publicos`: públicos em uso por lançamento (2026-10-30)]]
>
> **ETL do Active Campaign estourando o timeout: escrita em lote (2026-11-03)**
>
>
> **Verba diária das campanhas no scheduler (2026-11-04)**
>
>
> **Ações agendadas nos anúncios do Facebook (2026-11-05)**
>
>
> **Robô de CPA desejado do Google (2026-12-29)**
>
>
> **Comercial — motor de comissão, fase 1 (2026-11-06)**
>
>
> **Comercial — leitura da Hotmart pelo índice de data (2026-11-10)**
>
>
> **Comercial — tela Desempenho, atendente IA e ranking sem números alheios (2026-11-10)**
>
>
> **Comercial — busca alternativa do valor-base (2026-11-09)**
>
>
> **Comercial — fase 2 (2026-11-06)**
>
>
> **Tabelas de anúncios — consulta de histórico, transação das cargas e schema (2026-11-09)**
>
>
> **`/verba` no layout da planilha "Verba Diária" (2026-11-10)**
>
>
> **Debriefing: forma de pagamento com valor recebido × projetado (2026-11-11)**
>
>
> **Debriefing: seção "Métricas do lançamento" (2026-11-11)**
>
>
> **Oferta avulsa de outro produto contando num lançamento (2026-11-12)**
>
>
> **Página /resumo — painel de vendas numa tela só (2026-11-12)**
>
>
> **Tela de loading: 100 frases e retrato do autor (2026-11-12)**
>
>
> **Scheduler: deploy não deixa mais rodada pendurada (2026-11-12)**
>
> - [[ARQUITETURA#Debriefing: Matrículas contam só alunos novos (12/11/26)|Debriefing: Matrículas contam só alunos novos (12/11/26)]]
> - [[ARQUITETURA#Debriefing: Vendas por Dia também conta só alunos novos (12/11/26)|Debriefing: Vendas por Dia também conta só alunos novos (12/11/26)]]
> - [[ARQUITETURA#Insights: tudo em seções, barra de controles no topo (12/11/26)|Insights: tudo em seções, barra de controles no topo (12/11/26)]]
> - [[ARQUITETURA#Verba: seções na ordem das etapas (12/11/26)|Verba: seções na ordem das etapas (12/11/26)]]
> - [[ARQUITETURA#Debriefing: chave nova no ctx precisa de fallback no template (13/11/26)|Debriefing: chave nova no ctx precisa de fallback no template (13/11/26)]]
> - [[ARQUITETURA#ETL GA4: uma propriedade fora do ar não derruba as outras (13/11/26)|ETL GA4: uma propriedade fora do ar não derruba as outras (13/11/26)]]
> - [[ARQUITETURA#Debriefing: vendas pela regra do Painel Lançamento (13/11/26)|Debriefing: vendas pela regra do Painel Lançamento (13/11/26)]]
>
> **TikTok Ads entra no ETL — `tiktok_ads_daily` (2026-11-13)**
>
> - [[ARQUITETURA#Debriefing: "Compradores pelo Dia que Entraram no Grupo" lê leads_grupos_eventos (16/11/26)|Debriefing: "Compradores pelo Dia que Entraram no Grupo" lê leads_grupos_eventos (16/11/26)]]
> - [[ARQUITETURA#Receita: lançamento × upsell nos cards, e /resumo alinhado às matrículas (16/11/26)|Receita: lançamento × upsell nos cards, e /resumo alinhado às matrículas (16/11/26)]]
> - [[ARQUITETURA#Aquecimento do debriefing: `perfil_pesquisa` estourava o statement_timeout (16/11/26)|Aquecimento do debriefing: `perfil_pesquisa` estourava o statement_timeout (16/11/26)]]
> - [[ARQUITETURA#Debriefing: bloco «Qualidade dos Leads — Score pela Pesquisa» (16/11/26)|Debriefing: bloco «Qualidade dos Leads — Score pela Pesquisa» (16/11/26)]]
>
> **Página /boas-vindas — compras × automação de boas-vindas no dia de abertura do carrinho (2026-11-16)**
>
>
> **Distribuição com Brabo Editora, miniaturas, quebra do perpétuo e ano no menu (2026-11-26)**
>
>
> **Reabertura de carrinho e vendas da conta Brabo Editora no lançamento (2026-11-30)**
>
>
> **Fator da TMB por mês no total da empresa (2026-12-01)**
>
>
> **Token do GA4 com escopo de edição — `GA4_EDIT_REFRESH_TOKEN` (2026-12-02)**
>
>
> **Compras e ROAS por criativo no /perpetuo (2026-12-03)**
>
>
> **Prefixo PBC — Projeto Bancário (Caixa + BB) é o mesmo produto do PBB (2026-12-15)**
>
> - [[ARQUITETURA#18/12/2026 — Driver PostgreSQL e comparação de mídia|18/12/2026 — Driver PostgreSQL e comparação de mídia]]
>
> **Comparação por dia da etapa (18/12/2026)**
>
>
> **Modal do criativo: mesmo código com peças diferentes no Meta e no Google (2026-12-23)**
>
>
> **Taxa de comparecimento dos grupos na Captação (2026-12-28)**
>
>
> **Imagem da pré-quali em anúncio da Captação — código ADxxx reaproveitado (2026-12-28)**
>

<!-- SUMARIO:FIM -->

Estado atual da arquitetura após as sessões de refatoração de 2026-06-23 e 2026-06-25, o God Module Split (S1–S9, 2026-07-02) e a remoção do shim `database_reader.py` (S10, 2026-09-15).

---

## Ano global do sistema (2026-10-22)

O ano de um lançamento é o sufixo do código (`src/anos.py`): PI-JAN-26 é de 2026 mesmo começando em nov/2025. O ano escolhido vale para todas as páginas: `?ano=` → cookie `brabo_ano` → ano corrente, resolvido em `_base_ctx` (`ano_sel`, `anos_disponiveis`). A rota `/ano?ano=AAAA&next=/caminho` grava o cookie. Calendário, /lancamentos e a lista de lançamentos do menu filtram por ele; o lançamento aberto aparece sempre. As metas anuais (Meta 38 mi, Super meta 40 mi, Meta desafio 44 mi em 2026) vêm de `src/constants.py::metas_faturamento_anual`. As metas vêm de `config/anos/<ano>.yaml` (ano novo = arquivo novo; `2027.yaml` já existe vazio). Cada cartão de lançamento avisa "Dados parciais" quando falta fonte no banco (Meta, Google/YouTube, Leads, Vendas). Diário: itens 315 a 317 do BV-26.

**Lançamento que atravessa a virada (2026-11-23).** O menu e o Calendário usam `src/anos.py::roda_no_ano`, que pega os lançamentos do ano e também os que rodam dentro dele, pela janela `data_inicio`–`data_fim` do `dim_lancamentos`. Assim, PI-JAN-27 (de 14/12/26) e PBB-JAN-27 (de 21/12/26) aparecem em 2026 e em 2027, e PI-JAN-26 (de nov/25) aparece em 2025. No menu, o ano do código entra na ordenação, então o de 2027 vem depois do de 2026 do mesmo produto. As somas por ano continuam no `do_ano`, que é pelo código: o resumo de /lancamentos, as metas e a comparação com o ano anterior. A comparação do cartão continua exigindo o mesmo produto e o mesmo mês, por isso o PBB-JAN-27 não tem par em 2026 (o BB de janeiro/26 foi o PBB-FEV-26).

## Período livre nas páginas com filtro de data (2026-10-23)

Perpétuo, Distribuição e Redes Sociais (detalhe do perfil) aceitam, além dos atalhos `?days=7|30|90`, um intervalo livre `?inicio=AAAA-MM-DD&fim=AAAA-MM-DD`. A regra fica em `src/periodo.py::resolver_periodo` (datas invertidas trocadas, fim limitado a hoje, teto de 366 dias, comparação com o período anterior de mesmo tamanho) e o componente é o macro `frontend/templates/_macros_periodo.html::seletor_periodo`. Atendimento ainda usa só os atalhos (1/7/15/30).

## Vigia do debriefing: snapshot de lançamento ativo velho (2026-10-23)

O aquecimento mantém o snapshot anterior quando um bloco falha (para a seção não sumir), mas isso escondia o problema: a BV-26 ficou 3 dias com número velho sem ninguém saber. Agora `refresh_debriefing_snapshot` registra o motivo em `debriefing_build.ULTIMA_FALHA` e o vigia (`vigia_etl.py`) avisa no Slack quando o snapshot de um lançamento que o aquecimento deveria manter quente passa de `SNAPSHOT_LIMITE_H` (3 h) sem renovar. A mensagem diz os blocos que falharam; `?ao_vivo=1` na URL do debriefing força o cálculo ao vivo.

## Alerta de orçamento: lançamento em andamento sem etapas (2026-10-23)

`etl/budget_alert.py` só acompanha lançamento com `launch_config.etapas`. Sem etapas ele pulava o lançamento em silêncio (PI-NOV-26 ficou de fora do Slack). Agora todo lançamento em andamento (janela do `dim_lancamentos` inclui hoje) sem etapas aparece na seção "Atenção" do relatório. Lançamento novo precisa de etapas provisionadas (ver `scripts/provisionar_etapas_pi_nov_26.py` como exemplo).

## Alerta de orçamento no Google Chat (2026-12-29)

O relatório das 8h15, 13h15 e 21h15 (`etl/budget_alert.py`) vai para o espaço "Orçamento" do Google Chat pelo webhook `GCHAT_WEBHOOK_URL`, que precisa existir no serviço `brabo-analytics-scheduler`. As variáveis `SLACK_*` só são usadas se o webhook estiver vazio. Mensagem acima de 30.000 bytes é dividida em partes, sempre em quebra de linha.

**Problema que motivou a mudança:** o último envio aceito foi em 10/12/26 às 8h16 (`budget_alert_state.last_sent`). O job continuou rodando e gravando estado, mas a `main` ainda enviava só para o Slack. A migração estava pronta desde 01/12/26 na branch `migracao/alerta-orcamento-google-chat`, sem ter sido juntada. Para saber se o alerta está saindo, confira `last_sent`, e não apenas se o scheduler está no ar.

**Etapa vencida (2027-01-01).** Campanha que passou da data final continua `ACTIVE`/`ENABLED` na plataforma até alguém pausar, e por isso PES-NOV-26 e PI-NOV-26 apareciam no relatório de janeiro. Agora, depois do `end_date`, a etapa só conta como ativa se gastou hoje ou ontem, então gasto fora do prazo ainda aparece. Em lançamento em andamento, ela sai com um aviso único de encerramento. Em lançamento encerrado (depois do carrinho e de todas as etapas), sai em silêncio. Testes em `tests/test_budget_alert_vencida.py`.

## Funil de respondentes do /pesquisas: 6 etapas, desenhado no Figma (2026-10-23)

O funil foi redesenhado pelo usuário no Figma (arquivo `nPp9UQvSncaBuVf0YQi9pl`, frame "proposta v2") e aplicado em `frontend/templates/pesquisas.html`: cartão da etapa | conversão | trapézio, linhas de altura fixa, cor por etapa (faixa do cartão = trapézio), "−N no caminho" e as taxas em pílulas. Etapas: **Abriram a pesquisa → Começaram a responder → Respostas enviadas → Respondentes únicos → Leads no CRM → Compradores**. As duas primeiras vêm de `TypeformSummary.tf_visualizacoes`/`tf_inicios`, preenchidos por `db_readers/typeform.py::_contar_aberturas` (regra em [[METODOLOGIA_EXTRACAO_DADOS]], seção 18). Etapa sem número mostra "—" com a etiqueta "sem dado neste formulário", e a conversão da seguinte compara com a última etapa que tem número ("vs abriram a pesquisa").

## Aulas ao vivo do YouTube entram sozinhas no ETL (2026-10-23)

A curva de simultâneos de uma live **sai da API depois que ela termina**: Analytics API com `dimensions=livestreamPosition`, `metrics=averageConcurrentViewers,peakConcurrentViewers`, um ponto por minuto. A seção de 15/09 abaixo dizia o contrário, e por isso a página dependia do CSV do Studio (o PES-SET-26 ficou vazio porque ninguém subiu o export). O que de fato não sai depois da live são o **chat** e as **reações**.

- **`etl_youtube_analytics.py --ativos`** é a fonte `youtube` do `run_all.py`, no ciclo lento (de hora em hora). Ela vale para lançamentos com prefixo de canal próprio (`TOKEN_VAR_MAP`: PI→Mateus, PES→Ivan, PBB→Felipe), do início das aulas até `carrinho_end_date`, e fora dessa janela não chama a API. As aulas são as lives do canal com início real (em horário de Brasília) dentro da janela das aulas, em ordem, menos as que têm "Dominando a Plataforma" ou "Mentoria" no título (lives para alunos). A janela vai de `evento_start_date` até **4 dias depois** de `evento_end_date`. Isso porque o padrão de 2025–26 é Aulas 1–4 de segunda a quinta, a 4ª no dia da abertura do carrinho, mais uma Aula 5 ("Como revisar…") na segunda seguinte, e a 5ª do PI-ABR-26 caiu fora do evento cadastrado no wizard. Sem evento no wizard, a janela vai de 6 dias antes até 4 dias depois de `abertura_oficial_carrinho` (ou `carrinho_start_date`). A lista de vídeos do wizard (`youtube_aulas`) ou do YAML, quando preenchida, tem prioridade. Antes do upsert, a linha `manual-aula-N` do CSV recebe o `video_id` real (`adotar_linhas_manuais`), e assim a aula não vira dois cartões e o chat e as reações do Studio ficam. Grava os totais em `youtube_aulas_stats` e a curva em `youtube_live_curva` (`simultaneos` = pico do minuto, `media_simult` = média), **sem tocar em `chat_msgs`/`reacoes`/`envolvimentos`**. O `peak_concurrent` vem do máximo da curva; um 0 da Data API, depois que a live acaba, não sobrescreve mais o pico gravado.
- **`etl/youtube_live_chat.py`** conta o chat enquanto a aula está no ar. Roda dentro do processo do `scheduler.py`, a cada minuto (job `youtube_chat_ao_vivo`), porque o estado (página do chat, contagem por minuto) precisa passar de um minuto para o outro. Na janela do evento, procura live no ar a cada 5 min. Achou uma, cria a linha da aula e lê `liveChat/messages` a cada minuto, contando mensagem de texto, Super Chat e Super Sticker por minuto da transmissão. Também grava a leitura instantânea de simultâneos, para a página acompanhar a live; a curva oficial do ETL a sobrescreve depois. Se o processo reinicia no meio da live, a contagem é retomada do banco e os minutos já gravados não são contados de novo. Cada falha alerta no webhook no máximo 1x/hora.
- **Credenciais no servidor:** `client_secrets.json` é gitignored. `_load_client_credentials` lê primeiro `YOUTUBE_CLIENT_ID`/`YOUTUBE_CLIENT_SECRET`, que são o app OAuth do YouTube, não o do Google Ads (com o do Ads o token devolve `unauthorized_client`). O serviço `brabo-analytics-scheduler` precisa dessas duas variáveis mais `YOUTUBE_REFRESH_TOKEN_PI`/`_PES`.
- **Estado dos tokens (23/10):** `_PI` (Mateus Andrade - O Brabo dos Concursos) e `_PES` (Ivan Neto - Brabo Concursos) funcionam. `YOUTUBE_REFRESH_TOKEN` (PBB, Felipe) está revogado (`invalid_grant`), e o PBB falha alto até alguém refazer `get_youtube_token.py`. Lançamento sem `evento_start_date` no wizard é avisado no log e fica de fora; era o caso do PI-NOV-26 em 23/10.
- **Carga dos lançamentos passados (23/10):** 14 lançamentos PI/PES, de PI-JAN-25 a PES-SET-26, todos com curva. São 5 aulas cada, exceto o PI-JUL-25, que tem 4 (são as lives que existem no canal). Pico da Aula 1: PI 15,9–33,0 mil (máximo no PI-JAN-26), PES 4,7–7,3 mil. O PI-AGO-26 manteve chat e reações do CSV. Os outros ficam sem chat, porque as lives já tinham acabado. **PBB ficou de fora** (token do Felipe revogado), e o `youtube_aulas_stats` do PBB-JUN/AGO-26 continua sem curva.

Testes: `tests/test_youtube_aulas_ao_vivo.py` (janela, numeração das aulas, chat por minuto e retomada).

## Encurtador de links (menu "Links", 2026-10-29)

Substitui o Bitly. Página **Links → Encurtador** (`/links`) e estatísticas por link (`/links/{id}`), dentro do painel, com o login e os papéis daqui: `admin`, `analista` e `trafego` criam/editam; `leitura` só vê; `comercial` não entra.

São duas partes, com as mesmas tabelas (schema `encurtador` do banco comercial, `SUPABASE_USERS_URL`: `links`, `cliques`):

- **Aqui no Analytics**: criar, editar, arquivar, QR Code, CSV de cliques e estatísticas. Código: `frontend/routes/links.py` (páginas + `/api/links`), `frontend/db_readers/links.py` (SQL), `frontend/services/links.py` (validação, UTMs, categorias), templates `links.html`, `link_detalhe.html`, `_macros_links.html`, `static/css/links.css` e `static/js/links.js` (tudo debaixo de `.bl`).
- **App Brabo Links** (repo `trafego2-create/brabo-links`, EasyPanel novo, projeto `automacoes`): só o redirecionamento público `<domínio curto>/<nome>` e o registro do clique. É ele que cria as tabelas na subida. Mantém os links em cache e puxa a cada 10 s os que mudaram (`atualizado_em`), então editar ou arquivar aqui vale lá em até 10 s; link novo vale na hora (cache vazio pro nome → busca no banco). O redirecionamento ficou num app à parte de propósito: um link mandado pra milhares de alunos não pode cair junto com o deploy ou um pico deste painel.

`BRABO_LINKS_URL` = endereço público dos links curtos (sem barra no fim), usado pra montar o link copiado, o QR e a checagem de "destino não pode ser outro link curto". Sem ela, usa `https://links.braboconcursos.com.br` (registro A no Cloudflare apontando pro EasyPanel novo, sem proxy). Os endereços anteriores (`links.qacfzn.easypanel.host` e `automacoes-brabo-links.qacfzn.easypanel.host`) continuam respondendo.

Cliques de robô (pré-visualização de WhatsApp, Instagram, Facebook…) são gravados com `bot=true` e ficam fora de todas as contas. UTMs fixas do link (padrão do Active Campaign) vão grudadas no destino; UTM que vier no clique vence a fixa. `?ref=` ou `?lead=` no link curto identificam a pessoa.

## Estrutura de Arquivos

```
workspace-mmm/
├── frontend/
│   ├── app.py                  ← Ponto de entrada FastAPI (~125 linhas)
│   ├── core.py                 ← Estado compartilhado: cache de launches, _base_ctx, _compute_launch_defaults (~339 linhas)
│   ├── auth.py                 ← Auth HMAC, sessão, rate limiting, ROUTE_PERMISSIONS
│   ├── cache.py                ← Cache TTL em memória (_get_cached, _set_cached, _invalidate)
│   ├── utils.py                ← Helpers compartilhados (_norm_text, _extract_launch_code, _safe_date, etc.)
│   ├── models.py               ← Dataclasses de retorno (VendasSummary, MetaSummary, LeadsSummary, etc.)
│   ├── db.py                   ← Engines SQLAlchemy (_get_engine, _get_users_engine, _READONLY_TABLES)
│   ├── ad_accounts.py          ← Descoberta das contas de anúncio por API + listas KNOWN_* de fallback
│   ├── formatters.py           ← fmt_brl, fmt_num, fmt_pct (filtros Jinja2)
│   ├── services/
│   │   ├── __init__.py
│   │   ├── attribution.py      ← _sales_attribution (casa venda↔lead e decide anúncio/campanha/etapa)
│   │   ├── classificadores.py  ← puros, sobre UTM: _classify_campaign, _extract_ad_code, _utm_score, _inc_sales
│   │   ├── criativos.py        ← _creative_overview, _creative_insights (ranking de ADxxx, Validados × Novos)
│   │   ├── fetch.py            ← _launch_cfg, leitores com cache (_meta, _google, etc.), _fetch_all_data, _fetch_prev_for_debriefing
│   │   └── debriefing.py       ← _CLIMA_ORDER, _build_clima_breakdown, _attach_clima_*, _build_leads_detail_table, _build_rmkt_adsets, _compute_debriefing_ctx
│   ├── calendar_parser.py      ← Parser do HTML de calendário
│   ├── readers/                ← Módulos de domínio com implementações reais
│   │   ├── __init__.py
│   │   ├── launches.py         ← discover_launches, get_launch, read_launch_config, save_launch_config, get_etl_status
│   │   ├── ads_meta.py         ← read_meta, get_historico_ad_codes
│   │   ├── ads_google.py       ← read_google, read_daily_breakdown, _classify_google_type
│   │   ├── typeform.py         ← read_typeform, _resolve_typeform_ids, _build_typeform_comparison
│   │   ├── leads.py            ← read_leads, read_ac_leads_for_attribution, read_ac_campaigns
│   │   ├── sales.py            ← read_vendas, read_hotmart_details, read_tmb_details, read_vendas_consolidado
│   │   ├── section_views.py    ← list/save/rename/delete_section_view, set_section_view_padrao (painel "Seções")
│   │   └── users.py            ← get_user_by_email, create_user, create_invite, bootstrap_admin, etc.
│   ├── routes/                 ← Routers FastAPI por domínio
│   │   ├── __init__.py
│   │   ├── auth.py             ← /login, /logout, /invite
│   │   ├── analytics.py        ← /, /funil, /insights, /calendario, /comparativo, /comparativo-v1-v2
│   │   ├── media.py            ← /meta, /google, /criativos, /meta-audiences, /google-audiences
│   │   ├── leads.py            ← /leads, /typeform, /crm-campanhas
│   │   ├── vendas.py           ← /vendas, /hotmart, /tmb
│   │   ├── settings_router.py  ← /settings
│   │   └── api.py              ← /api/*, /health, /debug-path, redirects legados
│   └── templates/              ← Templates Jinja2 (um por página)
├── etl/
│   ├── scheduler.py            ← APScheduler (substitui while/sleep)
│   ├── run_all.py              ← Orquestrador ETL
│   ├── etl_meta_ads.py
│   ├── etl_google_ads.py
│   ├── etl_active_campaign.py
│   ├── etl_typeform.py
│   ├── http_retry.py           ← http_get/http_post com retry via tenacity
│   ├── validation.py           ← validate_dataframe() pré-upsert
│   ├── db.py                   ← Engine SQLAlchemy para o ETL
│   └── schema.sql              ← Schema completo + views Supabase
├── src/
│   ├── logger.py               ← get_logger() com RotatingFileHandler
│   ├── readers/
│   │   └── launch_discovery.py ← Descobre pastas [CÓDIGO] em analises/
│   ├── ingest/
│   │   └── csv_utils.py        ← Utilitários de leitura de CSV
│   └── reports/, transforms/   ← Geradores de relatório e transforms
├── tests/
│   ├── conftest.py
│   ├── test_core.py            ← 61 testes: formatadores, classificação, atribuição, launches
│   ├── test_csv_utils.py       ← Testes de detecção de delimitador e encoding
│   ├── test_etl_validation.py  ← Testes de validate_dataframe()
│   └── test_launch_discovery.py← Testes de regex e PRODUCT_BY_PREFIX
└── analises/
    └── [PBB-ABR-26]/           ← Pastas de lançamento com CSVs por fonte
```

---

## God Module Split (S1–S9 em 2026-07-01; encerrado em 2026-09-15)

O `database_reader.py` original tinha **4.180 linhas e 74 funções** em um único arquivo. O split incremental preservou 100% de compatibilidade porque `database_reader.py` seguiu re-exportando tudo — nenhum caller (especialmente `core.py`) precisou mudar durante as sessões S1–S9. Em S10 o shim foi removido e os callers passaram a importar de `frontend.db_readers`.

| Sessão | O que foi extraído | Resultado |
|--------|--------------------|-----------|
| **S1** | `frontend/models.py` — todos os dataclasses de retorno | Tipos isolados, importáveis sem carregar DB |
| **S1** | `frontend/db.py` — engines SQLAlchemy e `_READONLY_TABLES` | Pool de conexão isolado; `_make_engine` centralizado |
| **S2** | `frontend/utils.py` — `_norm_text`, `_extract_launch_code`, `_safe_date`, `_safe_div`, `_delta`, `_normalize_product_ids` | Helpers compartilhados sem dependência circular |
| **S3** | `frontend/db_readers/users.py` — funções de autenticação e convites | Zero dependência com o pipeline analítico |
| **S3** | `frontend/db_readers/launches.py` — discovery, config, ETL status | Inclui `discover_launches`, `read_launch_config`, `get_etl_status` |
| **S4** | `frontend/db_readers/typeform.py` — reader de pesquisas com cache de formulários | Deferred import de `read_vendas` evita circular |
| **S4** | `frontend/db_readers/ads_meta.py` — `read_meta`, `get_historico_ad_codes` | Deferred import de `read_vendas` evita circular |
| **S4** | `frontend/db_readers/ads_google.py` — `read_google`, `read_daily_breakdown` | Deferred import de `read_vendas` evita circular |
| **S5** | `frontend/db_readers/sales.py` — `read_vendas`, `read_hotmart_details`, `read_tmb_details`, `read_vendas_consolidado` | SQL com raw strings (resolve SyntaxWarning de `\d`); strings PT corrigidas |
| **S5** | `frontend/db_readers/leads.py` — `read_leads`, `read_ac_leads_for_attribution`, `read_ac_campaigns` | Strings PT corrigidas (Pré-Qualificação, Captação, etc.) |
| **S6** | `frontend/formatters.py` — `fmt_brl`, `fmt_num`, `fmt_pct` | Zero deps; registrados em `templates.env.filters` em core.py |
| **S6** | `frontend/services/attribution.py` — classificadores puros + `_sales_attribution`, `_creative_overview`, `_creative_insights` | `_sales_attribution` usa deferred imports de core.py para config; `_norm_text` vem de utils.py |
| **S7** | `frontend/cache.py` — `_get_cached`, `_set_cached`, `_invalidate`, `_CACHE*` | Zero deps; `attribution.py` atualizado para importar de `frontend.cache` |
| **S7** | `frontend/auth.py` — auth HMAC, sessão, rate limiting, `ROUTE_PERMISSIONS` | Importa `Launch` de `frontend.models`; `core.py` re-exporta tudo para backward compat |
| **S8** | `frontend/services/fetch.py` — `_launch_cfg`, `_get_global_start/_end`, leitores com cache (`_meta`, `_google`, `_vendas`, `_leads`, `_typeform`, `_hotmart_details`, `_tmb_details`, `_vendas_consolidado`, `_typeform_count`), `_fetch_all_data`, `_fetch_prev_for_debriefing` | `_sales_attribution` importado no topo (sem circular); imports de `database_reader` + `frontend.cache` |
| **S9** | `frontend/services/debriefing.py` — `_CLIMA_ORDER`, `_build_clima_breakdown`, `_attach_clima_sales`, `_attach_clima_variation`, `_clima_raw`, `_sales_raw`, `_build_leads_detail_table`, `_build_rmkt_adsets`, `_compute_debriefing_ctx` | Imports de `fetch.py` (`_launch_cfg`) e `attribution.py` (`_merge_google_tipo_sales`) no topo; `core.py` re-exporta `_compute_debriefing_ctx` |

### S10 — fim do shim (2026-09-15)

O `database_reader.py` **não existe mais**. As três coisas que ainda moravam nele foram para onde pertenciam:

| O que | Foi para |
|---|---|
| `read_comparativo` + `_merge_segmentos` | `frontend/db_readers/comparativo.py` (novo) |
| `read_youtube_aulas` | `frontend/db_readers/youtube_aulas.py` (já existia) |
| `KNOWN_META_ACCOUNTS` / `KNOWN_GOOGLE_ACCOUNTS` | `frontend/ad_accounts.py` — onde a docstring já dizia que era o lugar delas |

`frontend/db_readers/__init__.py` deixou de ser `from frontend.database_reader import *` e passou a listar explicitamente o que exporta, então `from frontend.db_readers import read_meta` continua funcionando sem que ninguém dependa do arquivo onde a função mora.

**`frontend/db_readers/nomenclatura.py` (novo; virou re-export de `src/nomenclatura.py` em 21/09/26 — ver a seção "Nome de campanha congelado" abaixo).** A classificação de campanha pelo nome (etapa, temperatura, bucket, segmento) estava duplicada entre `ads_meta.py` e `ads_google.py`: `BUCKET_MAP` e `MODIFIER_MAP` eram byte a byte idênticos nos dois, e o laço de classificação era quase igual. Os mapas de **etapa** e **temperatura**, esses sim, diferem de propósito (o Meta casa a chave entre colchetes e lista `aula 1..4` uma a uma; o Google casa por substring e tem `Performance Max`) — e continuam separados, agora com o motivo escrito ao lado.

Isso também desfez o ciclo `sales` ↔ `ads_meta`: `sales` importava `_categorize_campaign` de `ads_meta`, que por sua vez precisava de `read_vendas` de volta. Hoje os dois dependem de `nomenclatura`, que é folha, e `ads_meta`/`ads_google` importam `sales` normalmente, no topo do módulo.

**Ciclo que continua existindo:** `sales` → `launches` → `typeform` → `sales`. `discover_launches` precisa saber se o lançamento tem pesquisa (typeform), `typeform` precisa de `read_vendas`, e `sales` precisa de `read_launch_config`. Essas três dependências seguem importadas dentro das funções, e o motivo está escrito na docstring de cada uma. Desfazer exigiria tirar `_resolve_typeform_ids` de `typeform.py`.

**Equivalência provada, não presumida:** `tests/test_nomenclatura.py` roda a implementação nova contra uma fixture gerada com a implementação antiga sobre **todas as 837 campanhas distintas que existem no banco** (470 Meta × 2 modos de `legacy`, 367 Google). São 1.311 casos; qualquer divergência de classificação em campanha real derruba o teste.

**Estado de `core.py` após S8:** 689 linhas.

**Estado de `core.py` após S9:** 339 linhas. Restam: cache de lançamentos (`get_launches`, `reset_launches_cache`), resolução de launch (`resolve_launch`, `find_previous_launch`), `_base_ctx`, `_compute_launch_defaults`, caches de health/ETL/thumb. Re-exporta seletivamente de `auth.py`, `cache.py`, `attribution.py`, `fetch.py` e `debriefing.py`.

**Deferred imports:** `typeform.py`, `ads_meta.py` e `ads_google.py` importam `read_vendas` via `from frontend.db_readers.sales import read_vendas` dentro do corpo da função, evitando circular import no carregamento do módulo. `attribution.py._sales_attribution` importa `_get_cached/_set_cached` de `frontend.cache` e `_launch_cfg/_get_global_*` de `frontend.core` por deferred import. `fetch.py` importa `_sales_attribution` de `attribution.py` no topo (sem circular, pois `attribution.py` é carregado antes de `fetch.py` na ordem de imports de `core.py`). `debriefing.py` importa de `fetch.py` e `attribution.py` no topo — ambos são carregados antes de `debriefing.py` em `core.py`.

**Bugs críticos descobertos e corrigidos durante o split:**
- `get_user_by_email` e demais funções de usuário foram extraídas em sessão anterior mas nunca re-exportadas de `database_reader.py` → app crashava no startup. Corrigido adicionando o bloco de re-exportação.
- `read_youtube_aulas` importada por `core.py` mas nunca existiu em nenhum arquivo → crash no startup. Corrigido com stub que retorna `[]`.

---

## Banco operacional fora do ar: a página culpa Meta e Google (2026-10-01)

**O sintoma mente.** Com `SUPABASE_USERS_URL` inválido, toda página mostra `Falha ao carregar: Meta Ads, Google Ads` — exatamente os dois que estão bem. O analytics responde normal; quem caiu é o operacional.

**Por que a culpa cai no inocente.** `_meta()`/`_google()` em `services/fetch.py` começam por `_window(launch)`, que lê `launch_config` — tabela do banco **operacional**. Sem a janela de datas os dois leitores estouram, e o `_errors` que a página exibe nomeia o leitor que falhou, não a dependência que faltou. O debriefing ainda parece íntegro porque serve o `debriefing_snapshot` (analytics), então a tela fica convincente enquanto nada ao vivo funciona.

**`/health` é a única fonte honesta** — ele testa as duas conexões em separado:

```json
{"status":"degraded","db_analytics":"ok","db_operational":"error","launches_cached":14}
```

Checar isso primeiro economiza o diagnóstico inteiro. Sinais de apoio, todos efeito e não causa: `/debriefing?ao_vivo=1` em 500, abas Hotmart/TMB desabilitadas no subnav (o `discover_launches` não acha linha nas tabelas de venda) e KPI de receita vazio.

**Senha com `#` quebra em dois lugares diferentes** e nenhum erro menciona senha. No `.env` o `dotenv` trata `#` como início de comentário e trunca o valor; na URL o `#` é o delimitador de fragmento, então `urlparse` corta a senha e tenta ler o resto como porta — o erro que aparece é `Port could not be cast to integer value as '<pedaço da senha>'`. **Aspas não resolvem** (o problema é o parser de URL, não o dotenv): a senha tem de ir percent-encoded, `#` → `%23`. Vale para o `.env` local **e** para a variável no EasyPanel. Ver [[RESTAURAR_MAQUINA_NOVA]].

**`/vendas` não serve de termômetro:** é página da era CSV e pede `analises/[LANCAMENTO]/Vendas/hotmart*.csv`; não lê o banco. "Sem dados" ali é o normal dela, não incidente. Venda de verdade está no `/debriefing`, no `/hotmart` e no `/afiliados`.

---

## Operação de ads — `scripts/ads/` (2026-09-29)

- `brabo auditar-capacidades --testar-midia` verifica Meta, Google Ads e o leitor TikTok em simulação. Na retomada CBO, mudanças de segmentação nos conjuntos preservados invalidam a prévia. Ativação individual exige campanha e conjunto ativos, revisão humana e autorização por ID. No piloto, a espera por revisão da Meta é opcional. Reprovação continua bloqueando.

- Na captação CBO ativa ou pausada, `scripts.ads.estrutura PLANO.json --retomar ID` aceita o plano completo ou apenas os novos conjuntos. O formato `captacao_sem_anuncios` preserva anúncios existentes, status e verba. Somente os conjuntos faltantes são criados, pausados.
- Facebook (Meta) · A seção Formatos por posicionamento de `metodologias/OPERACAO_ADS.md` no Brain detalha os pares de imagem e vídeo, ThruPlay, carrossel por cartão, manutenção de pixel e prazo, público por URL e criação pausada de aulas, replay e live. PBC e PBB usam a identidade do Felipe com o lançamento original. O comando `brabo auditar-capacidades --testar-meta` executa testes locais com chamadas simuladas.

- Para replicar peças do 00, use `brabo replicar-meta PLANO.json` ou `python -m scripts.ads.replicar PLANO.json`. O plano de anúncios de `versoes` recebe `origem_id` por item e exige `creative_id` e revisão do piloto. Prévia e confirmação independentes. A assinatura inclui IDs de origem, destinos, peças e inventário. Somente novos anúncios pausados. Cada execução lê a origem uma vez e agrupa os metadados de vídeo. A conferência de IDs, pixel, criativo, status e verba ocorre ao fim de cada conjunto, antes de seguir ao próximo. Após cinco minutos, revalida o destino pendente antes do envio. Em perda de resposta, reconcilia por ID sem reenviar o POST. Veja o procedimento em `metodologias/OPERACAO_ADS.md` no Brain.
- Para captação do Facebook (Meta) com vídeo quadrado no Feed e vertical em Stories/Reels, use um único anúncio em `scripts.ads.versoes`. No item de `anuncios`, substitua `object_story_spec` por `"video_posicionamentos":{"feed_id":"501","story_id":"502","texto":"Texto aprovado","titulo":"Título aprovado","cta":"LEARN_MORE"}`. Use os IDs reais da biblioteca após conferir as proporções. A descrição é opcional (`descricao`). Mantenha `url` e as demais validações no item. A prévia vincula os dois vídeos. A ferramenta relê as regras por posição antes de criar o anúncio pausado. Para retomar um criativo já criado, inclua também `creative_id` com os mesmos parâmetros. Se faltar um formato, identifique o AD e o arquivo faltante. Não substitua por um vídeo único sem pedido.

Cada operação nas plataformas (trocar público, verba, data de fim, status, subir lista) era refeita num script temporário que sumia no fim da conversa — e os erros se repetiam (helper que engolia HTTP 4xx e devolvia vazio, dict sem `json.dumps` no payload do Meta, pixel faltando em anúncio replicado, lista do Google com duração 0). Virou um pacote no repositório:

- Para conferir uma referência e montar estruturas de pré-qualificação Meta com vários conjuntos, consulte `python -m scripts.ads.estrutura --help` e o exemplo em metodologias/OPERACAO_ADS.md do Brain. O inventário lê anúncios ativos e pausados, agrupa textos, links e títulos por ID de criativo e deixa os aceites em branco. A comparação usa códigos AD da campanha inteira em um ramo OPML ou texto, sem inferir posicionamento. O plano usa criativos existentes e conjuntos com público, exclusões e orçamento explícitos. A retomada por ID só completa itens ausentes em estrutura pausada compatível. A soma ABO precisa fechar no total aprovado e o CBO é enviado só na campanha. Operação parcial exige nova conferência.
- Para concluir um piloto interrompido, use `python -m scripts.ads.publicacao PLANO.json --retomar CAMPANHA CONJUNTO`. Exige o par pausado do plano, conjunto único, nenhum anúncio e fim futuro. Cria somente o anúncio pausado após aceite da prévia.
- Para subir um vídeo local (MP4/MOV) à biblioteca de vídeos da conta, use `python -m scripts.ads.versoes PLANO.json --video` (plano com conta, lancamento, video e nome; prévia com sha256, `--confirmar` com a assinatura). O envio é em partes (`Meta.subir_video`) e o vídeo é conferido na biblioteca pelo nome. Depois crie o criativo com `--criativo` e o anúncio com o lote.
- Em vídeo, a Meta devolve uma miniatura temporária assinada (`image_url`) que muda a cada leitura; `estrutura` e `versoes` a ignoram na assinatura e nas conferências. A Meta também acrescenta `smart_pse_enabled=false` ao `promoted_object` e descarta `frequently_in` da localização em ThruPlay: só esses dois padrões são aceitos. Na ativação em lote, `adiar` (lista de IDs por conjunto) mantém anúncios pausados fora da trava de revisão.
- Para subir uma imagem local (PNG/JPG) à biblioteca da conta e obter o `image_hash`, use `python -m scripts.ads.versoes PLANO.json --imagem` (prévia por padrão; `--confirmar` com a assinatura, que prende o conteúdo do arquivo; método `Meta.subir_imagem`, sem nova tentativa em caso de timeout).
- Para adicionar anúncios a conjuntos existentes, use `python -m scripts.ads.versoes LOTE.json`. A chave `anuncios` contém itens com conta, lancamento, campanha, campanha_id, conjunto, conjunto_id, anuncio, creative_id, revisao_criativo, historico_revisao, fonte_revisao, cta_validado, usa_comentarios e url ou evidência do post conforme o piloto. Para uma versão, informe anterior_id e nome novo. O anterior permanece intacto. Mais de um item exige revisao_piloto na raiz. Para criar só a peça, use `python -m scripts.ads.versoes PECA.json --criativo` com um item direto, sem IDs de destino, substituindo creative_id por object_story_spec (video_data ou link_data, inclusive carrossel de LP única). Revise o ID retornado antes de montar o lote. Para um plano integrado, substitua creative_id no item de anuncios por object_story_spec. Para PNG/JPG local inclua imagem com o caminho e use link_data sem image_hash. A prévia de `python -m scripts.ads.versoes LOTE.json` vincula arquivo, texto, destino e estado da conta e do conjunto. Um aceite do plano com `--confirmar ASSINATURA` cobre upload, criação do criativo e anúncio pausado. O campo diaria legado é informativo. Verba e ativação seguem separadas. Use --imagem ou --criativo apenas para etapas avulsas. Em falha parcial, confira os IDs e prepare só o restante.
- `python -m scripts.ads.demand_gen PLANO.json` confere o plano de captação Google e executa validateOnly. Com `--confirmar` cria em lote atômico orçamento próprio, Demand Gen com CPA desejado e meta de cadastro, públicos com SEG-4, critérios, grupos e anúncios de vídeo ou imagem. Reutiliza assets do YouTube por ID. Para vídeos resolve o botão LEARN_MORE na própria conta e desliga a geração de vídeos verticais, vídeos curtos e prévias da página. Confere o botão e as três opções por ID após a criação. Campanha, grupos e anúncios nascem pausados. Contrato em metodologias/OPERACAO_ADS.md do Brain. **Modo lembrete (desde 30/12/26):** `"objetivo": "lembrete"` cria a campanha `[GA][lembrete]...` com maximizar cliques (`targetSpend`), sem meta de conversão nem CPA, TV conectada com lance 0 e diária mínima `DEMAND_GEN_LEMBRETE_MINIMO` (R$ 50); mantém a exclusão de alunos e dispensa a regra de excluir cadastrados (o lembrete fala com eles). Subida de imagem como asset Google: `python -m scripts.ads.demand_gen --imagem ARQUIVO --conta CONTA --nome "ADxxx - ..."` (prévia; `--confirmar` sobe, relê o asset pelo ID; até 5 MB; nome precisa do código AD).
- `scripts.ads.publicacao` formato `remarketing_trafego` (`scripts/ads/remarketing.py`), desde 30/12/26: `"posicionamento"` opcional `todos` (Feed + Story + Reels, padrão) ou `feed` (só Feed, para carrossel); cada conjunto aceita `inicio` e `fim` próprios dentro da janela da campanha (ex.: "é amanhã" só no domingo). Verba vitalícia por conjunto, como antes.
- `scripts.ads.cobertura_captacao CODIGO --canal meta|google` é somente leitura. Na Meta, compara o conjunto 00 com cada destino por ID e com a tabela da prévia (`--mapa`). Em Google, separa campanhas e orçamento dos anúncios, cruza IDs do YouTube com `--diario` e salva vínculos faltantes em JSON local novo com `--plano-videos`. Contagens não autorizam criação. O inventário de estrutura preserva segmentações por ID. A captação aceita `feed_story_reels` explicitamente, sem alterar `feed_story`.
- No Frio de captação, `interesse` e `advantage_audience` definem o público por conjunto. A retomada compara o interesse, a automação e a faixa sugerida. Carrossel aceita `feed` para limitar a entrega aos feeds do Facebook e Instagram.
- `scripts/ads/captacao.py` monta OUTCOME_LEADS sem anúncios, integrado a `scripts.ads.publicacao` e `scripts.ads.estrutura` pelo formato captacao_sem_anuncios. Valida SEG-4, diária, atribuição, pixel LEAD e vínculo dos conjuntos pausados. Retomada por ID em estrutura. Contrato em metodologias/OPERACAO_ADS.md.
- `scripts/ads/publicacao.py` cria um piloto pausado de vídeo ThruPlay, imagem de alcance no Feed (imagem_alcance, PQ-4) ou imagem em tráfego com CBO por padrão, sem tag de orçamento no nome. ABO exige modo e referência do pedido explícito. A revisão da peça registra fonte e histórico. Para histórico corrigido informe evidencia_correcao. O modo --conjunto acrescenta um conjunto pausado. O modo --monitorar lê o lote de imagem em tráfego, mostra exceções e retorna 2 com pendências, 1 em erro e 0 sem pendências técnicas. O modo --ativar-lote aceita CBO e ABO no mesmo plano, soma centavos no nível correto, distingue acréscimo e desvio, verifica identidade, verba, públicos, criativos e revisão entre a prévia e o envio. Em --ativar-lote, PENDING_REVIEW e IN_PROCESS permitem solicitar ACTIVE. A entrega depende da aprovação e da janela da Meta. A opção aguardar_todos no JSON exige revisão concluída quando verdadeira. Reprovações e falhas técnicas continuam bloqueando. A última etapa liga apenas campanhas novas. Em CBO ativa, use scripts.ads.estrutura com --retomar e só os conjuntos novos. Na ativação indique campanha_ativa=true no item da campanha e apenas os IDs dos conjuntos a ligar. Inclua a diária em ativo_atual. O acréscimo dessa campanha é zero. Requer aceite específico e conferência humana dos rótulos. Fonte e formato do plano em metodologias/OPERACAO_ADS.md do Brain.
- `scripts/ads/editar.py` edita o criativo pelo ID do anúncio, sem criar outra versão de anúncio. Exige a conta, os vínculos, o ID de criativo anterior, os campos solicitados e a validação validate_only da Meta. Reconfere pixel, status, novo criativo e conteúdo por ID. Para criar outro anúncio use versoes. Consulte metodologias/OPERACAO_ADS.md no Brain.
- Conferências locais via python -m na raiz do Analytics. `scripts.conferir_pecas CODIGO PASTA` verifica nomes e dimensões da pré-qualificação (Pillow para imagens, ffprobe ou OpenCV para vídeos). `scripts.conferir_etiquetas ARQUIVO.xlsx` verifica Reenvios sem imprimir valores. `scripts.ads.listas_cadastrados --conferir CODIGO` verifica configuração e VER-5 sem consultar leads. Omitir --conferir pode enviar dados.
- Em Configurações, apenas administradores veem Capacidades de IA. A leitura local em frontend/services/capacidades_ia.py usa frontend/capacidades_ia.json. O Brabo Tools gera o arquivo com `brabo auditar-capacidades --painel` a partir de ia/MATRIZ_CAPACIDADES.md. A auditoria é estrutural, sem execução de mídia. Revise e publique a fotografia para atualizar o painel. Ausência ou erro no relatório não impede o uso da página.
- `scripts/ads/manutencao.py` consulta o histórico por ID, renomeia objetos ativos ou pausados, arquiva ou exclui objetos pausados mediante prévia e aceite. Excluir exige consulta sem gasto. Substituir arquiva a antiga após conferir a nova pausada. Não ativa a nova. A ação ativar em manutencao solicita ACTIVE para um único anúncio de imagem em tráfego com campanha e conjunto já ativos. Confere ID, nome, vínculos, criativo, URL, CTA, pixel, Página, UTM e autorização. Revisão pendente permite solicitar ACTIVE. Um anúncio já ativo não gera nova escrita.
- `scripts/ajustar_verba_lista.py` e `scripts/ads/verba.py` exigem valor_atual, total_aprovado e --confirmar da prévia para aplicar verbas. O agendador usa --agendado e exige confirmacao_previa no plano aprovado. Sem confirmação, o CLI manual só faz leitura. A assinatura detecta mudanças, não autentica a pessoa. Lotes não são atômicos. O fluxo está em metodologias/OPERACAO_ADS.md no Brain.
- `scripts/ads/padroes.py` — valores fixos (contas, pixels, páginas, UTM, idade, geo, regulação BR, pisos de verba).
- `scripts/ads/meta.py` — cliente da Marketing API que **falha alto** (`MetaErro` com subcode e explicação), serializa sozinho campos aninhados e traz operações que conferem o resultado: targeting lido-alterado-devolvido inteiro, status e fim nos 3 níveis, verba com piso, usersreplace, criativo com UTM em `url_tags`, anúncio sempre com pixel no `tracking_specs`.
- `scripts/ads/google.py` — cliente REST do Google Ads + Data Manager (`GoogleErro`; recusa mutar VIDEO com `ManualObrigatorio`; verba só em orçamento próprio; exclusão no resource Audience; Customer Match com MCC).
- `brabo ad PI-JAN-27 AD009 AD008 --etapa pre-quali` usa scripts.ads.status_ad na .venv, consulta Meta e Google em paralelo, compara o primeiro código AD no nome, status dos três níveis, janela e impressões do dia. Retorna 2 em cobertura parcial. Não cobre TikTok.
- `scripts/ads/conferir.py` — `python -m scripts.ads.conferir BV-26`: checklist do padrão em todas as campanhas de um lançamento, só leitura. Na primeira rodada achou 19 anúncios do BV-26 sem pixel e 6 Demand Gen sem região.
- Testes das partes puras em `tests/test_ads.py`. Uso e regras: `docs/performance/playbooks/MANUAL_OPERACAO_ADS.md`.
- `scripts/orcamento.py <LANC>` — previsto × realizado de verba de qualquer lançamento: lê o bloco `CONFIG` (contas, início, etapas pelo nome da campanha) e a tabela `PLANO` do `ORCAMENTO_<LANC>.md`, busca o gasto e a verba ao vivo e reescreve as seções geradas do doc. Substituiu o `bv26_orcamento.py` (29/09), com saída idêntica. Molde em `docs/performance/playbooks/MODELO_ORCAMENTO.md`.
- `scripts/ajustar_verba_lista.py` + `.github/workflows/bv-26-verba-cheia.yml` (2026-10-09) — verba diária agendada: o workflow roda **todo dia às 00h05 (Brasília)** e aplica cada `config/orcamentos/BV-26-*.json` cujo `aplicar_em` é o dia (outro dia = sai sem fazer nada); relê cada campanha e **falha o job** se alguma não bater. Uso típico: campanha ativada com verba proporcional às horas restantes → plano com a cheia para D+1, commitado **e com push** antes da meia-noite (o Actions só enxerga o que está na `main`; `config/orcamentos/` é rastreado). Primeira rodada diária: 10/10/26, 20 campanhas.

## Engajamento de e-mail desce ao contato — e vira venda (2026-09-22)

`ac_campaigns` guarda só o agregado da campanha (envios, aberturas, cliques), então `/crm-campanhas` não tinha como ligar e-mail a venda: faltava **quem** recebeu.

**Onde o AC entrega o contato.** `/campaigns/{id}/links` lista os links da campanha e `/linkData?filters[linkid]=` devolve quem tocou em cada link — a mesma porta que `etl_ac_ebook.py` já usava para o PDF do guia. O `contact_id` do AC **é** o `leads.id` (casou 1:1 em 14.014 registros no PES-SET-26), e daí `leads.email` chega no comprador.

**O link que não é link.** A URL literal `"open"` é o pixel de abertura, não um clique. Tratar os dois juntos infla "clique" em 10-30x: a campanha "Agenda de Mentoria" (01/09) tem 0 cliques reais e 2.232 aberturas. `etl_ac_engajamento.py` separa por `link == "open"` e grava duas colunas booleanas; conferido contra o agregado que já existia, os cliques únicos batem (141 de 179 totais, 61 de 75, 158 de 200 — a diferença é o mesmo contato clicando de novo).

**Tabela `ac_campaign_engajamento`** — PK `(lancamento_codigo, campaign_id, contact_id)`, colunas `email`/`abriu`/`clicou`. Criada pelo próprio ETL (`CREATE TABLE IF NOT EXISTS`), como a do ebook, e não está no `schema.sql`. Guarda contato a contato de propósito: agregar no ETL congelaria a contagem de compradores no instante da coleta, e durante carrinho aberto ela muda a cada hora. O upsert é `DELETE` do lançamento + `append`.

**Por que o e-mail é resolvido no ETL, e não na página.** A primeira versão fazia `JOIN leads l ON l.id = e.contact_id` na leitura, como `read_ebook_compradores` faz até hoje. `leads` tem **3,97 milhões de linhas**, e o plano depende do tamanho do lado esquerdo: com 22 mil linhas (PBB-AGO-26) o Postgres mantinha o index scan em `leads_pkey` e respondia em 0,4 s; com 70 mil (PI-AGO-26) ele troca por **seq scan da tabela inteira** e estoura o `statement_timeout` de 30 s. Era isso que fazia o bug parecer intermitente — o PES-SET-26 passou no teste isolado e quebrou quando os três rodaram juntos.

Nem chunking resolve: lookup por PK em página fria (contato antigo) custa muito mais que os ~4 ms do caso quente, e 36 mil deles davam ~150 s. Com o e-mail gravado na linha, a página lê só `ac_campaign_engajamento` (106 mil linhas, índice em `email`) e **nunca toca em `leads`**. O custo foi para o job de hora em hora, que resolve os 36 mil contatos em 41 s em lotes de 500 com `statement_timeout` elevado para 300 s — os 30 s de `src/db_engine.py` são o limite certo para uma página web, não para um batch que ninguém está esperando. O ETL **estoura em vez de devolver mapa parcial**: linha sem e-mail sairia do cruzamento em silêncio e o número apareceria menor na página sem nenhum sinal de que faltou dado.

`read_ebook_compradores` tem o mesmo join e passa só porque `ac_ebook_clicks` tem 6,5 mil linhas — é a mesma armadilha esperando a tabela crescer.

**A coleta é incremental, senão o scheduler nunca a terminaria.** `run_all.py` mata qualquer fonte em 900 s, e a primeira passada do PI-AGO-26 (46 campanhas, contato a contato) leva 24 min — a fonte morreria no meio a cada hora e **não completaria uma vez sequer**. Duas medidas: `_TIMEOUTS_POR_FONTE["ac_engajamento"] = 3600` para a primeira passada, e `campanhas_do_lancamento()` só recoleta campanha **enviada nos últimos 14 dias ou ainda sem linha gravada** — abertura de e-mail de 30 dias atrás não se move mais. O PI cai de 46 para 17 campanhas por rodada (as de engajamento zero, que não gravam linha e são baratas). O `DELETE` do upsert é escopado nas campanhas regravadas; um `DELETE` do lançamento inteiro levaria junto exatamente as antigas que a regra decidiu preservar. `--tudo` força a recoleta completa.

**Seleção de campanha ficou em um lugar só.** Campanha de e-mail quase nunca traz o código do lançamento no nome (`ac_campaigns.lancamento_codigo` é NULL em 3.325 de 3.325), então o vínculo sai de data de envio + palavra do produto no nome. Essa regra estava inline no leitor; virou `ac_keywords()` em `src/constants.py`, usada também pelo ETL — se as duas divergirem, a página mostra campanha que o ETL não coletou.

**`read_ac_campaigns` passou a precisar de `vendas`**, então saiu da primeira rodada do `asyncio.gather` em `services/fetch.py` e foi para a segunda, junto de `f_leads`, onde `vendas` já está resolvido — em vez de disparar um `read_vendas` concorrente.

**O número é sobreposição, não atribuição.** Quem abriu seis e-mails conta nos seis; somar as colunas por campanha dá muito mais que o total de vendas. O total sem repetição vem de `_ac_totais_compradores`, com consulta própria e `BOOL_OR` por e-mail, e a nota abaixo da tabela diz isso ao leitor.

---

## Nome de campanha congelado e etapa gravada na escrita (2026-09-21)

**O bug.** O upsert dos dois ETLs é `DELETE` da faixa de datas + `append`. Um backfill sobre período antigo regravava as linhas com o nome **atual** da campanha na API, então `campaign_name` significava "nome na última vez que o ETL rodou", não "nome durante o lançamento". Quando uma campanha é reaproveitada num lançamento novo e renomeada, o histórico do lançamento antigo passa a exibir o código do lançamento novo.

Aconteceu: o backfill de 18/09/26 regravou 4.579 linhas de maio, e R$ 74 mil de Captação do PES-MAI-26 passaram a aparecer como `[GA][...][old][PES-SET-26][04.09.26]`. No banco inteiro eram 4 campanhas com dois nomes (R$ 205 mil, que se partiam em duas nas visões por campanha) e 10 do PBB-JUN-26 com o histórico inteiro regravado (R$ 41 mil).

**A correção.** `etl/campanha_historico.py`, chamado pelos dois `upsert()` **antes** do DELETE:

1. lê o nome já gravado para cada `(campaign_id, date)` da faixa e devolve esse nome nas linhas que já existiam — linha nova recebe o nome atual, normalmente;
2. grava `etapa`/`temperatura`/`segmento` (e `bucket`, no Meta) derivados do nome **congelado**.

O passo 2 fecha um risco que ainda não tinha estourado: a classificação era calculada em tempo de leitura sobre o nome vigente, então uma campanha reaproveitada que trocasse de etapa no nome (`[captação]` → `[matrículas abertas]`) reclassificaria todo o histórico em silêncio.

**`campaign_id` não é chave de lançamento.** Serve para identidade e só para isso: 14 campanhas atravessam dois lançamentos (a mesma campanha tem gasto em maio no PES-MAI-26 e em setembro no PES-SET-26). Quem resolve lançamento continua sendo `(nome, data)` em `launch_resolver.py`.

**Escape.** `--renomear-campanhas` nos dois ETLs desliga o congelamento, para quando o nome mudou porque estava **errado** e a correção deve mesmo se propagar para trás.

**Onde o módulo mora.** `nomenclatura.py` saiu de `frontend/db_readers/` para `src/`, junto de `constants.py` e `ad_codes.py` — ETL e frontend precisam da mesma função, e ETL não deve importar de `frontend/`. `frontend/db_readers/nomenclatura.py` continua existindo como re-export, porque oito pontos do frontend e o `etl/budget_alert.py` importam de lá.

**Leitura tolerante à ordem de deploy.** `frontend/db_readers/classificacao.py` monta o `SELECT` só com as colunas que existem (`frontend/db.py::colunas_da_tabela`, cacheado por processo) e calcula pelo nome as linhas que ainda estão com `NULL`. Sem isso, subir o código antes de rodar a migração derrubaria todas as páginas de anúncio de uma vez.

**Escrita tolerante à ordem de deploy, também.** `preparar()` descarta as colunas de classificação que a tabela ainda não tem. Sem isso o ETL quebraria de hora em hora: `to_sql` monta o INSERT com **todas** as colunas do DataFrame, e o código foi para a `main` antes da migração rodar. O congelamento de nome, que não depende de coluna nova, morreria junto. A lição é que o guard tem de vir no **mesmo commit** que passa a gravar a coluna — deploy e migração não são atômicos.

**Migração:** `scripts/migrar_classificacao_campanhas.py` (`--dry-run` mostra, sem argumento aplica). Cria as colunas, restaura o nome histórico e preenche a classificação do que já está gravado. **Aplicada em 21/09/26:** 2.174 linhas do PES-MAI-26 e 1.540 da distribuição voltaram ao nome de época, 211.102 linhas classificadas, zero `etapa` nula, e o gasto por etapa ficou idêntico ao de antes — nenhum dinheiro mudou de linha, que é o esperado, já que a função de classificação é a mesma dos dois lados.

**A regra de qual nome vale.** Não é "o nome da data mais antiga" — o dry-run provou que erra. Na campanha de distribuição do Felipe Graton o prefixo `[OLD]` foi posto em 25/08/26 e um backfill já tinha regravado as linhas mais antigas com ele, enquanto linhas de dezembro escritas uma hora antes ainda tinham o nome original. Vale a **era de nome**: cada nome distinto começa no `updated_at` mais antigo em que aparece, e a linha de data `D` carrega o nome da era que continha `D`. Quem foi escrito primeiro é que guarda o nome de época; a data do dado não diz nada sobre isso.

### Perfil de classificação da Black (2026-09-21)

A Black Vitálicia é um funil diferente do lançamento normal e não cabe no mesmo vocabulário: tem etapa **Aquecimento** (inexistente no normal), públicos **Aluno / Super Quente / Novo** (em vez de Quente / Frio / Específico) e formatos **Volume / Carrossel / Trio**. Forçá-la no mapa normal jogava tudo em "Outros" (foi o caso do BV-25) ou, se as chaves fossem adicionadas ao mapa global, contaminaria a classificação dos lançamentos que rodam hoje.

Solução: um **perfil por tipo de lançamento**, escolhido pelo código (`_is_black()` = começa com `BV`), em `src/nomenclatura.py`. `categorizar_campanha_meta`/`google` recebem `launch_code` e, se Black, usam `ETAPA_MAP_BLACK` / `TEMPERATURA_MAP_BLACK` / `BUCKET_MAP_BLACK` — que cobrem as duas grafias da Black: o **BV-25** (etapa no objetivo: `[CADASTRO]`=Captação, `[ENGAJAMENTO]`/Base Forte=Aquecimento, `[RECONHECIMENTO]`=Lembrete, `[VENDAS]`=Matrículas) e o **BV-26** (etapa direta: `[aquecimento][captação][lembrete][matrículas]`). Só o perfil Black usa fallback por substring em temperatura/bucket — o `legacy` normal continua fazendo fallback só de etapa, como antes.

O lançamento normal **não muda em nada** — mesma máquina do commit anterior, mesmos mapas; o golden test (`test_meta_classifica_igual_a_implementacao_antiga`) garante isso, e o PES-SET-26 foi conferido linha a linha sem alteração. As colunas gravadas do BV-25/BV-26 foram reprocessadas em 21/09 com o perfil novo (o ETL passa `launch_code` na escrita, então lançamento novo já nasce classificado). É o mesmo padrão de exceção-por-lançamento de `src/ad_codes.py`, mas para a classificação — e não confundir os dois: `uses_legacy_ad_codes()` é só BV-25 (regex de código de anúncio); `_is_black()` é BV-* (perfil de classificação).

## Snapshot de lançamento fechado nunca reaquece sozinho (2026-09-21)

`frontend/services/prewarm.py` escolhe o que aquecer assim: o **último lançamento de cada produto**, os **ativos** (`data_fim >= hoje - 7 dias`) até o teto de `MAX_LAUNCHES = 5`, e o **anterior de cada um desses**. Lançamento fechado que não seja o anterior de um ativo **não entra em nenhum ciclo** — nem no boot, nem no periódico.

Consequência prática, descoberta ao corrigir a janela de Pré-Qualificação: mudar dado de um lançamento antigo (`launch_config`, atribuição, reclassificação) **não aparece no `/debriefing`**, porque a página lê `debriefing_snapshot` e o snapshot daquele lançamento pode ter semanas. Em 21/09/26 o do PES-MAR-26 era de **04/09** — 17 dias parado.

Duas armadilhas somadas:

1. **Snapshot velho.** Reinicia o app e o número não muda, porque o reaquecimento não passa por ali.
2. **Cache em memória.** `_launch_cfg` fica 1 h (`frontend/cache.py::_CACHE_TTL`), então mesmo a leitura ao vivo usa a config antiga se o processo subiu antes da alteração.

**Ao mexer em dado de lançamento fechado, force o reaquecimento** em vez de contar com o boot:

```python
from frontend.services.prewarm import warm_active
asyncio.run(warm_active(["PES-MAI-26", "PES-JAN-26"], invalidate=True, origem="correcao"))
```

`/debriefing?ao_vivo=1` ignora o snapshot e serve para conferir antes de reaquecer.

## Fluxo de Dados

```
APIs / CSV exports
      ↓
etl/ (ETL scripts com retry e validação)
      ↓
Supabase (dois bancos)
      ↓
frontend/db_readers/*.py        (leitores de domínio: sales, leads, ads_meta, ads_google,
                                 typeform, launches, users, comparativo, nomenclatura, …)
      ↓
frontend/services/attribution.py  (atribuição de vendas, overview de criativos)
frontend/formatters.py            (fmt_brl, fmt_num, fmt_pct)
      ↓
frontend/cache.py                  (cache TTL em memória: _get_cached, _set_cached, _invalidate)
frontend/auth.py                   (sessão HMAC, rate limiting, ROUTE_PERMISSIONS)
frontend/services/fetch.py         (leitores com cache, _fetch_all_data, _fetch_prev_for_debriefing)
frontend/services/debriefing.py    (_compute_debriefing_ctx, _build_clima_*, _build_leads_detail_table, _build_rmkt_adsets)
frontend/core.py                   (_base_ctx, _compute_launch_defaults, caches de health/ETL/thumb)
      ↓
frontend/routes/*.py         (handlers FastAPI com APIRouter)
      ↓
frontend/app.py              (inclui routers, middleware, startup)
      ↓
frontend/templates/*.html    (Jinja2 → HTML)
```

---

## Responsabilidades por Arquivo

### `frontend/app.py` (~125 linhas)
- Cria o objeto `FastAPI`
- Registra middleware de autenticação (`auth_middleware`)
- Monta arquivos estáticos (`/analises`, `/img`)
- Registra startup events (`_bootstrap_admin`, `pre_warm_cache`)
- Inclui todos os routers com `app.include_router()`

### `frontend/auth.py`
Auth HMAC e sessão — zero dependência de rotas ou cache:
- Constantes: `BRABO_USER`, `BRABO_PASS`, `SECRET_KEY`, `SESSION_MAX_AGE`, `COOKIE_SECURE`
- Permissões: `ROUTE_PERMISSIONS`, `_ALL`, `_MEDIA`, `_ANLT`, `_DTLD`, `_ADM`
- Senha: `_hash_password`, `_verify_password` (via passlib/bcrypt)
- Sessão HMAC: `_sign_session`, `_decode_session`, `_set_session_cookie`
- Helpers: `_get_current_user`, `_filter_launches_for_user`
- Rate limiting: `_check_login_rate_limit`, `_record_login_attempt`
- Link de nova senha (2026-11-11): `gerar_token_senha` / `ler_token_senha`.
  - Não usa tabela. O token é `user_id.validade.assinatura`, assinado com `SECRET_KEY` + o hash da senha atual.
  - Vale `RESET_HORAS` (48 h) e morre quando a senha muda, então é de uso único.
  - Quem gera é o admin em Configurações → Usuários → "Link de nova senha" (`POST /api/users/{id}/link-senha`).
  - A pessoa abre `/senha/{token}`, que é rota pública, e cria a senha (mínimo 8 caracteres). O login mostra "Senha salva".
  - O painel não manda e-mail: o link vai pelo Slack.
- O seletor de Tema saiu do bloco de admin do menu e aparece para todo usuário logado (a escolha fica no navegador, em `tema.js`).

### `frontend/cache.py`
Cache em memória com TTL — zero dependências além de `time`:
- `_CACHE`, `_CACHE_TTL` (30 min), `_CACHE_MAX_SIZE` (2000 entradas)
- `_cache_key`, `_get_cached`, `_set_cached`, `_invalidate`
- Eviction LRU de 20% ao atingir `_CACHE_MAX_SIZE`

### `frontend/services/fetch.py` (~348 linhas)
Leitores com cache e orquestrador assíncrono:
- `_launch_cfg`, `_get_global_start`, `_get_global_end` — helpers de config que lêem `read_launch_config` com cache TTL
- Leitores com cache: `_meta`, `_google`, `_vendas`, `_leads`, `_typeform`, `_hotmart_details`, `_tmb_details`, `_vendas_consolidado`, `_typeform_count`
- `_fetch_all_data` — orquestrador async com `asyncio.gather`; todos os leitores em paralelo, erros capturados em `_errors`
- `_fetch_prev_for_debriefing` — versão sync para buscar dados do lançamento anterior

### `frontend/core.py` (~339 linhas)
Ponto de coesão do frontend — importado por todos os routers. Re-exporta seletivamente de `auth.py`, `cache.py`, `attribution.py`, `fetch.py` e `debriefing.py`. Contém:
- Registro de filtros Jinja2 (`templates.env.filters["brl"] = fmt_brl` etc.)
- Cache de lançamentos com TTL 60s (`get_launches`, `reset_launches_cache`, `_LAUNCHES_DB_OK`)
- Resolução de lançamento (`resolve_launch`, `find_previous_launch`)
- V1 reports: `V1_REPORTS`, `_v1_url_if_exists`, `_v1_reports_for_launch`
- Contexto base (`_base_ctx`) injetado em todos os templates
- Defaults de lançamento (`_compute_launch_defaults`)
- Caches de health check (30s), ETL status (5 min), Drive thumb URL (10 min)

### `frontend/services/debriefing.py` (~363 linhas)
Builders de contexto para `debriefing.html`:
- `_CLIMA_ORDER` — ordem canônica dos climas (Quente/Frio/Específico)
- `_build_clima_breakdown`, `_attach_clima_sales`, `_attach_clima_variation` — breakdown de investimento/leads por clima com variação vs lançamento anterior
- `_clima_raw`, `_sales_raw` — helpers de extração de valores brutos
- `_build_leads_detail_table` — tabela combinada FB/YT × clima com CPL, conversão, ROAS e delta vs período anterior
- `_build_rmkt_adsets` — etapas de remarketing com percentual de gasto
- `_compute_debriefing_ctx` — orquestra todos os builders e retorna o dict de contexto completo para o template

### `frontend/formatters.py`
`fmt_brl`, `fmt_num`, `fmt_pct` — zero dependências. Registrados como filtros Jinja2 em `core.py`.

### `frontend/services/attribution.py`
Lógica de atribuição de vendas e overview de criativos:
- Classificadores puros: `_classify_campaign`, `_extract_ad_code`, `_classify_google_campaign_type`, `_merge_google_tipo_sales`, `_inc_sales`, `_utm_score`, `_find_header_col`
- Atribuição: `_sales_attribution` (lê leads do AC, cruza com buyers, pondera por `_utm_score`)
- Overview: `_creative_overview` (agrega Meta + Google por código AD, calcula hook/hold/body rate)
- Insights: `_creative_insights` (gera frases automáticas sobre top performers e gastos sem retorno)

### `frontend/routes/*.py`
Cada arquivo define um `APIRouter` com as rotas do seu domínio. Importam de `frontend.core` e não contêm lógica de negócio — apenas orquestram dados e renderizam templates.

---

## Cache (frontend)

| Cache | TTL | Invalidação |
|-------|-----|-------------|
| `_CACHE[launch::reader]` | 30 min | Automática ao expirar; manual via `_invalidate(launch_code)` |
| `_LAUNCHES_CACHE` | 60s | Automática; manual via `reset_launches_cache()` após `save_launch_config` |
| `_HEALTH_CACHE` | 30s | Automática ao expirar |
| `_thumb_url_cache` | 10 min | Automática ao expirar |

---

## ETL Scheduler

O `etl/scheduler.py` usa **APScheduler** (`BlockingScheduler`) com:
- `coalesce=True` — se perdeu disparos enquanto ocupado, executa apenas 1
- `misfire_grace_time=300` — tolera até 5 min de atraso antes de marcar como misfire
- `threading.Lock` — impede sobreposição: se o ETL ainda corre, o próximo ciclo é ignorado com log de aviso
- `next_run_time=datetime.now()` — executa imediatamente ao iniciar
- Listener para erros e misfires com alerta via webhook

---

## Segurança

| Proteção | Implementação |
|----------|--------------|
| Sessão HMAC | `_sign_session` / `_decode_session` com SHA-256 |
| Cookie seguro | `httponly=True`, `samesite=lax`, `secure` via `COOKIE_SECURE` env var |
| Brute force | 10 tentativas / 5 min por IP com limpeza automática de memória |
| Permissões por rota | `ROUTE_PERMISSIONS` dict verificado no middleware |
| `/debug-path` | Requer role `admin` |
| `/api/section-views` | Escopo `global` (inclusive a padrão da página) só com role `admin`/`analista`; escopo `user` só mexe nas próprias, checado por e-mail da sessão no servidor — o botão escondido no front não é a trava |
| Writes em tabelas read-only | Guard via SQLAlchemy event em `_make_engine()` |
| Env vars críticas | Log de erro no startup se `SUPABASE_DB_URL`/`SUPABASE_USERS_URL` ausentes |

---

## Testes

Quatro camadas, com dependências diferentes de banco.

### 1. Unitários — sem banco, rodam sempre

| Arquivo | O que testa |
|---------|-------------|
| `test_core.py` | `fmt_brl/num/pct`, `_norm_text`, `_extract_ad_code`, `_classify_campaign`, `_classify_google_campaign_type`, `_utm_score`, `_inc_sales`, `find_previous_launch`, `resolve_launch` |
| `test_csv_utils.py` | Detecção de delimitador, fallback de Sniffer, encoding |
| `test_etl_validation.py` | `validate_dataframe()`: happy path, DataFrame vazio, colunas ausentes, nulos excessivos |
| `test_nomenclatura.py` | Classificação de campanha pelo nome, contra **as 837 campanhas reais do banco** (1.311 casos) — ver S10 |
| `test_frontend_smoke.py::test_templates_compilam` | Todos os templates Jinja compilam no ambiente real do app |

### 2. Fumaça (`-m smoke`) — precisa de banco

Loga com as credenciais legadas e confere que cada página autenticada responde 200. Pega erro de template, de rota e de import; **não** pega número errado.

### 3. Caracterização (`-m caracterizacao`) — precisa de banco

`tests/test_caracterizacao_readers.py` congela num baseline o que cada `read_*` de `frontend/db_readers/` devolve, para dois lançamentos encerrados (PBB-ABR-26 e PI-AGO-26). É a rede que permite refatorar leitura sem medo: se um número mudar, o teste cai.

Os readers são descobertos por **introspecção** — `read_*` novo entra na cobertura sozinho, desde que a assinatura seja `(launch…, **opcionais)`. `test_descobriu_readers` garante que a introspecção não quebrou e virou um no-op silencioso.

O baseline guarda **digest + esqueleto**, nunca o conteúdo: a saída completa são ~180 MB e inclui e-mail e telefone de comprador, que não podem entrar no repositório. Quando um teste cai, a saída inteira é gravada em `tests/baseline/_falhas/` (ignorado pelo git) pra dar o diff.

**Nem todo reader dá pra congelar pelo valor.** Os listados em `VOLATEIS` leem tabelas que continuam recebendo linhas mesmo depois do carrinho fechar (sendflow/WhatsApp, formulários do sistema novo, sincronismo do AC) ou devolvem totais globais, não recortados pela janela do lançamento. Deles o teste cobra só a **forma** da resposta. A lista foi medida, não chutada: duas execuções a 15 minutos de distância divergiram nesses e em nenhum outro.

`read_launch_config` entrou nessa lista em 16/09 por um motivo **diferente dos outros**: ali não é dado chegando sozinho, é gente editando. `launch_config` é preenchida à mão no wizard de Configurações, a qualquer momento e inclusive em lançamento já fechado, e `updated_at` faz parte da resposta do reader — então todo salvamento muda o digest. Congelado por valor, o teste falhava sempre que alguém mexia no wizard (foi o que aconteceu quando a oferta do PI-AGO-26 foi preenchida no meio de uma rodada: mesmas 42 chaves, sha diferente). Nenhuma medição de 15 minutos pega isso — depende de alguém abrir a tela.

### 4. Visual (`-m visual`) — precisa de banco **e** do Chromium do Playwright

`tests/test_visual.py` cobre o buraco que as três camadas acima deixam: um stylesheet que não carregou, um JS que morreu no console ou um accordion que parou de montar **não mudam o status HTTP nem os números**. O smoke vê 200, a caracterização vê os mesmos dados, e a página está crua na tela. Foi essa a lacuna que a extração do CSS/JS do `base.html` (21/09/2026) expôs.

**Não compara pixel** — compara o que o browser *calculou*, pelo mesmo princípio do baseline de caracterização: tokens `--bs-*` resolvidos, geometria de sidebar/main/topbar, contagem dos componentes que o JS monta (chevrons, controles do accordion, `.table-wrap`), as funções globais que cada arquivo de `static/js/` registra, e o console limpo. PNG entre máquinas é flaky por fonte, antialiasing e versão do Chromium; `getComputedStyle` não é. Os screenshots são gravados assim mesmo em `tests/baseline/_visual/` (ignorado pelo git), porque quando cai a primeira pergunta é sempre "como ficou a tela?".

Cobre 12 páginas (uma por trilha do menu, mais debriefing e settings), os 10 temas, o accordion (recolher/expandir/busca) e a abertura do wizard. Não são as 32 páginas de propósito: o que quebra o design system quebra em todas ao mesmo tempo, e cada página custa ~8s.

**Duas armadilhas já pagas**, ambas erro do teste e não do app:

- **`networkidle` não serve aqui.** Exige 500 ms sem nenhum request, e o teste sobe um servidor novo — o cache está sempre frio. `/comparativo` estourava 120s. Usa `load` + espera curta.
- **Procurar botão por texto pega o botão errado.** A sidebar tem um "Recolher menu" que casa com `/Recolher/i` antes do "Recolher" do accordion; o teste acusava um bug de accordion inexistente. Usa `[data-act="collapse"]`/`[data-act="expand"]`.

```bash
# unitários (CI, sem banco)
python -m pytest tests/ -m "not smoke and not caracterizacao and not visual"

# antes de refatorar: grava a foto do comportamento atual
ATUALIZAR_BASELINE=1 python -m pytest tests/test_caracterizacao_readers.py -m caracterizacao

# depois de refatorar: confere que nada mudou
python -m pytest tests/test_caracterizacao_readers.py -m caracterizacao

# mesma ideia, do lado da tela (precisa do Chromium: playwright install chromium)
ATUALIZAR_VISUAL=1 python -m pytest tests/test_visual.py -m visual
python -m pytest tests/test_visual.py -m visual
```

> ⚠️ **`ATUALIZAR_BASELINE=1` só vale na suíte inteira.** Escopado em alguns test ids, ele reescreve o arquivo do lançamento **apenas com as chaves daqueles testes** e apaga as dos outros readers — regravar só `read_launch_config` de dois lançamentos custou 2.655 linhas de baseline. Se precisar atualizar um reader só, extraia a entrada nova, restaure o arquivo e aplique a chave à mão. E restaure com **cópia de backup**, não com `git checkout -- a b c`: basta um dos caminhos não estar versionado pra ele abortar sem reverter nada (silenciosamente, se o stderr estiver descartado).

---

## Python 3.14 no servidor e pandas travado (2026-11-26)

O container passou de `python:3.10-slim` para **`python:3.14-slim`**, a mesma versão da máquina de desenvolvimento, e o CI (`.github/workflows/ci.yml`) foi junto para 3.14. No `requirements.txt`, **`pandas==3.0.3` e `numpy==2.5.1`** ficaram travados (antes `pandas>=2.0`).

**Por quê:** com `pandas>=2.0` o servidor em 3.10 instalava um pandas 2.x, enquanto o local rodava o 3.x. Uma conta que passava nos testes daqui podia quebrar em produção, e foi o que aconteceu com o debriefing da BV-26. Fixar só o pandas 3 não dava: ele exige Python ≥ 3.11, e o build quebraria no 3.10.

**Conferido antes do deploy (26/11/26):** todas as 80 dependências do `requirements.txt` têm wheel pronta para Linux + CPython 3.14 (`pip download --platform manylinux... --python-version 3.14 --only-binary=:all:`), então o build não compila nada; a suíte do CI (`-m "not smoke and not visual"`, banco falso) roda local no mesmo Python/pandas/numpy. **Subir pandas ou numpy:** trocar no `requirements.txt`, rodar os testes local e esperar o CI. **Trocar o Python:** Dockerfile e `ci.yml` juntos.

## Rodar os testes escrevia no banco de producao (2026-09-16)

`PRE_WARM_CACHE` vem **ligado por padrao** (`os.environ.get("PRE_WARM_CACHE", "true")`). O aquecimento sobe junto com o app, no evento de startup do FastAPI, e grava `debriefing_snapshot` — tabela do banco analytics, que **nao** tem guard de somente-leitura (o guard existe so no banco operacional e cobre duas tabelas: `tmb_clean_oficial` e `hotmart_clean_oficial`).

`tests/test_frontend_smoke.py` carrega o `.env` real e usa `TestClient(app)` como context manager, o que dispara esse startup. Resultado: **rodar a suite de fumaca reescrevia os snapshots de producao** com o codigo do checkout. Os testes de caracterizacao ja desligavam; o de fumaca nao.

Corrigido com `os.environ["PRE_WARM_CACHE"] = "false"` antes de importar `frontend.app`. Efeito colateral bom: `/debriefing` passa a ser exercitado pelo caminho **ao vivo**, que e onde os 500 aparecem — o caminho do snapshot mascarava erro de template quando o snapshot estava velho.

**O que isso revelou, e continua valendo.** Qualquer processo local com o `.env` de producao escreve nessa tabela sozinho, sem requisicao HTTP nenhuma: basta o app estar de pe. Foi assim que o diagnostico do 500 do `/debriefing` se perdeu — um servidor de desenvolvimento rodando codigo novo gravava snapshots no formato novo enquanto o checkout da investigacao, um commit atras, lia com o template velho.

Das 13 escritas do frontend no banco, **12 exigem acao humana autenticada** (wizard de lancamento, gestao de usuarios, cache de thumbnails). A do snapshot e a unica autonoma — e por isso a unica que vaza de um ambiente para o outro sem ninguem perceber.

**Ao rodar o app localmente contra o `.env` de producao, use `PRE_WARM_CACHE=false`** a menos que queira mesmo regravar os snapshots que todo mundo le.

### Reincidiu no mesmo dia, com três servidores (2026-09-16)

Horas depois, `/debriefing` voltou a dar 500 — e desta vez **ia e voltava sozinho**, o mesmo lançamento alternando entre carregar e quebrar a cada rodada de aquecimento. Havia **três uvicorn de pé ao mesmo tempo** contra o `.env` de produção (portas 8000, 8934 e 8291, subidos às 09:11, 09:55 e 10:15), cada um com uma versão diferente do código congelada em memória. Todos gravando `debriefing_snapshot` a cada ciclo, um por cima do outro. Quem abrisse a página pegava o payload de quem tivesse gravado por último.

O gatilho foi a Saúde do Lançamento 2.0 ter mudado a forma do `dbf` (`saude_pesos` e os `saude_score_*` novos) **sem subir `SNAPSHOT_VERSION`** — exatamente o que o comentário em `frontend/db_readers/debriefing_snapshot.py` já dizia não ser opcional, depois de a mesma coisa ter acontecido entre 04/09 e 15/09. Subido para `7`.

**A lição que faltava no registro anterior:** subir a versão **não conserta um processo já de pé**. O Jinja relê o template do disco a cada request, mas o Python fica congelado em memória — o servidor das 09:11 servia o template novo, que pede `dbf.saude_pesos`, com um código que nunca calcula esse campo. Por isso ele devolvia 500 em `?ao_vivo=1` de forma determinística, mesmo com o banco perfeito. Diagnóstico de 500 no `/debriefing` começa por **quantos processos estão de pé e desde quando**:

```bash
# PowerShell — todo uvicorn vivo, com porta e hora de início
Get-CimInstance Win32_Process -Filter "Name='python.exe'" |
  Where-Object { $_.CommandLine -like '*uvicorn*' } |
  Select-Object ProcessId, CreationDate, CommandLine
```

Um servidor só, reiniciado depois de qualquer mudança no `dbf`.

### O escritor que não estava nesta máquina — a tabela virou monotônica (2026-09-16)

Com um único servidor local de pé, a tabela continuou voltando inteira para a versão 6 a cada ~30 min: uma varredura sequencial pelos 9 lançamentos, o intervalo do `PRE_WARM_INTERVAL_MIN`. Não era processo local (varredura de `Win32_Process` mostrava só um uvicorn) e não era deploy remoto (`FRONTEND_URL` aponta pra `127.0.0.1`, não há servidor de produção). Era **outra máquina com o `.env` de produção e um checkout antigo** — e não deu pra identificar qual: o tráfego do app passa pelo Supavisor, então `pg_stat_activity.client_addr` devolve o endereço do pooler, não o do cliente.

Enquanto isso durou, a página ficava **correta e lenta**: o leitor descartava o payload de versão diferente e recalculava ao vivo, 25-80s por lançamento em vez de 0,2s.

Duas mudanças fecham esse buraco, independentemente de quem seja o escritor:

1. **`write_snapshot` não rebaixa mais a versão.** O `ON CONFLICT DO UPDATE` ganhou `WHERE COALESCE((debriefing_snapshot.payload->>'_version')::int, 0) <= :versao`, então um processo com código antigo simplesmente não grava por cima de um snapshot mais novo — o upsert vira no-op e o processo loga que *ele* é o desatualizado. Regravação na mesma versão (o refresh normal) e subida de versão seguem funcionando. **Preço:** rollback de propósito pra uma versão anterior não consegue regravar; nesse caso, apagar as linhas da tabela.
2. **Todo snapshot carrega `_writer`** (`hostname#pid`). Da próxima vez, descobrir a origem é uma consulta:
   ```sql
   SELECT lancamento_codigo, payload->>'_version', payload->>'_writer', computed_at
   FROM debriefing_snapshot ORDER BY computed_at DESC;
   ```

Desfecho do dia: depois do push da versão 7, as escritas de fora passaram a sair como v7 — a outra máquina atualizou. O que a sobrevivência dessa tabela não pode depender é disso acontecer.

---

## A rede congelou o bug que existia para pegar (2026-09-16)

O erro mais caro desta refatoracao, e vale escrito por inteiro porque o mecanismo se repete.

**O bug.** `attribution.py` e `orcamento.py` importavam `_categorize_campaign` de `ads_meta` e `ads_google` **dentro de funcoes** (import diferido, para quebrar ciclo). Ao extrair a classificacao para `nomenclatura.py`, a funcao saiu daqueles modulos e os 6 pontos de import ficaram apontando para o vazio. Import dentro de funcao so falha quando a funcao roda — nao no import do modulo, nao na coleta do pytest, nao numa varredura de imports de topo.

Resultado: o bloco "Atribuicao" do dashboard falhava nos 11 lancamentos com Active Campaign, mostrando "Falha ao carregar: Atribuicao. Os totais desta pagina podem estar incompletos." Quem achou foi o usuario, olhando a tela.

**Por que a rede nao pegou — o que importa de verdade.** O teste captura excecao e a registra como resultado (`{"__excecao__": ...}`), porque excecao tambem e comportamento. Mas o baseline foi **gerado com o codigo ja quebrado**: o ImportError virou o valor esperado. Todas as verificacoes seguintes compararam excecao com excecao e passaram. A rede aprovou, repetidamente, exatamente o bug que existia para pegar.

**As tres correcoes:**

1. Os 6 imports apontam para `nomenclatura` (assinaturas identicas, so mudou nome e modulo).
2. `caracterizacao_util.recusar_excecao_no_baseline` faz `ATUALIZAR_BASELINE=1` **falhar** quando a saida e uma excecao capturada. Congelar excecao e sempre suspeito; congelar em silencio e o que torna o teste inutil.
3. Varredura de nomes orfaos com `ast` em **todo** o `frontend/`, nao so nos arquivos tocados. Ela achou mais dois quebrados pela mesma refatoracao: `_norm_text` em `criativos.py` e `read_dia1_sales` em `comparativo.py`. Some-se a verificacao de que todos os 86 imports diferidos do `frontend/` resolvem.

**A regra que fica:** ao mover uma funcao de modulo, `grep` pelo nome **em todo o repositorio**, nao so nos arquivos que voce editou — import diferido nao aparece no topo de nada. E antes de gravar baseline, confirme que o codigo esta verde por outro meio; um baseline gerado sobre codigo quebrado e pior que nenhum, porque da a impressao de cobertura.

---

## Os dois modos da rede de caracterização — e qual vale de fato (2026-09-16)

O baseline commitado em `tests/baseline/` **envelhece**, e isso não é defeito: `leads`, `ga4` e `typeform` continuam recebendo linhas pelo sincronismo do Active Campaign e do GA4 mesmo para lançamento encerrado. Um baseline gerado à noite e verificado no dia seguinte acusou 9 readers "divergentes" sem nenhuma mudança de código.

Por isso a rede tem dois modos, e é importante não confundi-los:

**Modo A/B (o que vale para aprovar uma refatoração).** Gera o baseline no código **antigo**, num worktree do commit anterior, e verifica no código novo minutos depois:

```bash
git worktree add "$TEMP/antes" <commit-anterior>
cd "$TEMP/antes" && BASELINE_DIR="$TEMP/base" ATUALIZAR_BASELINE=1     pytest tests/test_caracterizacao_readers.py -m caracterizacao
cd /c/dev/workspace-mmm && BASELINE_DIR="$TEMP/base"     pytest tests/test_caracterizacao_readers.py -m caracterizacao
```

Como as duas leituras acontecem com minutos de diferença, o dado não se move, e **toda** divergência é do código. Foi assim que S10, S11 e S12 foram validadas — e foi assim que o bug das constantes de UF órfãs apareceu.

**Modo tripwire (o baseline commitado).** Serve para acusar mudança acidental no dia a dia. Para os readers que acompanham tabelas vivas ele compara só a forma (`VOLATEIS`), porque comparar valor contra um baseline de ontem só produziria alarme falso.

**A regra:** divergência no baseline commitado é *suspeita*, não veredicto. Antes de tratar como regressão, rode o mesmo reader em dois processos separados — se o digest bate, o código é determinístico e o que mudou foi o dado. Se não bate, achou um bug de ordenação (já aconteceu duas vezes, ver a seção sobre desempate).

---

## A rede de caracterização precisou distinguir rede ruim de regressão (2026-09-16)

Nas primeiras execuções a rede acusou falha três vezes sem que nada tivesse mudado no código. Duas causas, ambas defeito do teste, não do sistema:

**1. Timeout do banco contava como "a saída mudou".** Quando o Supabase fica lento, a consulta estoura o `statement_timeout` e o reader levanta. O teste transformava a exceção em resultado e comparava com o baseline — acusando regressão onde só houve rede ruim. Numa das noites a suíte levou 23 minutos contra os ~5 habituais e 35 testes "falharam".

Agora `caracterizacao_util.e_falha_de_infra` percorre a cadeia de causas (o SQLAlchemy embrulha o erro do psycopg2, e a frase reveladora está duas camadas abaixo) e o teste **pula** quando reconhece falha de acesso — timeout, conexão fechada, sem slot, deadlock. `KeyError` e `AttributeError` continuam sendo falha de verdade: são erros de *como o dado é calculado*, não de *chegar até o dado*.

**2. A comparação por forma trocava de representação sozinha.** `resumir` colapsa um dicionário assim que ele passa de 30 chaves. Um dicionário aninhado que cruzasse esse limiar por dado novo mudava de representação sem nenhuma mudança de código, e o teste acusava "mudou de forma". `_forma` passou a ser deliberadamente raso: nomes dos campos de primeiro nível e a espécie de cada um.

**Por que isso importa mais do que parece:** uma rede que grita lobo deixa de ser consultada, e aí não serve para nada. Se ela vai bloquear um commit, precisa errar para o lado de calar a boca quando o problema não é do código.

---

## S12 — sales.py dividido por plataforma (2026-09-15)

`db_readers/sales.py` tinha 1.341 linhas e misturava a venda do lançamento com o detalhe de cada plataforma. Virou quatro módulos:

| Módulo | Linhas | Responsabilidade |
|---|---|---|
| `sales.py` | ~660 | `read_vendas` (soma Hotmart + TMB na janela do carrinho), consolidado, qualidade por região, dia 1 |
| `hotmart.py` | ~380 | `read_hotmart_details`, `read_hotmart_recompra` |
| `tmb.py` | ~200 | `read_tmb_details`, `read_forma_pagamento_entrada` |
| `_vendas_comum.py` | ~190 | O que os três consultam: `_parcela_unica_info`, `_hm_data_sql`, `_norm_uf`, `_canal_venda`… |

`sales.py` reexporta os outros, então os imports existentes continuam valendo.

`_vendas_comum.py` não é um "utils" genérico: cada peça está ali porque é usada de dois ou três lugares, e duplicá-la faria o número da Hotmart divergir do consolidado. O caso mais sensível é `_parcela_unica_info`, que decide se a linha é venda à vista, parcelada ou assinatura recorrente — critério usado na contagem, no faturamento e no dia 1.

**Um bug meu, pego pela rede.** Na primeira tentativa, `_norm_uf` foi para `_vendas_comum.py` e as constantes que ela usa (`_UF_POR_NOME`, `_UFS_VALIDAS`) ficaram em `sales.py`. O teste de caracterização acusou 35 readers divergentes — `read_vendas` mudava e o erro se propagava para Meta, Google, Hotmart, TMB e dia 1. Sem a rede isso teria ido para produção como estado de comprador errado em relatório de região. A varredura de nomes órfãos com `ast` virou parte do procedimento de qualquer divisão de módulo daqui pra frente.

---

## S11 — attribution.py dividido por responsabilidade (2026-09-15)

`services/attribution.py` tinha 859 linhas e três assuntos diferentes. Virou três módulos:

| Módulo | Linhas | Responsabilidade |
|---|---|---|
| `classificadores.py` | 140 | Funções puras sobre texto de UTM — sem banco, sem estado |
| `attribution.py` | 288 | `_sales_attribution`: casa venda com lead e decide anúncio/campanha/etapa |
| `criativos.py` | 476 | `_creative_overview` e `_creative_insights`: ranking de ADxxx e Validados × Novos |

`attribution.py` reexporta os dois outros, então `from frontend.services.attribution import _creative_overview` — que `core.py` e outros usam há tempo — continua valendo.

**Não confundir `classificadores.py` com `db_readers/nomenclatura.py`.** O segundo lê o padrão de colchetes do nome da campanha na plataforma (`[MA][CAPTAÇÃO][QUENTE]…`); o primeiro trabalha sobre as UTMs que chegam com a venda, onde o texto vem solto e a decisão é por palavra encontrada. São regras diferentes para perguntas diferentes, e é por isso que continuam separadas em vez de unificadas.

**Rede usada:** `tests/test_caracterizacao_servicos.py` (novo) congela a saída de `_sales_attribution`, `_creative_overview` e do contexto do debriefing para PBB-ABR-26 e PI-AGO-26. Foi gravado **antes** da divisão e verificado depois: as três saídas continuaram idênticas. Sem isso, mexer em `_creative_overview` — que carrega as correções sutis de escopo de etapa de 14/09 — seria aposta, não refatoração.

---

## /debriefing em 500 — campo removido do contexto, mantido no template (2026-09-15/16)

**Sintoma:** `/debriefing` (e `?modo=slides`) devolvendo 500 com `UndefinedError: 'dict object' has no attribute 'total_grupos_vip'`.

**Causa real:** o commit `bf8065c` ("Resumo Executivo: Pessoas nos Grupos vira pico; remove Total de Grupos") tirou `total_grupos_normais`/`total_grupos_vip` e os `prev_` correspondentes do `_compute_debriefing_ctx`, e ajustou o primeiro grid de KPIs. Mas o template tinha **dois** blocos citando esses campos: `kpis_gerais` e um segundo, "Grupos WhatsApp — Normal x VIP", que passou despercebido e continuou pedindo `dbf.total_grupos_vip`.

**Correção:** o segundo bloco foi removido por inteiro. Era o que o commit pretendia — os dois cards de "Total" saíram por decisão do usuário (a tabela do Supabase ficava incompleta em alguns lançamentos) e os dois de "Pessoas" já haviam subido para o grid principal, então o bloco era duplicata.

**Por que o diagnóstico demorou.** Um servidor de desenvolvimento rodando na máquina com o código novo já gravava snapshots no formato novo **no banco compartilhado**, enquanto o checkout usado na investigação estava um commit atrás, com o template velho. O sintoma — "o snapshot não tem o campo que o template pede" — parecia guard de versão quebrado, quando era só uma árvore desatualizada lendo snapshot de outra.

**Lição que fica:** um `.env` apontando para o banco compartilhado significa que *qualquer* servidor local escreve em produção-de-fato. Ao investigar divergência entre snapshot e código, confirme primeiro em que commit está o processo que **escreveu** o snapshot, não só o que o lê.

**`SNAPSHOT_VERSION` foi para 6 assim mesmo**, e continua valendo: `bf8065c` mudou o *significado* de `pessoas_grupos_*` (passou a ser o pico histórico, não o número atual). Sem o bump, os snapshots v5 seguiriam válidos e o dashboard mostraria a semântica antiga até o aquecimento seguinte. A regra não muda: mexeu nos campos que o template consome do `dbf`, sobe `SNAPSHOT_VERSION` no mesmo commit.

---

## Ordem não determinística em listas ordenadas por contagem (2026-09-15)

**Sintoma:** dois downloads de `/api/caminho-comprador.csv` do mesmo lançamento, sem nenhum dado novo no meio, saíam com as linhas em ordem diferente — e portanto pareciam ter mudado. A tabela do Debriefing embaralhava pelo mesmo motivo a cada reinício do servidor.

**Causa:** `read_caminho_comprador` monta as linhas iterando `buyers`, que é um `set` de e-mails. O Python aleatoriza o hash de string a cada processo, então a ordem de iteração muda. Existia um `rows.sort(key=receita, reverse=True)`, mas ele **não é uma ordem total**: como o preço do produto é o mesmo para quase todo mundo, a maioria das linhas empata em receita, e `sort` é estável — ou seja, preserva entre os empatados exatamente a ordem arbitrária do set.

**Correção:** desempate explícito por e-mail, `rows.sort(key=lambda r: (-r["receita"], r["email"]))`. Não muda nenhum valor, só torna a ordem reprodutível.

**Como apareceu:** os testes de caracterização (ver seção Testes) acusaram este reader como o único divergente entre o código antes e depois de S10. A investigação mostrou que o código **antigo** também divergia de si mesmo entre duas execuções — era defeito pré-existente, não regressão da refatoração.

### O mesmo defeito em `read_hotmart_recompra`

`por_meio` (Boleto / Pix / Cartão / TMB, na recompra) é montado iterando um `set` de e-mails e ordenado só por `qtd`. Com "Boleto" e "Pix" empatados em 1, os dois trocavam de posição entre dois carregamentos da página. Corrigido com o mesmo desempate: `key=lambda x: (-x["qtd"], x["meio"])`.

### A regra

**Ordenação por contagem ou por valor precisa de critério de desempate.** `sorted`/`sort_values` são estáveis, ou seja, preservam entre os empatados a ordem em que os itens chegaram — e quando essa ordem veio de iterar um `set` ou um `dict` montado a partir de um `set`, ela muda a cada processo, porque o Python aleatoriza o hash de string. Empate é a regra, não a exceção: preço igual, contagem 1, mesma data.

Os dois casos foram achados pelos testes de caracterização, que comparam o resultado inteiro por digest — nenhum apareceria numa conferência visual do dashboard.

---

## Bugs Corrigidos (2026-06-25)

### `SyntaxError` no parâmetro array da query TMB
**Causa:** A query `_query_tmb` em `frontend/database_reader.py` usava `ANY(:product_ids::int[])` com SQLAlchemy `text()`. O parser de parâmetros do SQLAlchemy não consegue separar `:product_ids` do `::int[]` que vem imediatamente após — o parâmetro permanecia literal no SQL e o PostgreSQL recebia `:product_ids::int[]` como texto puro, causando `SyntaxError`.

**Fix:** Substituído por f-string formatando os IDs diretamente no SQL: `ANY(ARRAY[{ids_literal}]::int[])`. Seguro contra injection porque cada valor passa por `int()` antes da interpolação. Padrão alinhado com a query equivalente do Hotmart.

**Localização:** à época `frontend/database_reader.py`, função `_query_tmb`; hoje `frontend/db_readers/sales.py`.

---

### Internal Server Error por falhas no banco de dados (sessão 2026-06-25 #2)

Múltiplos problemas encadeados que causavam 500 em todas as páginas.

#### 1. Supabase circuit breaker (ECIRCUITBREAKER)
**Causa:** Senha expirada no `.env` — o Supabase bloqueia o projeto após muitas falhas de autenticação consecutivas.  
**Fix:** Credenciais atualizadas para o formato Session Pooler (IPv4-compatível, recomendado para ambientes sem IPv6 nativo):
```
postgresql://postgres.<project_ref>:<senha>@aws-<n>-<region>.pooler.supabase.com:5432/postgres
```
O Session Pooler usa senha gerenciada separadamente do banco (não expira da mesma forma que a senha de banco direto).

#### 2. `SUPABASE_DB_URL` com formato inválido
**Causa:** A variável continha apenas o hostname (`db.xxx.supabase.co`) sem protocolo, usuário ou senha — provavelmente copiada errada de uma tela anterior.  
**Fix:** Substituída pela string completa de conexão do Session Pooler.

#### 3. `read_launch_config` sem tratamento de erro
**Causa:** A função não tinha `try/except` — qualquer falha de conexão ao banco operacional propagava como 500.  
**Fix:** Envolvida em `try/except Exception` retornando `{}` em caso de falha, com `logger.warning`.  
**Localização:** à época `frontend/database_reader.py`; hoje `frontend/db_readers/launches.py::read_launch_config`.

#### 4. `_fetch_all_data` propagando exceções pelo `asyncio.gather`
**Causa:** As corrotinas `f_vendas`, `f_hm`, `f_tmb`, `f_vc` não tinham `try/except` — uma falha em qualquer uma delas cancelava o gather inteiro e causava 500.  
**Fix:** Cada corrotina envolvida em `try/except Exception` retornando `None` em caso de falha.  
**Localização:** `frontend/core.py`, função `_fetch_all_data`.

#### 5. ETL escrevendo vendas no banco analytics (errado)
**Causa:** `etl/db.py` só tinha `get_engine()` (banco analytics). O `etl/import_vendas.py` usava essa engine, mas `hotmart_clean_oficial` e `tmb_clean_oficial` ficam no banco operacional (`SUPABASE_USERS_URL`).  
**Fix:** Adicionada `get_users_engine()` em `etl/db.py`; `import_vendas.py` alterado para usá-la.  
O ETL foi re-rodado para PBB-JUN-26: 536 Hotmart + 307 TMB importados corretamente.

#### 6. `hotmart_receita: nan` no PBB-JUN-26
**Causa:** A coluna `faturamento_liquido` estava NULL no banco (dados importados no banco errado antes da correção). `float(nan or 0.0)` em Python retorna `nan`, não `0.0` — o `or` não funciona com NaN.  
**Fix:** Fallback explícito com verificação `pd.isna()`:
```python
valor = _hm_val(row.get("faturamento_liquido")) \
     or _hm_val(row.get("valor_de_compra_sem_impostos")) \
     or 0.0
```
**Localização:** à época `frontend/database_reader.py`; hoje `frontend/db_readers/sales.py::read_vendas`.

#### 7. TMB retornando 0 vendas para PBB-JUN-26
**Causa:** Três problemas encadeados:

**a) Fallback lógica errada**  
`_query_tmb(use_ids=True)` retornava 0 porque os rows importados tinham `lancamento_id=NULL`. O fallback para produto+data só corria quando `tmb_ids` estava vazio — nunca rodava quando `tmb_ids=['29396']`.  
**Fix:** Fallback agora sempre corre quando a query retorna 0, independente de `tmb_ids`:
```python
# antes:
if tmb_df.empty and not tmb_ids:
    tmb_df = _query_tmb(False)
# depois:
if tmb_df.empty:
    tmb_df = _query_tmb(False)
```

**b) ETL não populava `lancamento_id` ao importar TMB**  
O `import_vendas.py` não lia o `launch_config` para obter o ID do produto TMB, deixando `lancamento_id=NULL` em todos os rows importados.  
**Fix:** Antes de importar cada lançamento, o script consulta `launch_config.tmb_produto_ids` e popula `lancamento_id` no DataFrame antes do `to_sql`.

**c) Parse de `tmb_produto_ids` (tipo `text[]` no PostgreSQL)**  
A coluna `tmb_produto_ids` é `text[]` no PostgreSQL — SQLAlchemy devolve uma `list` Python, não uma string. O parse original usava `str(val).split(',')` que transformava `['29396']` em `"['29396']"` e falhava no `int()`.  
**Fix:** Verificação de tipo antes do parse:
```python
ids_val = cfg_row[0]  # já é list Python
if isinstance(ids_val, list):
    first = ids_val[0] if ids_val else None
else:
    first = str(ids_val).strip().strip("[]'\"")
tmb_lancamento_id = int(first) if first else None
```

**Resultado final PBB-JUN-26:** `tmb_vendas=307`, `tmb_receita=R$568.101`, total `R$1.189.584`.

---

## Bugs Corrigidos (2026-06-24)

### `DatetimeFieldOverflow` no Hotmart e TMB
**Causa:** Campos de data (`data_da_transacao`, `confirmacao_do_pagamento`, `data_efetivado`) às vezes contêm Unix timestamps em milissegundos (ex: `"1781788622000"`). O `CASE WHEN` original só tratava `DD/MM/YYYY` e caía no `::timestamptz::date` genérico, que explode com valores numéricos grandes.

**Fix:** Adicionado WHEN intermediário com regex `^\d{10,13}$` que converte via `to_timestamp(valor_ms / 1000)::date` antes de tentar o cast genérico. Aplicado em 4 queries (2 Hotmart + 2 TMB).

---

## Venda por versão de landing page — `ad_copy_textos` como ponte (2026-09-19)

Seção "Páginas de Captura — Venda por Versão" no `/debriefing` (Captação). Responde "qual versão da LP vende mais barato", que a seção vizinha ("Landing Pages que Mais Converteram") não alcança: aquela vem do GA4, que é anônimo — sabe sessão e evento, nunca venda.

**A versão não está em nenhuma UTM, e não dá pra colocar.** Os cinco campos já carregam lançamento (`utm_campaign`), público (`utm_content` → `view_atribuicao_publicos`) e `ADxxx` (`utm_term` → `view_atribuicao`); sobrescrever qualquer um quebra uma view.

**A ponte é o anúncio.** `etl_copy_meta.py`/`etl_copy_google.py` já ingerem o link de destino de cada anúncio em `ad_copy_textos` (`campo='link'`), e a versão está no slug da URL. Como a atribuição já casa comprador→lead→`ADxxx`, a cadeia fecha sozinha:

```
venda → lead (e-mail/telefone) → utm_term (ADxxx) → ad_copy_textos.campo='link' → slug → versão
```

| peça | papel |
|---|---|
| `frontend/db_readers/landing_pages.py::read_versao_lp_por_ad` | `ADxxx` → `{versao, path, ambiguo}` |
| `frontend/services/debriefing.py::_paginas_captura_venda` | agrega por versão e cruza com venda |
| `frontend/db_readers/ga4.py::_versao_da_pagina` | parser da versão, compartilhado com o GA4 |

### Três coisas que a tabela deliberadamente NÃO faz

1. **Não usa o investimento total do anúncio.** Gasto/leads/vendas saem de `creative_data["rows"]`, que já é escopado em Captação. Somar verba de Pré-Quali/Remarketing em cima de venda de Captação infla o ROAS — mesma armadilha já documentada em `_creative_overview`.
2. **Não chuta anúncio ambíguo.** Um anúncio pode apontar pra várias LPs ao mesmo tempo (Google com vários `final_urls`, carrossel Meta com link por card). Esses vão pro bloco `nao_atribuido`, nunca pra uma versão. No PES-SET-26 são 26 anúncios / R$ 235 mil — 37% da verba de captação.
3. **Não confunde "sem link" com "não tem link".** `ADxxx` que só existe na UTM, com gasto casado no nível da campanha do Google, ganhou a flag `sem_ad_na_plataforma` em `_creative_overview` e vai pra um bucket próprio. Sem isso a nota da página mandaria rodar o ETL de copy pra resolver R$ 110 mil que o ETL não resolveria — uma campanha inteira não tem destino único por natureza.

### Limites conhecidos

`ad_copy_textos` guarda o link **atual** do anúncio, sem histórico: LP trocada no meio do voo faz o período anterior aparecer com a página nova. E só existe link para lançamento em que os ETLs de copy rodaram. Fechar 100% (incluindo orgânico e e-mail, que não têm `ADxxx`) exige marcação nascida na própria LP — plano em [[PLANO_VERSAO_LANDING_PAGE]].

**Criativo dinâmico (2026-12-03):** em anúncio Meta com `asset_feed_spec` o link fica em `asset_feed_spec.link_urls[].website_url`, não em `object_story_spec`. Até esta data `etl_copy_meta.py` não lia esse campo, e esses anúncios caíam em "sem link" (PI-NOV-26: 9 anúncios, R$ 159 mil, 20% da verba de captação). Agora o link entra com `ordem` 1..N, uma por variação. Lançamentos antigos só ganham o link se o ETL de copy rodar de novo para eles.

## Legendas dos criativos — `ad_transcricoes` (2026-09-17)

Base da página "Análise de Copys". Ingere `analises/[LANCAMENTO]/Legendas/*.txt` (transcrição falada de cada `ADxxx`, com minutagem) para três tabelas no banco de analytics, mais a view `view_copy_performance`.

```bash
python etl/etl_legendas.py --launch PES-SET-26            # uma pasta
python etl/etl_legendas.py --all                          # varre analises/*/Legendas/
python etl/etl_legendas.py --launch PES-SET-26 --dry-run  # parseia e relata, sem gravar
```

Fica **fora do `scheduler.py`** de propósito: legenda não muda de hora em hora.

| tabela | granularidade | para quê |
|---|---|---|
| `ad_transcricoes` | um registro por bloco `--- Fonte: ---` | texto completo, busca full-text em português, `roteiro_hash`, `fonte_tipo`, `is_canonica` |
| `ad_transcricao_linhas` | uma linha por fala com timestamp | a minutagem: `t_ini_seg`, `t_fim_seg`, `quartil`, `falante` |
| `ad_copy_atributos` | EAV `(dimensao, valor)` por `ADxxx` | classificação do copy; `origem='humano'` nunca é sobrescrita pelo ETL |

### O que a `hook_confiavel` protege

Levantamento do PES-SET-26 (33 arquivos): **só 9 são transcrição do corte final publicado**. 20 são material bruto de câmera e 4 são estáticos sem fala. Nos brutos a minutagem **não é a do anúncio** — em `AD269` os três blocos abrem todos em `[00:00]` com falas diferentes (um por ator), e `AD247` tem 299s de filmagem crua com takes descartados para um anúncio de ~60s.

`hook_rate` (3s) continua confiável porque vem da plataforma. O **texto** desses 3 segundos, não. Por isso só `fonte_tipo='corte_final'` recebe `hook_confiavel=True`, e **toda análise temporal (gancho, quartil, segundo do CTA) tem que filtrar por essa coluna** — senão mede texto que nunca foi ao ar.

Decisão de 17/09/26: não reconstruir a timeline dos brutos. Eles entram para texto, busca e classificação, e ficam fora da análise temporal. Nos lançamentos novos, o caminho é transcrever o corte final desde o começo.

### Vendas não entram na view

`view_copy_performance` junta só gasto e métricas de vídeo. As vendas moram no banco operacional e `view_atribuicao` subestima gravemente — a página junta vendas em Python, via `frontend/services/criativos.py::_creative_overview`, como o resto do sistema.

Plano completo: [[PLANO_ANALISE_COPYS]].

---

## Desligamento do Typeform e sistema de pesquisa interno (2026-08-31)

A conta do Typeform foi cancelada; `frontend/db_readers/typeform.py` não chama mais nenhuma API do Typeform. Detalhes completos (schema das tabelas de backup, schema do sistema de pesquisa interno, o que mudou em cada função) estão em `docs/sistema/METODOLOGIA_EXTRACAO_DADOS.md` (seção 10). Resumo pro contexto de arquitetura:

- **`_get_typeform_forms()` / `_get_typeform_fields()`** — form_id→título agora vem das tabelas `typeform_forms`/`typeform_forms_2` (backup no Supabase); field_id→título da pergunta não tem backup e retorna vazio (gap conhecido, sem solução).
- **`_tf_source()`** — nova função que faz `UNION ALL` de `typeform_respostas` + `typeform_respostas_backup` + `typeform_respostas_backup_2`, deduplicado por `response_id`, com o filtro (form_id/período) empurrado pra dentro de cada branch do UNION por performance.
- **Sistema de pesquisa interno** (tabelas `formularios`/`perguntas`/`submissoes`/`respostas`, fora do `etl/`) — substituiu o Typeform a partir do `PBB-AGO-26`. Novas funções `_resolve_novo_sistema_formulario_ids`, `_read_novo_sistema_respostas`, `_read_novo_sistema_emails` convertem esse schema normalizado pro mesmo formato tabular que o Typeform produzia; as 4 funções públicas do módulo (`read_typeform_count`, `read_typeform`, `read_perfil_por_anuncio`, `read_pesquisa_engajamento`) combinam as duas fontes por e-mail, então cada lançamento usa a fonte certa automaticamente.
- **`etl/run_all.py`** — `typeform` removido do dict `scripts` de `run_api_mode`; `scheduler.py` não roda mais `etl_typeform.py` a cada 30 min.

**Renomeação da UI (2026-08-31):** como a página agora cobre Typeform (legado) + sistema de pesquisa interno, a nomenclatura visível trocou de "Typeform" para "Pesquisas" em todo o sistema — menu lateral, título da página, KPIs e textos em `index.html`, `criativos.html`, `vendas.html`, `comparativo-v1-v2`. A rota mudou de `/typeform` para `/pesquisas`; `/typeform` continua existindo como redirect 307 pra `/pesquisas` (link legado). O template foi renomeado de `typeform.html` para `pesquisas.html`. Nomes internos de código (arquivo `frontend/db_readers/typeform.py`, funções `read_typeform*`, tabelas `typeform_*`) **não** foram renomeados — são detalhes de implementação, não nomenclatura visível ao usuário.

### /pesquisas sem venda mostrava só o total (2026-10-23)

Todos os blocos de perfil da página (`read_typeform`) eram **compradores × não compradores**: `comp_ncomp_distribution` devolve `{}` quando não há comprador. Antes do carrinho abrir (caso do PI-NOV-26 em 23/10: 373 respondentes, 0 vendas, carrinho 19/11) a página só exibia o número de preenchimentos, embora as 20 perguntas estivessem no banco.

- `TypeformSummary.respostas_gerais` — distribuição de **cada pergunta de múltipla escolha** do sistema novo entre todos os respondentes (e `pct_comp` entre compradores, quando há venda). As opções vêm de `perguntas.configuracao->'opcoes'` (`_read_novo_sistema_perguntas_escolha`), na ordem do formulário; seleção múltipla (`max_selecoes > 1`) casa a opção inteira entre os separadores `", "` da materialização. Estado fica de fora (já tem Top Estados); texto livre também. Só sistema novo: lançamento do Typeform legado não ganha o bloco.
- `pesquisas.html` — novo bloco "Respostas da Pesquisa — Todos os Respondentes" (mesmo dia, 2ª versão: cartões `.rg-*` com barras horizontais em colunas CSS, não `<table>`. Tabela com mais de 5 linhas ganha filtro e download do `tabelas.js`, que aqui não fazem sentido. Com venda, cada opção ganha uma 2ª barra verde, a dos compradores); o bloco "Perfil Demográfico — Compradores vs Não Compradores" só aparece com `tf_compras > 0`.
- **Obstáculos (mesmo dia):** a tabela usava uma lista fixa de 9 dificuldades herdada do Typeform. Na pesquisa interna ela mostrava 0% para opção que o formulário não tem ("Sem dinheiro" no PES-NOV-26) e ignorava a que ele tem ("Estou velho para começar..."). Agora, quando há pergunta de preocupações no formulário, as linhas vêm das opções dele; a opção que casa com um padrão da lista fixa mantém o rótulo curto (os insights de IA e os ganchos de copy leem por ele). Essa pergunta sai do grid geral para não repetir. Layout: `.pbar-wrap` com valor de largura fixa (barras alinhadas), colunas fixas, espaçamento em `var(--s*)`; sem venda vira uma coluna só, "% dos respondentes".
- **Funil de respondentes (mesmo dia):** o funil próprio da página (`.tf-funnel-*`, blocos de 110px que não se encaixavam, ~560px) foi refeito em `.pf-*`, no padrão de funnel chart do AntV/MUI. As faixas formam um funil contínuo e centralizado (a base de cada uma é o topo da seguinte, via `clip-path` com `--topo/--base`), com o valor dentro e centralizado para a borda inclinada não cortar o texto. Layout (pedido do usuário): 70% à esquerda com o cartão da etapa e o % da etapa anterior; funil nos 30% da direita. Cores: `--bs-accent` escurecendo por etapa (`color-mix` com `--bs-ink`) e compradores em `--bs-success`. A etapa "respostas enviadas" só aparece quando há repetidas; sem venda, compradores mostra "—". Uma tentativa intermediária com o `.funil-step` do /funil foi descartada: o texto encostava na borda e os cartões sumiam. O cruzamento com o CRM continua só por e-mail: em 23/10 o telefone casaria mais 12 respondentes no PES-NOV-26 e 26 no PI-NOV-26. Não foi implementado.


## Calendário de lançamentos — fonte das datas-padrão (2026-09-14)

`frontend/calendar_parser.py::parse_calendar` extrai, por lançamento, o início/fim de cada etapa (pré-quali, captação, depoimento, aulas, carrinho) direto do HTML do calendário. É o que alimenta `_compute_launch_defaults` em `core.py`, ou seja, os valores que o wizard de lançamento sugere.

**Local canônico:** `analises/calendario/SISTEMA_CALENDARIO_2026.html`, junto dos CSVs de consulta (`BASE_CONSULTA_CALENDARIO_2026*.csv`). Fica sob `analises/` de propósito — é a pasta montada como estático em `/analises` (desde 21/09/2026 há também `/static`, para o CSS/JS do design system — ver a seção do fim), então a mesma cópia serve o parser, os relatórios v1 (que linkam `../calendario/...`) e o navegador. Os dois CSVs têm exceção no `.gitignore`, que por padrão ignora `analises/**/*.csv`.

**Armadilha já materializada:** o parser varre apenas `analises/`. Enquanto o HTML esteve em `frontend/static/calendario/` (pasta que **não** é montada), `parse_calendar` caiu em `get_static_fallback_bounds()` — datas chumbadas no código — **sem logar nada**. As datas gerais batiam, mas o fallback devolve `stages: {}`, então a Captação virava o range inteiro do lançamento e pré-quali/carrinho/evento voltavam `None`. Corrigido em 2026-09-14: arquivo movido pro local canônico e o fallback agora emite `logger.warning`.

**Duas fontes, papeis diferentes:** o HTML do calendário é o *planejado* (sugestão de datas); `launch_config` (banco operacional) é o *configurado*. Quando divergirem, `launch_config` manda. Na mesma correção o calendário ainda trazia o `PBB-AGO-26` sob o código antigo `PBB-OUT-26` com datas de set/out; código e as 5 etapas foram realinhados com o `launch_config`.

**Segunda ocorrência do mesmo caminho quebrado (2026-09-16):** a correção acima trocou o caminho lido por `calendar_parser.py` (sugestão de datas do wizard), mas `frontend/routes/analytics.py:: _load_calendario_assets` — usado só pela página `/calendario` pra reaproveitar o CSS/JS do HTML legado (métricas, chips, tabelas) — continuou apontando pra `frontend/static/calendario/`, que já não existia. O `try/except` engolia o erro e a página rodava sem esse CSS, silenciosamente, por 2 dias. Corrigido pro mesmo caminho canônico (`analises/calendario/`).

## Calendário — linha do tempo editável (vis-timeline, 2026-09-16)

A página `/calendario` ganhou uma visualização tipo Gantt em cima das duas tabelas existentes (mantidas como estão): 1 linha por lançamento, 1 barra por etapa. Biblioteca [vis-timeline](https://github.com/visjs/vis-timeline) (MIT/Apache-2.0, via CDN jsdelivr, sem build step — mesmo padrão do Chart.js/Tabler Icons já usados no resto do sistema).

`frontend/services/calendario.py::_build_timeline` monta os dados: um `group` por lançamento, um `item` por etapa. Etapa sem data vira um item "fantasma" (`ghost: true`, barra tracejada, posicionada logo após a última etapa conhecida daquele lançamento) — arrastar/redimensionar qualquer barra (real ou fantasma) chama `POST /api/launch-config/{code}` só com as 2 colunas daquela etapa. Esse endpoint já existia pro wizard de Configurações, já faz upsert parcial (não sobrescreve o resto da config) e já é role-guardado (`admin`/`analista`/`trafego`); a linha do tempo não precisou de endpoint novo. Quem não tem esses papéis vê a régua em modo leitura (a trava real é no servidor; o client só evita mostrar um arrastar que ia falhar).

Datas: o servidor manda `"YYYY-MM-DD"` (sem hora); o JS converte pra `Date` local explícito antes de qualquer coisa (`localDateFromIso`), nunca deixa o parser de string do vis-timeline decidir — uma string ISO sem timezone é interpretada como UTC meia-noite, que em fuso negativo (BR) vira o dia anterior na hora local. Salvar recarrega a página inteira em vez de tentar sincronizar o estado client-side — mais simples, e garante que status/métricas recalculados batem com o banco.

**Padrão visual + grade de mês (2026-09-16):** a página parou de depender do CSS/JS extraído do HTML estático (`cal_styles`/`cal_script`, `_load_calendario_assets` em `analytics.py` — removido) e passou a usar os tokens `--bs-*` como o resto do sistema, acompanhando tema. Ganhou também um toggle "Linha do Tempo" / "Calendário": a segunda opção é uma grade de mês nova (navegação anterior/próximo/hoje), só leitura — mostra as etapas já datadas num grid de dias; editar continua sendo exclusivo da Linha do Tempo (arrastar uma barra). As duas visões e as duas tabelas de baixo (Pipeline Completo / Agenda por Lançamento) reaproveitam o mesmo `cal.timeline_items`.

**Refatoração de layout pro padrão do sistema (2026-09-18):** a página ainda usava componentes locais reimplementando coisa que já existe compartilhada — trocado por `.wrap`/`.hdr` (cabeçalho sticky padrão, no lugar de `.container`/`.header` própria sem sticky nenhum), `.tp-kpi-grid`/ `.tp-kpi` (cards de métrica, mesmo componente do dashboard), `.note.warning` (existia em `base.html`, a página reimplementava do zero) e `.bs-pill.accent/info/success/danger` (no lugar de 6 variantes de `.tag` próprias). "Pipeline Completo de Lançamentos" e "Agenda Por Lançamento" viram `.section`/`.section-title` de verdade — ganham recolher/reordenar/ocultar como qualquer tabela grande do sistema. A Linha do Tempo/toggle Calendário ficam de propósito FORA do accordion genérico (`.cal-h2` imita o visual sem usar a classe `.section-title`): o vis-timeline calcula a largura só na primeira renderização, e recolher via `display:none` sem um redraw manual deixaria a régua em branco ao expandir de novo. `.launch-name`/`.project-badge`/`.chip`/`.stage` seguem locais — cores por produto/etapa não têm componente compartilhado equivalente.

## Documentação como sistema (2026-09-14)

**Navegação da performance (2026-09-29):** cada lançamento tem um hub — o diário `MUDANCAS_<LANÇAMENTO>` — com uma linha 🧭 logo abaixo do título listando os docs da pasta, o lançamento anterior/seguinte do mesmo produto e as referências fixas (`REGRAS_DECISAO`, `MANUAL_OPERACAO_ADS`, `FECHAMENTO_LANCAMENTO`). Todo doc da pasta tem o hub em `relacionados`. O `INDICE_PERFORMANCE` abre com a tabela "quero saber X → abra Y" e lista os lançamentos por produto. Doc novo de lançamento: pôr o hub nos `relacionados` e o doc na linha 🧭 do hub.

`docs/` deixou de ser uma pasta de arquivos soltos e virou um vault com roteamento, para que nem pessoa nem agente precise ler tudo para achar uma coisa. Três camadas:

1. **Frontmatter em todo `.md`** — `titulo`, `area`, `status`, `atualizado` e `responde` (as perguntas que aquele doc responde). É o índice legivel por máquina: dá para varrer o vault inteiro lendo 14 linhas por arquivo (~570 linhas) em vez das ~6.700 linhas de conteúdo.
2. **Mapa de roteamento** em `docs/README.md`, uma tabela `pergunta -> doc` **gerada** a partir desses `responde`. Não editar à mão.
3. **Validador** `scripts/check_docs.py` — confere frontmatter obrigatório, nomes únicos no vault, wikilinks quebrados e se todo doc é alcançável a partir do README; com `--atualizar-mapa` regenera a tabela. Saída diferente de zero = build quebrado.

```bash
python scripts/check_docs.py --atualizar-mapa
```

**Restrições que isso impõe:** nome de arquivo único no vault (o `[[link]]` do Obsidian resolve por nome, não por caminho) e sem `[`/`]` no nome — colchete quebra a sintaxe do wikilink; foi por isso que `VERIFICACAO_GOOGLE_ADS_[PES-JAN-26].md` precisou ser renomeado.

**`docs/performance` e `docs/marketing` moram no `brabo-brain` (10/11/26).**

- **O que são:** as duas pastas são **junções do Windows** (`mklink /J`) para `C:\dev\brabo-brain\performance` e `\marketing`. O `brabo-brain` é o repositório **privado** `trafego4-baboconcursos/brabo-brain`, compartilhado com o marketing e o operacional.
- **Por quê:** o Brabo Analytics é público, e `docs/performance` não tinha backup (existia só nesta máquina).
- **O que muda e o que não muda:**
  - Os caminhos continuam os mesmos para `scripts/eventos.py`, `scripts/ads/documento_*.py`, `etl/*` e para o vault.
  - O `os.walk` do `check_docs.py` atravessa a junção: conferido em 10/11/26, contagem igual antes e depois.
  - O git daqui nunca vê o conteúdo, porque `docs/*` é ignorado.
- **Área nova no validador:** `marketing` foi adicionada às `AREAS` do `check_docs.py`.
- **Pegadinha:** a junção mostra o branch que estiver checado no clone do `brabo-brain`, que deve ficar sempre na `main`.
- **Onde estão o desenho e o plano:** `IDEIA_PROJETO_INTERNO_EQUIPE` e `PLANO_IMPLEMENTACAO_BRABO_BRAIN`.

As regras de onde escrever cada tipo de registro estão em `CLAUDE.md`, seção *Documentation (`docs/`)* — fonte única; `AGENTS.md` só aponta pra lá, depois de as duas cópias terem divergido.

## Egress do Supabase — cruzamento de telefone dos grupos otimizado (2026-09-14)

`frontend/db_readers/whatsapp_groups.py::_telefones_tabela` (usada em `_compradores_grupos`, que alimenta `read_vendas_grupos_whatsapp` e `read_leads_x_whatsapp`) e `_fones_com_data` (usada em `read_compradores_por_dia_grupo`) traziam a coluna `"NÚMERO"` **inteira** das tabelas `[CODE]_API`/`[CODE]_VIP_API` (até ~410 mil linhas por lançamento) pro Python, só pra cruzar contra uma lista pequena de compradores (Hotmart+TMB). O mesmo padrão estava duplicado em `frontend/db_readers/caminho_comprador.py`.

**Impacto real:** via `pg_stat_statements`, essa única consulta (`SELECT DISTINCT "NÚMERO" FROM "PI_AGO_26_API"`) respondia por ~655 milhões de linhas / ~13% de todo o egress do banco analytics em 10 dias (04-14/09) — Shared Pooler Egress estourando os 250 GB inclusos do plano Pro do Supabase, virando custo real de tráfego excedente (~US$0,09/GB acima do limite).

**Fix:** função SQL `norm_phone_brasil(v text)` (criada sob demanda via `_ensure_norm_phone_fn`, espelha `_norm_phone()` do Python) permite filtrar o telefone **dentro do banco** — a consulta vira `WHERE norm_phone_brasil("NÚMERO"::text) = ANY(:alvos)`, e só os telefones que batem com compradores voltam pro Python, não a tabela inteira. Validado contra 3 lançamentos (PI-AGO-26, PES-SET-26, PBB-AGO-26): resultado idêntico ao método antigo em todos.

**Armadilha do fix:** criar a função via `CREATE OR REPLACE FUNCTION` usando a mesma `conn` de leitura do chamador (`engine.connect()`, sem commit explícito) a torna visível só dentro daquela transação — ao fechar a conexão sem commit, o `CREATE FUNCTION` é desfeito e a próxima conexão (nova transação) não encontra mais a função. `_ensure_norm_phone_fn()` usa `engine.begin()` próprio (sempre commitado), independente da conexão de quem chama.

## Egress do Supabase — os cruzamentos que baixavam a base inteira (2026-09-14)

Continuação do item anterior. Um relatório técnico apontou ~1 TB de Shared Pooler Egress em 30 dias contra os 250 GB inclusos no plano Pro (US$ 0,09/GB de excedente). A causa é sempre o mesmo padrão: **baixar a tabela inteira pro Python pra filtrar/agregar em pandas**. O `pg_stat_statements` confirmou a atribuição antes de mexer em qualquer linha de código.

A regra que saiu disso: quando o resultado é uma contagem, uma soma ou um cruzamento contra uma lista pequena, o filtro e o `GROUP BY` vão pro SQL. Só volta pro Python o que ele de fato usa. Passar a lista de compradores como parâmetro é *upload*, que não é cobrado como egress.

### O que foi feito, por ordem de impacto

| Alvo | Egress estimado | O que mudou |
|---|---|---|
| `leads` (9 consultas) | ~288 GB (70%) | `COUNT(*)`/`GROUP BY` no servidor e cruzamento via `= ANY(:lista)` em `ads_meta`, `ads_google`, `typeform`, `sales`, `leads`, `attribution` |
| `respostas`/`submissoes` | ~38 GB | resultado compartilhado entre os quatro readers do Typeform |
| `meta`/`google`/`ga4_daily` | ~29 GB | GA4 agrega por `landing_page` no banco |
| `typeform_respostas` + backups | ~25 GB | índices de expressão + poda de colunas |
| telefones dos grupos WhatsApp | ~25 GB | `norm_phone_brasil()` (seção anterior) |

**`leads`** — `read_leads` agregava em pandas as 269 mil linhas do PI-AGO-26 a cada chamada; agora o `GROUP BY utm_source, utm_medium, utm_campaign, dia` roda no servidor e só a linha dos compradores desce. `read_ac_leads_for_attribution` ganhou filtro opcional por e-mail/telefone, e o mapa `utm_term -> campanha` virou `read_term_campaign_map` (agregação no SQL, com `ORDER BY termo, n DESC, campanha` replicando o desempate do `idxmax()` do pandas).

**Typeform** — as três tabelas `typeform_respostas*` (~990 mil linhas) caíam em *Seq Scan* porque o filtro do frontend é `upper(coalesce(form_id, ''))` e os índices eram em `form_id` puro. Nunca tinham sido analisadas também (`n_live_tup = 0` com 800 mil linhas reais), então o planejador estimava 1.764 linhas onde vinham 95 mil. Índices de expressão + `ANALYZE`: 32.880 → 1.889 buffers por chamada. **Isso explica o timeout intermitente de 30s** que derrubava a seção do PI-AGO-26 — o sintoma aparecia como `SSL connection has been closed unexpectedly`, não como timeout, o que despistou o diagnóstico por um bom tempo.

**Sistema de pesquisa novo** — o JOIN `submissoes × respostas × perguntas` (912 mil linhas agregadas em ~27 mil jsonb) rodava duas vezes por lançamento a cada TTL, porque `read_typeform`, `read_typeform_count`, `read_perfil_por_anuncio` e `read_pesquisa_engajamento` chamavam o helper direto, cada um sob o cache do seu próprio reader. `_novo_sistema_respostas_cached` guarda o resultado sob a chave do lançamento, que o `_invalidate` do ETL já limpa.

**GA4** — `read_landing_pages_por_etapa` e `read_conversao_pagina_captura` baixavam uma linha por dia por página e somavam em pandas. Etapa e versão são função pura do `landing_page`, então a agregação subiu pro SQL: 7.511 → 81 linhas no PI-AGO-26, saída byte-idêntica.

`meta_ads_daily`/`google_ads_daily` ficaram como estão: os readers precisam da granularidade por anúncio e por dia, e depois das correções acima essas consultas não aparecem mais entre as 15 maiores do `pg_stat_statements`.

### Como validar mudança de reader sem regressão

`pg_stat_statements` foi zerado em 14/09/26 (5,0 bilhões de linhas / 13,0 milhões de chamadas acumuladas), então daqui pra frente ele mede só o código otimizado.

Duas armadilhas que custaram tempo e valem pra qualquer refatoração de leitura:

- **Comparar snapshots só de lançamentos ENCERRADOS.** Usar um lançamento ativo (PES-SET-26) polui o diff com centenas de falsos positivos, porque o ETL atualiza as métricas no meio da captura.
- **Diferença de 1 a 3 leads entre duas capturas é drift real, não regressão.** Um contato que se recadastra tem o `lancamento_codigo` sobrescrito, então ele sai da contagem de um lançamento e entra na de outro entre uma rodada e outra.

Quando o diff acusar diferença, isolar com `git stash` dos arquivos alterados e recapturar: se a diferença persiste com o código antigo, é dado que mudou, não a refatoração.

**O método rigoroso (usado em S10).** `git stash` serve pra um caso pontual, mas a comparação honesta é gerar o baseline com o código **antigo** e verificar com o **novo**, com poucos minutos entre as duas — senão o drift de dado se mistura com o efeito da refatoração:

```bash
git worktree add "$TEMP/mmm-head" HEAD
cp .env pyproject.toml "$TEMP/mmm-head/"
cp tests/caracterizacao_util.py tests/test_caracterizacao_readers.py "$TEMP/mmm-head/tests/"

# baseline do código ANTIGO, gravado na árvore de trabalho
cd "$TEMP/mmm-head" && BASELINE_DIR="C:/dev/workspace-mmm/tests/baseline"   ATUALIZAR_BASELINE=1 python -m pytest tests/test_caracterizacao_readers.py -m caracterizacao

# verificação do código NOVO contra ele
cd C:/dev/workspace-mmm && python -m pytest tests/test_caracterizacao_readers.py -m caracterizacao
```

`BASELINE_DIR` existe exatamente pra isso. Em S10 esse método deu 74 de 76 readers idênticos byte a byte, e as 2 divergências eram não determinismo pré-existente — que só ficou visível porque o código antigo também divergia **de si mesmo** entre duas execuções.

## Histórico de lançamentos por lead — tags do Active Campaign (2026-09-14)

`leads` guarda só o cadastro **mais recente**: o upsert do ETL sobrescreve `lancamento_codigo` quando o mesmo contato se cadastra de novo. Por isso "esse lead já participou de lançamentos anteriores?" não tinha resposta no banco — é a pendência que estava registrada em `projetos/` como "Anteriores por lançamento específico (dado perdido)".

O dado não estava perdido: está nas tags do Active Campaign. As tags de lançamento seguem `[PRODUTO] [LANÇAMENTO] [CÓDIGO]` (ex: `[INSS] [LANÇAMENTO] [PI-AGO-26]`), são **cumulativas** — o contato nunca perde a tag do lançamento anterior — e vão até abr/2024. Das 1.932 tags da conta, 31 casam, uma por código do sistema. O marcador `[LANÇAMENTO]` é o que separa essas de tags que só citam o código sem ser cadastro (ex: `[INSS][PDF][PI-AGO-26]`).

**Tabela `lead_lancamentos`** (`contact_id`, `lancamento_codigo`, `tagged_at`) materializa esse histórico, uma linha por contato × lançamento.

**Coleta:** `etl_active_campaign.py` pede `include=contactTags.tag` de carona na paginação de contatos que já existia. A alternativa — `/contacts?tagid=N` por tag — significaria varrer 284 mil contatos só no PI-AGO-26. As tags são gravadas **antes** do filtro de UTM, que descarta contatos sem `utm_content`/`utm_term`: esse contato não entra em `leads`, mas a tag dele vale pro histórico.

**Leitura:** `read_lancamentos_anteriores(code, emails=None)` devolve `{email: [códigos anteriores]}` e `read_recorrencia_lancamento(code)` devolve o agregado (novos vs recorrentes + de qual lançamento vieram). "Anterior" é pela data da tag (`ant.tagged_at < atual.tagged_at`) — sem isso um lançamento posterior apareceria como passado.

**Backfill:** a conta tem 3,97 milhões de contatos e 3,43 milhões de pares contato × tag de lançamento. Não existe atalho na API: `filters[tag]` em `/contactTags` é ignorado (devolve os 14,5 milhões de vínculos da conta) e o `limit` trava em 100 — varrer tudo são ~34 mil requisições. **Não é preciso.** Quando um contato se cadastra num lançamento ele é *atualizado*, então o ETL normal já o captura com a lista completa de tags: a cobertura dos próximos lançamentos é automática. O backfill só serve pra leads de lançamentos passados que não foram tocados desde então, e aí vale a passada direcionada por tag (`/contacts?tagid=N&include=contactTags.tag`, ~4,3 mil requisições pros três lançamentos em uso, ver `scratchpad/backfill_tags.py`).

**Backfill fora do fluxo rastreado (2026-09-18).** Entre o levantamento acima (17/09) e hoje, alguém rodou um backfill direto no banco — sem passar por `etl_active_campaign.py` — que avançou `lead_lancamentos` para 153.534 pares / 110.474 contatos e, mais importante, criou duas colunas em `leads` que não estavam no `schema.sql`: `tags` (string crua com as tags do contato, separadas por ` | `) e `tags_atualizado_em` (timestamp), preenchidas para 98,3% dos 1.247.312 leads. As colunas foram adicionadas ao `schema.sql` em 18/09/26 só pra não se perderem numa reinstalação; nenhum código do repositório lê ou escreve nelas. Isso duplica o mesmo fato (tags de lançamento por contato) em dois formatos sem um ETL que mantenha ambos sincronizados — decisão de manter `leads.tags` ou descartá-la em favor só de `lead_lancamentos`, e plano de ressync que cobre as duas frentes, em [[PLANO_RESSINCRONIZACAO_LEADS_AC]].

**Datas corrompidas corrigidas (2026-09-19).** A carga de 13/08 tinha deixado 136.205 leads com `created_at` nulo e 23.254 no futuro (ver [[PLANO_RESSINCRONIZACAO_LEADS_AC]] pro diagnóstico). Corrigido ressincronizando só os 159.478 `id`s afetados contra `/contacts` do AC, em lotes de `ids[]` (532 requisições) em vez do crawl completo dos ~3,97M de contatos — `leads` hoje tem zero `created_at` nulo/futuro. De carona, `lead_lancamentos` subiu de 110.474 para 270.596 contatos cobertos, porque a mesma busca já trazia `contactTags.tag`. `etl/ressync_leads_ac.py` fica no repo com os dois modos (`--so-corrompidos` pro que foi usado; o crawl completo original continua disponível sem essa flag, pra quando/se fizer sentido completar o histórico dos contatos que nunca corromperam). A decisão sobre `leads.tags`/`tags_atualizado_em` continua em aberto — nada escreveu nelas nessa correção.

**`leads.tags`/`tags_atualizado_em` descartadas (2026-09-21).** Decisão da seção 6 do [[PLANO_RESSINCRONIZACAO_LEADS_AC]] tomada: `DROP COLUMN` nas duas (e removidas do `schema.sql`). Nenhum código lia ou escrevia nelas; `lead_lancamentos` já cobre o caso de uso de forma consultável.

**Efeito colateral no teste de caracterização (2026-09-19).** Corrigir `leads.created_at` mudou de verdade a saída de readers que dependem dele pra lançamentos já "congelados" — `read_leads_antigos_compradores` (classifica comprador por `created_at` × início do lançamento) mudou pra PBB-ABR-26 porque leads que antes ficavam `sem_lead` (created_at nulo) ou classificados errado (created_at no futuro/trocado) agora caem na categoria certa (`novo`/`antigo`). `pytest tests/test_caracterizacao_readers.py` acusa isso — e mais 11 falhas de outros readers (ads_google, ads_meta, hotmart, sales, typeform) que já estavam desatualizadas antes desta sessão, por deriva normal de dado em produção. Nenhuma das 12 falhas tem a ver com código novo — são baseline desatualizado, não regressão. Regenerar com `ATUALIZAR_BASELINE=1 pytest tests/test_caracterizacao_readers.py -m caracterizacao` (decisão de quando fazer isso não foi tomada nesta sessão).

## Cadastrados em lançamentos anteriores — nova seção no /debriefing (2026-09-19)

`lead_lancamentos` tinha reader pronto desde 14/09/26 (`read_lancamentos_anteriores`, `read_recorrencia_lancamento`) mas nunca foi ligado a nenhuma rota — ver seção acima. Faltava responder "dos compradores DESTE lançamento, quantos já estavam cadastrados em lançamentos anteriores, e quantos compraram sem sequer se recadastrar" (pedido de negócio, com exemplo do relatório v1 legado "Cadastrados em Lançamentos Anteriores").

**Por que não reusar `read_lancamentos_anteriores` direto:** ela exige que o contato também tenha a tag do lançamento **atual** em `lead_lancamentos` (`JOIN ... atual.lancamento_codigo = :code`) — perde quem comprou sem se recadastrar, que é justamente metade do que se queria medir. `read_cadastrados_lancamentos_anteriores` (nova, `frontend/db_readers/leads.py`) usa a data de início do lançamento como corte em vez da tag atual (mesmo critério já usado por `read_leads_antigos_compradores` pra "lead novo × antigo"), e devolve: contagem por lançamento anterior (ordenada cronologicamente, com fallback de ordenação pelo próprio código `PREFIXO-MES-AA` quando o lançamento é antigo demais pra estar em `dim_lancamentos`), + total de compradores com histórico e quantos desses não se cadastraram no lançamento atual.

Ligada como seção lazy do `/debriefing` (`cadastrados_lancamentos_anteriores`, padrão de `caminho_comprador`/`historico_grande`): `frontend/services/fetch.py` → `frontend/services/debriefing_build.py` (`f_cadastrados_lancamentos_anteriores`) → `frontend/routes/analytics.py` (`_DEBRIEFING_SECOES_LAZY` + `/debriefing/secao/{secao}`) → `frontend/templates/debriefing/_secao_cadastrados_lancamentos_anteriores.html`. Testado ao vivo (`?ao_vivo=1`) e em modo slides contra PES-SET-26 antes de dar como pronto.

**Mesma ressalva de cobertura parcial** de `lead_lancamentos` (seção acima) se aplica aqui — os números tendem a subestimar; a seção traz essa nota no rodapé.

## Atribuição por criativo — o sorteio do UTM e as vendas "sem veiculação" (2026-09-14)

Investigação a partir de um achado do harness de snapshot: o mesmo ADxxx aparecia com campanha/source diferentes entre duas capturas seguidas, sem nada ter mudado no dado.

### O sorteio do UTM representante

`_sales_attribution` monta `por_criativo_utm[ad_code]` guardando **o primeiro comprador que chegasse** — e a ordem vem do banco, sem `ORDER BY`. O mesmo ADxxx costuma ter UTMs diferentes entre compradores (veiculou na Meta e no Google, ou a campanha mudou de nome no meio do lançamento), então o representante mudava a cada recomputação do cache.

Não era instabilidade de exibição. Em `_creative_overview` o `campaign` do representante é casado contra os nomes das campanhas do Google pra recuperar gasto/leads/cliques; quando o sorteado era um UTM da Meta, nenhuma campanha casava, o gasto dava zero e o criativo era **descartado do ranking principal**, caindo na seção 3. Atingia a maioria dos criativos: 37 de 57 ADs do PI-AGO-26, 27 de 52 do PES-MAI-26, 25 de 31 do PBB-AGO-26 têm mais de uma campanha.

Agora `por_criativo_utm` acumula todas as campanhas vistas (`campaigns`) e a união dos lançamentos detectados; o representante exibido é a menor tupla `(source, medium, campaign, content, term)`, estável independente da ordem do banco; e o casamento com o Google usa **todas** as campanhas observadas do ADxxx — só pode somar investimento, nunca remover. Recuperou R$ 9.881,75 no ranking do PBB-AGO-26.

### Pré-Qualificação aparecendo como "sem veiculação"

A seção 2 do `/criativos` é declaradamente só de Captação (`captacao_por_ad`), mas as vendas vêm de qualquer etapa. Criativo que só veiculou na Pré-Qualificação caía na seção 3 sob um texto que afirmava não haver investimento "nem em `meta_ads_daily`, nem em `google_ads_daily`" — falso: o AD030 tem R$ 17.443 de gasto no próprio PI-AGO-26, só que na outra etapa.

Somar `preq_por_ad` ao ranking quebraria o sentido da seção 2, então o gasto de Pré-Quali é levantado à parte (`preq_gasto`) e a seção 3 passa a mostrá-lo. Isso reclassificou 11 dos 14 casos do PI-AGO-26 (R$ 69.492 de faturamento, R$ 144.320 de investimento real) e zerou a seção no PES-MAI-26.

### O que sobra: renomeação de campanha/anúncio

Os 3 casos restantes do PI-AGO-26 (R$ 165 mil, quase tudo em AD255 e AD267) **não** são lacuna de ingestão: o gasto da Meta no período bate exatamente entre a API e o banco (R$ 839.663,31 dos dois lados, 15/07–12/08). Também não é conta de anúncio faltando — das 25 contas visíveis ao token, as 20 fora do ETL não têm nenhum gasto de PI-AGO-26.

É **renomeação**. A campanha do AD255 existe na conta como `[MA][cadastro][captação][específico][potencial][PI-AGO-26][27.07.26]`, criada em 21/07 e renomeada depois (a data do lançamento foi empurrada de 20/07 pra 27/07). Os leads captados antes da renomeação carregam o nome antigo no `utm_campaign`, o banco guarda o nome atual, e o código deixa de casar. O mesmo vale pros anúncios — há ads no banco chamados `AD302 - AD043 - Estúdio Brabo - PI-AGO-26`, com dois códigos no nome, sinal de renomeação.

**O conserto estrutural existe e não está funcionando:** `vk_ad_id` carrega o ID real do anúncio, que não muda com rename. O mapeamento do ETL está correto (campo 10 = `vk_ad_id` na conta do AC, confirmado via `/fields`), mas o campo está **0% preenchido** nos três lançamentos ativos — 0 de 269.392 leads no PI-AGO-26, 0 de 70.312 no PBB-AGO-26, 0 de 56.254 no PES-SET-26. Ou seja, o parâmetro não está chegando ao Active Campaign. Enquanto isso não for resolvido no lado do tráfego (garantir a UTM padrão completa nos anúncios de captação), toda campanha renomeada no meio do voo continua órfã das vendas captadas antes da renomeação.

## Eventos de tráfego — a juncão entre o diário e a métrica (2026-09-14)

Os diários (`docs/performance/lancamentos/[CODIGO]/MUDANCAS_*.md`) registram o que foi feito; `meta_ads_daily`/`google_ads_daily` registram o que aconteceu. Eram dois mundos: o banco não enxerga markdown, então cruzar ação com resultado dependia de parsear título de seção — frágil, e inútil pro dashboard.

**`eventos_trafego`** (analytics, DDL em `etl/schema.sql`) é o índice legível por máquina desses diários. O `.md` continua sendo a narrativa legível por gente; cada item vira uma linha com `data`, `escopo`, `codigo`, `produto`, `expert`, `plataforma`, `tipo`, `regra` e `resultado`.

O `escopo` usa o mesmo vocabulário de `lancamento_codigo`, então os três mundos convivem: `lancamento` (PES-SET-26), `perpetuo` (PERPETUO-PMQ-TJSP), `distribuicao` (DISTRIBUICAO-IVAN-NETO).

`scripts/eventos.py` cria a tabela e importa os diários:

```bash
python scripts/eventos.py --criar-tabela
python scripts/eventos.py --importar            # simula
python scripts/eventos.py --importar --aplicar
python scripts/eventos.py --listar PES-SET-26
```

Reimportar não duplica — a chave é `codigo + hash do título`. A data vem do título quando ele traz `(DD/MM/AA)` (padrão do PES-SET-26) ou do cabeçalho `## YYYY-MM-DD` acima (padrão do PBB-AGO-26 e PI-AGO-26); sem esse fallback, dois dos três diários ficavam de fora inteiros.

**O que isso destrava:** `JOIN` entre evento e métrica do dia. Exemplo real — o CPA do PES-SET-26 subiu de R$ 6,74 (01/09) para R$ 12,20 (04/09), e o dia 04/09 concentra **17 ações** de 7 tipos diferentes. Sem a tabela, associar uma coisa à outra exigia ler 240 KB de markdown.

**Armadilha do DDL:** o bloco tem ponto-e-vírgula dentro de comentário `--`; separar por `;` sem tirar os comentários antes corta a tabela no meio.

### Como conferir se as correções de egress estão valendo

`python scripts/checar_egress.py` responde as duas perguntas com o mesmo dado:

1. **O deploy pegou?** Código antigo e novo geram formas de consulta inconfundíveis (o GA4 antigo trazia linha por dia sem `GROUP BY`; o novo agrega no banco). O script checa cada par velho/novo — se as novas aparecem e as velhas não, o container está com o código novo.
2. **O egress caiu?** Compara o ritmo de linhas devolvidas com a linha de base do relatório técnico (4,93 bilhões de linhas em ~10 dias = ~493 milhões/dia). A meta, na proporção do relatório, é ~95 milhões de linhas/dia — o equivalente aos 250 GB inclusos.

Pré-requisito: rodar `SELECT pg_stat_statements_reset()` com o código novo já no ar e esperar algumas horas. Abaixo de 1 hora o número não significa nada, e **leitura feita da máquina local entra na mesma estatística** — rodar o dashboard ou o harness durante a janela contamina a medição. O reset pós-deploy foi feito em 14/09/26.

### Anotações no gráfico (`/verba`)

`frontend/db_readers/eventos.py::read_eventos` lê a tabela e `eventos_por_dia` agrupa pela chave `dd/mm`, que é exatamente o `data_str` usado no eixo X das curvas de verba. Em `verba.html`, dia com ação registrada ganha ponto maior na cor do tipo (`pointRadius`/`pointBackgroundColor` por índice, sem plugin extra), e o `afterBody` do tooltip lista o que foi feito. Abaixo do gráfico, legenda de cores e a tabela completa em `<details>`.

**O formato da data é o acoplamento frágil:** o agrupamento usa `%d/%m` porque é o que a curva usa. Se o eixo mudar de formato, as anotações somem em silêncio — nada quebra, só param de aparecer. Conferir a interseção entre `labels` e as chaves de `evDia` ao mexer em qualquer um dos dois.

`read_eventos` engole a exceção e devolve lista vazia se a tabela não existir — num ambiente sem o schema novo o gráfico perde a anotação, mas a página continua de pé.

### Contexto medido por evento

`scripts/eventos.py --medir` preenche `contexto_metrica`: como gasto, conversões e CPA se moveram numa janela em volta da data (padrão 3 dias antes × 3 dias a partir da data).

**É coluna separada de `resultado` de propósito.** `resultado` é texto escrito por gente — o que aconteceu *por causa* da ação. `contexto_metrica` é só o que as métricas fizeram no período; várias ações dividem o mesmo dia, e a janela captura tudo que mudou. Misturar as duas daria a um número automatizado a autoridade de uma conclusão.

Duas proteções contra número enganoso: janela anterior com menos de R$ 500 ou 10 conversões vira "sem base de comparação"; variação acima de 300% vira "mudança de patamar" — no início do lançamento qualquer comparação com quase-zero produzia coisas como "+42570%".

Dos 193 eventos: 123 medidos, 20 mudança de patamar, 18 sem base, 32 sem dado no período.

`scripts/efeito_acao.py --itens` passou a ler a tabela em vez de parsear o markdown — com isso funciona para distribuição e perpétuo do mesmo jeito que para lançamento.


## Dados das aulas no YouTube — duas fontes, uma tabela (2026-09-15)

A API do YouTube ainda não está conectada. Até lá os dados das aulas entram pelo export manual do YouTube Studio, e o sistema aceita as duas fontes na mesma tabela.

**`etl/etl_youtube_csv.py`** lê `analises/[LAUNCH]/Youtube/Aula N/` — zip ou CSV solto, como o Studio baixa — e grava com `fonte='manual'`. É ingestão manual: de propósito **não** está no `run_all.py` nem no `scheduler.py`.

O export é o relatório da *transmissão ao vivo*: `liveViewership_*.csv` (curva minuto a minuto) e `liveEngagements_*.csv` (totais por tipo). Ele resolve exatamente o campo que a API **não** entrega para uma live encerrada — `peak_concurrent`, já que `liveStreamingDetails.concurrentViewers` da Data API só existe enquanto a transmissão está no ar. Ou seja: mesmo com a API conectada, o pico de simultâneos continuará vindo daqui.

Em compensação o export não tem views totais, watch time, retenção média, likes, comments, live vs replay nem o `video_id` — isso é do `etl_youtube_analytics.py` (API) ou do export do Modo avançado.

**Por isso o upsert de cada script só toca as colunas que ele realmente mede.** Os dois escrevem na mesma linha de `youtube_aulas_stats` sem zerar o trabalho do outro. Enquanto não há `video_id` real, o CSV usa a chave estável `manual-aula-N`, que satisfaz o `UNIQUE(launch_code, video_id)` sem colidir com a linha que a API vai gravar depois.

**Tabelas (banco analytics):**

- `youtube_aulas_stats` — 1 linha por vídeo. Ganhou `viewers_fim`, `chat_msgs`, `reacoes` e `fonte` ('api' | 'manual').
- `youtube_live_curva` — 1 linha por (lançamento, aula, segundo). A série minuto a minuto não cabe numa tabela de 1 linha por vídeo. ~~a API não entrega essa curva~~ — **errado**: entrega via `livestreamPosition` (ver "Aulas ao vivo do YouTube entram sozinhas no ETL", 23/10/26).

`read_youtube_aulas` (`frontend/database_reader.py`) monta as duas coisas: os agregados mais a curva já convertida para minutos, e calcula `retencao_live_pct` (fim/pico). Isso é **campo, não property** — o snapshot do debriefing serializa com `dataclasses.asdict`, que ignora properties, e a página leria `Undefined`.

A seção "Engajamento das Aulas — YouTube" do `/debriefing` renderiza a partir de qualquer uma das fontes: mostra o que existe e omite o resto, com badge "CSV" no dado manual e sparkline SVG da curva. Os 4 KPIs do rodapé trocam de métrica conforme a fonte (sem API: chat, reações e retenção ao vivo no lugar de views e watch time).

**`video_id` e thumbnail.** Os IDs dos vídeos ficam em `config/launches/<launch>.yaml` (bloco `youtube.aulas`), lidos por `_load_videos` — o mesmo ponto que o ETL da API usa, para não haver duas listas. Com o ID real, o card renderiza a thumb oficial (`i.ytimg.com/vi/<id>/maxresdefault.jpg`, com fallback `mqdefault` no `onerror`) e vira link para o vídeo; sem ele, a linha usa a chave `manual-aula-N` e o card só não mostra thumb. A thumb não passa por proxy nem por credencial, diferente das thumbnails de criativo do Drive.

### Página `/aulas-ao-vivo`

A seção do debriefing mostra o resumo; a página mostra a curva. `read_aulas_ao_vivo` (`frontend/db_readers/youtube_aulas.py`) lê `youtube_live_curva` inteira e deriva minuto do pico, média de simultâneos, régua de retenção a cada 15 min em % do pico, as janelas de maior queda e a interação por pessoa.

**Ela não passa por `_fetch_all_data` de propósito.** A página depende só das duas tabelas de YouTube; puxar Meta, Google e vendas junto custaria dezenas de segundos sem alimentar nada do que ela mostra. Resultado: ~0,4s contra os ~22s do debriefing ao vivo.

Duas decisões de leitura que valem para qualquer lançamento: as janelas de queda só contam **depois** do pico (antes dele a audiência ainda está entrando, e uma queda ali é ruído), e o engajamento é dividido pelo pico de audiência — o volume bruto sempre premia a aula mais cheia.
## Código de anúncio e imagem de criativo (15/09/26)

### Convenção de nome por lançamento

A chave de atribuição é `ADxxx` (`AD` + número), extraída do nome do anúncio. Lançamentos anteriores à padronização não seguem isso — o BV-25 usa `AD-<iniciais><n>` com prefixo por etapa (`ADC`/`ADR`/`ADL`) e `UGC`, e o regex corrente reconhecia 7 dos 237 nomes.

`src/ad_codes.py` centraliza a extração e resolve isso **por lançamento** (`extract_ad_code(ad_name, launch_code)`): só um código listado em `_LEGACY_LAUNCHES` usa o regex antigo, e para um `ADxxx` normal os dois caminhos devolvem o mesmo valor. A alternativa — estender o regex global — mexeria na chave de atribuição de todos os lançamentos ativos, que é justamente o que não se quer tocar.

A classificação de etapa tem o mesmo recorte: `_categorize_campaign` casa a tag entre colchetes, e na convenção antiga o que está entre colchetes é o *objetivo* da campanha Meta (`[CADASTRO]`), com a etapa solta no nome. O fallback sem colchetes só roda em lançamento legado e só quando o match normal falha.

### De onde vem a imagem do criativo

`ad_creatives` guarda os **bytes** da thumb e da imagem cheia (migration 006); as URLs do CDN do Facebook expiram, os bytes não. Serve por `/api/meta-creative/{launch}/{ad_code}/{kind}`. Lançamento com `drive_folder_url` no `launch_config` usa as imagens do Drive; sem ele (caso do BV-25), a origem é o próprio Meta.

O Meta expõe a imagem de quatro formas diferentes, e `_creative_image_url` tenta todas nesta ordem: `image_url` direto, `object_story_spec` (`video_data`/`link_data`/`photo_data`), `asset_feed_spec.videos[].thumbnail_url` (Advantage+/dynamic creative) e, por último, `asset_feed_spec.images[].hash` — que não é URL e precisa ser resolvido em `/adimages`.

Dois cuidados que valem para qualquer backfill de imagem:

- **A URL de `/adimages` é assinada e de vida curta.** A resolução acontece em janelas de `_JANELA_HASHES` registros, imediatamente antes do download. Resolver a fila inteira antes faz o fim dela chegar expirado.
- **Uma linha só está completa com thumb E imagem.** A thumb do criativo é 64x64, pequena demais para a grade; o guard de reprocessamento considera as duas colunas, senão um criativo que falhou o download uma vez nunca mais é tentado.

## Egress — contagens de e-mail que desciam como lista (2026-09-15)

Medição pós-deploy (22h de janela limpa): o egress caiu 81%, de ~493 para ~92 milhões de linhas/dia. Auditando o que sobrou, três consultas ainda seguiam o padrão que o relatório apontou — **baixar uma lista para contar/cruzar em Python** —, somando 20,6 milhões de linhas por dia (24% do total) para produzir três números e um teste de pertinência:

| Onde | Antes | Agora |
|---|---|---|
| `read_typeform_count` | baixava ~13 mil e-mails do Typeform + ~27 mil do sistema novo pra fazer `len()` de um set | `UNION` + `count` no servidor: **1 linha** |
| `read_pesquisa_engajamento` | mesma lista, e ainda devolvia como parâmetro `= ANY(:emails)` do cruzamento | os três números (respostas, base, cruzadas) numa consulta só: **1 linha** |
| `caminho_comprador.py` | baixava os ~13 mil respondentes do lançamento pra testar `email in respondentes` contra ~2,5 mil compradores | `AND LOWER(email) = ANY(:buyers)` |

O caso do `caminho_comprador` é instrutivo: o telefone nesse mesmo arquivo já tinha sido corrigido em 14/09, e o e-mail dez linhas abaixo passou batido. Ao corrigir um cruzamento num arquivo, vale varrer o resto dele.

Detalhe que precisa ser preservado no `read_typeform_count`: o `if not emails` que decidia o fallback por data olhava a contagem **crua** do Typeform, não a dos e-mails válidos. Por isso a consulta devolve duas contagens (`bruto` e o total unido) em vez de só o total.

Validado com o harness de snapshot contra PI-AGO-26, PBB-AGO-26 e PES-MAI-26: zero diferença.

**Atualização 10/11/26 — `read_pesquisa_engajamento` estourava o timeout no aquecimento.** Com a base do PI-NOV-26 em 149 mil leads, a consulta lia `lead_utm_lancamento` duas vezes (`COUNT(DISTINCT)` + `IN (SELECT ...)`) e levava 25–53 s contra o `statement_timeout` de 30 s; o bloco `perfil_pesquisa` do snapshot do debriefing falhava e o snapshot anterior era mantido (alerta "Aquecimento do debriefing falhou"). Agora a base é um CTE lido **uma vez** e o cruzamento é um `EXISTS`: PI-NOV-26 em 2,9 s, PES-NOV-26 em 1,6 s, mesmos números.

### Pendência: `read_typeform` do PI-AGO-26 falha ~50% das vezes

O `SELECT *` com a coluna `answers` sobre a união deduplicada leva ~33s no PI-AGO-26, contra o `statement_timeout` de 30s (`src/db_engine.py`) — duas execuções seguidas deram uma OK e uma `DatabaseError`. Quando passa, os valores batem (`total_tf=47140`, `tf_leads_crm=39314`). É a mesma consulta que lidera o egress restante (6,5 milhões de linhas em 777 chamadas), então vale atacar as duas coisas juntas.

## Saúde do Lançamento — nota 0-100 no Debriefing (2026-09-15/16)

Nova seção no topo do `/debriefing`, acima de Matrículas: uma nota 0-100 resumindo o lançamento. Primeira versão (15/09) reaproveitou o score que já existia no `/insights` (4 fatores de 25 pts: ROAS, rastreabilidade UTM, CPL médio Meta, % de ads com venda) — só precisou mover o cálculo pra dentro de `_compute_debriefing_ctx()` (`frontend/services/debriefing.py`), porque o `/insights` calcula inline no template a partir de objetos Python (`meta`/`google`/`sales_attr`) que o Debriefing não tem disponíveis quando lê do snapshot pré-computado (`debriefing_snapshot`, JSONB) — só o dict `dbf`, serializável.

No dia seguinte o usuário trouxe uma proposta própria de pesos ("Saúde do Lançamento 2.0"), que substituiu os 4 fatores por 7: ROAS (50 pts), Meta de Faturamento (15), CAC/Custo por Venda (10), Conversão do Funil (10), Eficiência dos Anúncios (5), Volume de Vendas vs lançamento anterior (5) e Rastreabilidade (5). "Meta de Faturamento" não existia em lugar nenhum do sistema — nova coluna `launch_config.meta_faturamento` (`src/db/migrations/008_meta_faturamento.sql`) + campo no wizard de Configurações (pane Vendas). Quando a meta não está cadastrada, ou quando não há lançamento anterior do mesmo produto (fator Volume), o peso desse fator é redistribuído proporcionalmente entre os que têm dado — não contar como 0, porque não ter a referência não é "lançamento ruim".

Dois cortes de nota são palpite documentado, não regra validada — ajustar se o usuário achar errado: CAC pontua cheio em custo-por-venda R$0 e zero a partir do ticket médio (ponto de empate); Conversão do Funil pontua cheio a partir de 3% leads→vendas.

### A trava por ROAS (16/09/26) — nota é uma coisa, rótulo é outra

Somar 7 fatores num número só tem um efeito colateral previsível: **os 50 pts do ROAS podem ser compensados pelos outros 50**. Foi o que aconteceu no PI-AGO-26 — nota 80/100 🟢 "Excelente" com ROAS de 2,78x, sustentada por rastreabilidade (81,8%) e eficiência de anúncio (42/54). Um lançamento que devolveu menos de 3x não devia poder se chamar Excelente.

A regra (pauta Júlia/Michel) não mexe na nota: o ROAS passa a **limitar o rótulo**.

| ROAS | rótulo máximo |
|---|---|
| ≥ 3x | Excelente (livre) |
| 2 – 2,99x | Bom |
| 1 – 1,99x | Atenção |
| < 1x | **Péssimo** (faixa nova, só se chega nela por aqui) |

Abaixo de 1x a receita **líquida** (já sem a taxa da Hotmart, mas ainda sem imposto/produto/equipe) não paga nem a mídia, então o rótulo é Péssimo por pior que a nota fosse boa.

Duas guardas vêm **antes** da trava, senão ela mente nos dois extremos:

- **carrinho ainda aberto → "Em andamento".** A nota mede um lançamento pela metade. Sem a guarda, o PES-SET-26 (carrinho 14–28/09) apareceria "Péssimo" todo dia até fechar, com ROAS 0,02x, porque as vendas só entram no fim. O corte é `carrinho_end_date` do wizard; sem ela, `dim_lancamentos.data_fim`.
- **sem venda nenhuma → "Sem dados".** Lançamento futuro (PI-NOV-26) ou legado sem venda atribuída (BV-25): não há o que classificar.

A regra é `_saude_classificacao()` em `frontend/services/debriefing.py`, função pura, coberta por `tests/test_saude_lancamento.py` com os números reais de cada lançamento. O template só renderiza `dbf.saude_faixa` — **a cor do número e o texto do rótulo saem da mesma tupla**, o que de quebra corrigiu uma incoerência antiga: o template tinha corte próprio pra cor (60) e outro pro rótulo (65), então nota 60–64 saía amarela escrito "🟠 Regular".

Quando a trava segura a faixa, aparece um aviso sob o rótulo ("ROAS 2,78x limita a faixa") — sem ele, uma nota 80 escrita "Bom" parece bug.

**Efeito no histórico:** muda um lançamento fechado — PI-AGO-26 de 🟢 Excelente para 🟡 Bom. PES-MAI-26 (3,42x), PBB-JUN-26 (3,26x) e PI-ABR-26 (3,12x) seguem Excelente; PBB-AGO-26 (2,20x) já estava em Bom.

Segue **pendente de calibração** (levantamento em [[MUDANCAS_PI-AGO-26]], item 50): o fator CAC é hoje `10 * (1 − custo_venda/ticket)`, e como `ticket = receita/vendas` e `custo_venda = invest/vendas`, essa razão **é exatamente `1/ROAS`** — ou seja, 60 dos 100 pontos medem a mesma coisa. O teto de CAC pedido pela Júlia só resolve isso se for um **alvo em R$ por lançamento** (como a Meta de Faturamento), não uma razão sobre o ticket. E o corte de 3% da Conversão do Funil ignora que a conversão é estrutural por produto (PES 2,7–3,5%, PBB 0,65–1,0%, PI 0,8–1,0%).

**Mobile (16/09):** abaixo de 640px, `.dbf-saude` era `flex-wrap` mas continuava `flex-direction: row` — a nota (bloco estreito) só ocupava parte da primeira linha do wrap, e o primeiro item (ROAS) entrava na MESMA linha ao lado dela em vez de abaixo; os itens seguintes empilhavam por baixo dos dois, deixando a nota "flutuando" no meio da pilha em vez de no topo. Fix: nesse breakpoint `.dbf-saude` vira `flex-direction: column` — nota em cima, ocupando a largura toda, itens empilhados abaixo. A legenda ("Nota de 0 a 100 combinando 7 fatores...") ganhou `<strong>` nos nomes dos 7 fatores e em "fora da nota".

## Wizard de Configurações — o que era gravado, e o que a página via (2026-09-16)

Usuário salvou a verba de Captação do PES-SET-26 no wizard e não viu o número no `/debriefing`. O dado estava gravado desde o primeiro clique; o que faltava era tudo o que acontece **depois** do `INSERT`. Cinco defeitos distintos no caminho `wizard → launch_config → página`, todos corrigidos de uma vez.

### 1. `/debriefing` não lê `launch_config` — lê o snapshot

`save_launch_config` invalidava o cache em memória (`_invalidate` + `reset_launches_cache`), e isso basta pro `/verba`, `/funil` e companhia. Mas o `/debriefing` renderiza a partir de `debriefing_snapshot`, uma linha JSONB reescrita só pelo aquecimento periódico — nada disparava a remontagem dela ao salvar. Config nova só aparecia na rodada seguinte: **até `PRE_WARM_INTERVAL_MIN` minutos (padrão 30)**. No incidente foram 9 minutos, e o usuário olhou dentro deles.

`POST /api/launch-config/{code}` agora chama `schedule_snapshot_only(launch, launches, force=True)` depois de invalidar o cache. Medido em produção: save 13:19:35 → snapshot regravado 13:20:46 (71s, cache frio de propósito — a remontagem vem logo após o `_invalidate`).

O `force` é o detalhe que importa: `schedule_snapshot_only` tem um guard de "um por código por vez", e sem ele um save que caísse no meio de uma montagem já em curso seria simplesmente descartado — e essa montagem, que leu a config **antiga**, gravaria o estado velho por cima. Com `force=True` o código entra em `_SNAPSHOT_REFAZER` e a remontagem é reagendada quando a atual termina.

### 2. O save era overwrite da linha inteira, não patch

O `INSERT ... ON CONFLICT DO UPDATE` tinha a lista de colunas escrita à mão, e toda coluna ausente do payload do wizard era reescrita com o valor default. `bonus_oferta` é o caso materializado: o JS nunca mandou esse campo, então **todo salvamento do wizard zerava a coluna pra `[]`**. Qualquer coluna nova teria o mesmo destino até alguém lembrar de acrescentá-la no JS.

Agora existe `_CONFIG_COLUNAS`, um dict `coluna -> conversor` que é ao mesmo tempo a allowlist de escrita e a especificação de tipo. `save_launch_config` monta o SQL só com as colunas presentes em `config`: o que não for mandado fica como está. Limpar um campo continua funcionando, porque o wizard manda `""` explicitamente (e `""` vira `NULL`), o que é diferente de não mandar a chave.

Os nomes de coluna do SQL saem sempre de `_CONFIG_COLUNAS`, nunca do payload — a montagem por f-string não tem como carregar entrada do usuário.

### 3. Número inválido virava `NULL` em silêncio

`_or_int`/`_or_zero` capturavam `ValueError` e devolviam `None`. Digitar um valor que não converte gravava `NULL` e respondia `{"ok": true}` — o botão dizia "✓ Salvo!" e o campo voltava vazio depois. Os conversores agora levantam `ConfigInvalida`, e a rota devolve `{"ok": false, "error": ...}` com o nome do campo.

Isso cobre o cliente não-navegador. No navegador o problema é anterior: num `<input type=number>`, texto que o browser não consegue parsear (`540.000` digitado no teclado brasileiro) nem chega ao servidor — `.value` devolve `""`, indistinguível de campo apagado. O único lugar onde esse estado ainda existe é `validity.badInput`, então `lcSave` checa os inputs numéricos do modal antes de montar o payload e recusa com a lista de campos.

### 4. Escrita de config sem checagem de papel

`ROUTE_PERMISSIONS` (`frontend/auth.py`) casa **path exato** e só lista páginas, então `/api/*` passava com qualquer sessão válida: um usuário `leitura` reescrevia a config de qualquer lançamento. `POST /api/launch-config/{code}` agora exige `admin`/`analista`/`trafego`, o mesmo conjunto de `POST /api/lancamentos`. Continua sendo um guard por rota, não por default — a inversão ("negar por default") segue no backlog.

### 5. A etapa "WhatsApp" não existia no wizard

`/debriefing` e `/verba` casam a etapa de orçamento pelo **nome exato** — em `routes/analytics.py`, literalmente `et.get("nome") == "WhatsApp"`. Mas as etapas padrão do wizard eram só Lembrete, Depoimento, Aulas no Ar, Replay e Matrículas Abertas. Sem ninguém criar uma etapa custom grafada exatamente assim, o previsto do WhatsApp era sempre R$ 0 — no PES-SET-26, contra R$ 8.638,51 de gasto real, que entrava no realizado do Remarketing sem previsto correspondente.

"WhatsApp" virou etapa padrão. Junto foi corrigido o `lcPopulateEtapas`, que só renderizava as etapas padrão quando o lançamento **não tinha nenhuma salva** — em config existente, uma etapa padrão nova nunca apareceria. Agora as padrão entram sempre, e as customizadas do usuário são acrescentadas depois, sem duplicar. Efeito colateral aceito: etapa padrão removida à mão volta na próxima abertura, com total 0.

**Os nomes das etapas padrão são chave, não rótulo.** Renomear "WhatsApp" ou "Lembrete" no wizard zera o previsto da seção correspondente do debriefing, sem erro nenhum.

## Preview de landing page via thum.io (2026-09-16)

"Landing Pages que Mais Converteram" (Pré-Qualificação e Captação, `/debriefing`) ganhou uma coluna de miniatura da página. Sem infra própria: um `<img>` aponta direto pra `https://image.thum.io/get/width/500/crop/340/viewportWidth/1440/noanimate/<url-completa-da-lp>` — serviço público de screenshot, sem chave de API, sem custo. A URL completa é montada com o mesmo `lp_base_url` já usado pro link da página (`lp.mateusandrade.com.br` pra INSS, `lp.braboconcursos.com.br` pros demais produtos) — o GA4 só guarda o caminho, não o host.

Testado direto contra o thum.io (fora do preview reduzido do card): devolve JPEG real da página, ~5-17KB, HTTP 200. Sem cache próprio — cada carregamento da página pode disparar uma renderização nova do lado do thum.io se o cache deles tiver expirado (comportamento deles, fora do nosso controle). Se o volume de tráfego no debriefing crescer e isso ficar lento/instável, a alternativa é migrar pra captura própria via Playwright no servidor (mesmo padrão de `ad_creatives.thumb_data`/`image_data`, ver "Código de anúncio e imagem de criativo" acima) — mais robusto e sem depender de terceiro, mas exige instalar o binário do Chromium (~300MB) e uma camada de cache/armazenamento próprias. Decisão registrada 16/09/26: optou-se pelo terceiro primeiro, por ser zero-infra e já resolver o pedido.

**Ajuste 16/09/26 (mesmo dia):** o card era 64×44px e `width/300/crop/200` sem `viewportWidth` — o thum.io renderizava a versão responsiva/estreita da LP, então duas variantes diferentes da mesma página ficavam com preview quase idêntico (dá pra ver isso comparando dois `crop` de LPs diferentes sem o parâmetro: ambos ficam "escuros e genéricos"). Corrigido com `viewportWidth/1440` (força o navegador headless do thum.io a renderizar em layout desktop) e ~40% de aumento em `width`/`crop` e no tamanho exibido do `<img>` (64×44 → 90×62px) — pedido do usuário: "não da para mostrar a diferença entre uma pagina e outra".

## `SNAPSHOT_VERSION`: por que virou teste (2026-09-16)

Quatro quebras do `/debriefing` em dois dias, todas com a mesma causa: o `dbf` ganhou campo, o template passou a pedir esse campo, e `SNAPSHOT_VERSION` não subiu junto. O snapshot já gravado passava no guard de versão, o template pedia o que aquele payload não tinha, a página devolvia 500.

| versão | o que mudou no `dbf` |
|---|---|
| 5 → 6 | `total_grupos_normais/vip` e os `prev_` correspondentes (entre 04 e 15/09) |
| 6 → 7 | Saúde do Lançamento 2.0 — `saude_pesos`, `saude_score_meta_fat/cac/conv` |
| 7 → 8 | Detalhamento de Oferta — `oferta_parcela_cartao`, `oferta_parcela_boleto` |
| 8 → 9 | `oferta_preco_parcelado` |
| 9 → 10 | mesma forma, valores diferentes: previsto de Remarketing passou a incluir o WhatsApp |
| 10 → 11 | trava por ROAS — `saude_faixa`, `saude_em_andamento` |

O aviso estava escrito em `frontend/db_readers/debriefing_snapshot.py` desde a primeira vez, com todas as letras, dizendo que subir o número não é opcional. **Quatro vezes não bastou.** Um comentário não roda.

### O teste que cobra

`tests/test_dbf_contrato.py` lê por AST as chaves do `return` de `_compute_debriefing_ctx` e compara com `tests/baseline/dbf_manifesto.json`. Mudou a forma sem o bump, falha dizendo qual campo entrou ou saiu e para qual número subir. Não executa o produtor — precisaria de banco e leva ~1 min por lançamento, e o que interessa aqui é a *forma*, que é estática. Roda em 0,06s, sem banco, na faixa rápida do CI.

Só `ATUALIZAR_MANIFESTO=1` escreve o manifesto. Um teste que regrava o próprio gabarito numa rodada normal esconde exatamente o que ele existe pra denunciar — e, diferente do `ATUALIZAR_BASELINE=1`, aqui não há risco de escopar e perder o resto: é um arquivo só, reescrito inteiro.

### O outro lado: campo que ninguém produz

O segundo teste do arquivo cobra que todo `dbf.x` lido nos templates exista no produtor. Esse defeito é mais silencioso que o 500: com guarda no template (`{% if dbf.x %}`), o campo ausente não quebra nada — só cai no ramo do "não configurado" para sempre.

Foi o caso de `oferta_preco_parcelado`, achado por esse teste na primeira execução: o template lia, ninguém produzia, e a linha "Preço parcelado" do Detalhamento de Oferta mostrava "não configurado" mesmo com `produto_preco_parcelado` preenchido no wizard. Corrigido, e é o que levou a versão a 9.

### Previsto e realizado tinham que somar as mesmas coisas (2026-09-16)

Uma constante respondendo a duas perguntas diferentes. `_REMARKETING_SUBETAPAS` (`Lembrete`, `Depoimento`, `Aulas no Ar`, `Replay`, `Matrículas Abertas`) diz **quais chaves de `por_etapa` do Meta/Google compõem o gasto** de Remarketing — o WhatsApp não está lá, e com razão: não é campanha de mídia, o gasto dele entra separado por `wa_gasto`. Mas a mesma lista era usada para decidir **quais etapas do wizard compõem o orçamento**, e aí o WhatsApp precisa entrar, porque é uma etapa como as outras.

Resultado: `get_etapa` somava o gasto do WhatsApp no realizado, `_previsto_por_etapa` não somava a verba dele no previsto. No PI-AGO-26, com R$ 115.024 cadastrados, o Remarketing aparecia como **previsto R$ 35.076 contra realizado R$ 69.211, ▲97,3%** — um estouro de orçamento que não existia. Com o WhatsApp no previsto: R$ 150.100, **▼53,9%**, sobra. O Total Investido também mudava de ▲0,7% para ▼6,6%.

A linha do WhatsApp no detalhamento tinha `"previsto": 0.0` cravado, então mostrava "—" mesmo com verba cadastrada — passa a ler do wizard como as outras, e aparece também quando há verba sem gasto (orçamento provisionado e não usado é informação, não ausência de dado).

Separado em `_REMARKETING_ETAPAS_ORCAMENTO`. **O sintoma dessa classe de bug é a variação com o sinal trocado** — quando previsto e realizado não somam o mesmo conjunto, o número não fica só impreciso, ele inverte a conclusão.

### Resumo do que protege o quê

| risco | quem protege |
|---|---|
| campo novo no `dbf` sem bump de versão | `test_dbf_contrato.py` |
| template lendo campo que ninguém produz | `test_dbf_contrato.py` |
| processo com código velho rebaixando o snapshot | guard de monotonicidade no `write_snapshot` |
| não saber quem gravou um snapshot | `_writer` (`hostname#pid`) no payload |
| processo velho servindo template novo | nada automático — **reinicie o servidor** |

## Mobile: scroll horizontal em vez de esconder colunas (2026-09-16)

`/debriefing` tinha duas formas distintas de "resolver" tabela larga no celular, e as duas perdiam dado: "Detalhamento de Tráfego" dava `display:none` em Previsto/Realizado/Var/Lanç. Ant. abaixo de 640px (`.alloc-row-budget`); "Dia a Dia de Captação" e a tabela de "Ebook → Compra" não tinham wrapper de scroll nenhum, deixavam o navegador encolher as colunas até quebrar "R$" numa linha e o valor na outra.

Fix: toda tabela larga vira `overflow-x:auto` num wrapper próprio (`.alloc-scroll`, `.day-table-wrap`, ou o já existente `.table-wrap`), mantendo as colunas todas, em qualquer largura — rola em vez de esconder. `.dbf-table td` ganhou `white-space:nowrap` (o `th` já tinha), pra travar o valor numa linha só em vez de reflow.

**A pegadinha:** `overflow-x:auto` no wrapper não bastava. `.cmp-curr`/`.cmp-prev` (os itens do grid `.cmp-grid`) e os `<div>` de `.day-tables-grid` são itens de grid/flex, que por padrão têm `min-width: auto` — respeitam o tamanho mínimo intrínseco do conteúdo em vez de encolher pra largura disponível. Sem `min-width: 0` explícito nesses itens, o wrapper de scroll nunca "sentia" falta de espaço (nunca ficava menor que o próprio conteúdo) e era a **página inteira** que ganhava barra de rolagem horizontal, não o card. Medido via `el.scrollWidth > el.clientWidth` no DevTools/Playwright: antes do `min-width:0`, todo `.alloc-scroll` reportava `scrollWidth === clientWidth` (não rolava nada, só empurrava a página); depois, `scrollWidth` (622px) > `clientWidth` (315px) e a página ficou sem overflow.

## Accordion: título em 2 linhas, ícone maior — mudança única, ~30 páginas (2026-09-16)

Usuário mandou print do Debriefing no celular ("Detalhamento por Dia de Captação" com o título quebrando em parágrafo e cada badge — `PI-AGO-26`, `PI-ABR-26`, `Captação` — pulando pra uma linha própria, bagunçado) + um desenho à mão do layout que queria: ícone maior, título numa linha, badges na linha de baixo, sem a palavra "vs" entre lançamentos.

`bsInitAccordion()` (`base.html`) é o motor genérico de accordion — reconhece qualquer `.section`/`.dbf-section-title` com esse bloco, sem precisar tocar no template de cada página (comentário original: "generalizado pra qualquer página que já usa o bloco .section/.section- title"). Isso significa que o problema (e o fix) não é do Debriefing: é de **toda** página que usa esse padrão — confirmado em ~30 arquivos via grep. A causa raiz é a mesma em qualquer uma: ícone + texto + badges (o "badge de tag" automático que essa mesma função injeta por palavra-chave do título, e badges que a própria página já colocava soltas ali, como o `.dbf-launch-badge` do Debriefing) brigavam pelo mesmo `display:flex; flex-wrap:wrap` — sem espaço, cada peça quebrava pra uma linha, cada uma na sua, imprevisível.

**Fix, todo dentro de `bsInitAccordion()` + CSS de `.section-title`/`.dbf-section-title`:**
- O ícone (sempre o 1º filho, se houver — nunca é o chevron, que entra por último) sai do bloco de texto e vira filho direto do título, sozinho — CSS aumenta pra 26px (~altura de 2 linhas), alinhado ao centro do bloco ao lado.
- O resto do conteúdo original — que antes ia tudo pra um `<span class="bs-sec-orig">` só — agora é separado nó a nó: texto vai pra `.bs-sec-orig` (linha 1), qualquer **elemento** (badge que a página já tinha, ex. `.dbf-launch-badge`) vai pra um novo `<div class="bs-sec-badges">` (linha 2). A tag automática (`.bs-sec-tag`) entra nesse mesmo `.bs-sec-badges`. Um `.bs-sec-body` (`display:flex; flex-wrap:wrap`) envolve as duas linhas — no desktop, com espaço de sobra, as duas ainda colam numa linha só (nada muda visualmente); no celular (`max-width:640px`) vira `flex-direction:column` e força as duas linhas separadas.
- `.bs-sec-badges` fica `display:none` quando vazio (sem tag automática nem badge da página) — `updateBadgesVisibility()`, chamada toda vez que `applyCustom()` roda (inclusive quando o usuário edita a tag manualmente no painel "Seções").
- Chevron sempre `position:absolute` no canto (nunca mais dentro do flex) — só existia essa regra antes pra celular (`max-width:520px`); virou permanente, então o comportamento é o mesmo em qualquer largura, sem depender de breakpoint pra não quebrar.

**Testado nos dois formatos que existem** (a maioria das ~30 páginas não tem ícone no título, só número + texto — ex. Funil, Verba; um grupo menor tem, ex. Debriefing, Comparativo): Debriefing (ícone + 2 badges), Funil (sem ícone, com 1 badge), Comparativo (ícone + 1 badge) — mobile (390px) e desktop (1280px), accordion recolher/expandir e o painel "Seções" continuam funcionando.

**Seção nova numa página com ordem salva (25/11/26):** até aqui, uma seção que não existia quando a ordem foi salva (no `localStorage` ou numa visualização) ia para o **fim** da página. Agora o `migrarKeys` do `secoes.js` encaixa cada seção nova logo depois da seção que vem antes dela no HTML, ou no topo se ela for a primeira. O caso que motivou a mudança foi o "Resumo executivo" do perpétuo: ele é o topo da página e aparecia lá embaixo para quem já tinha ordem salva. Também desde 25/11, `data-sec-aberta` na `.section` deixa a seção aberta quando não há estado salvo (`padraoRecolhida`). Sem o atributo, só a 1ª seção abre.

**Versão do layout (`data-sec-versao`, 25/11/26):** o estado de trabalho (`bs-section-state:<página>`) é regravado a cada visita. Por isso reordenar seções no template não chegava a ninguém que já tivesse aberto a página: a ordem salva vencia sempre. Agora a página pode marcar um elemento com `data-sec-versao="<x>"`. Quando a versão salva no estado é diferente, o `secoes.js` descarta só a **ordem** salva, uma vez, e grava a versão nova. As seções recolhidas e ocultas e os apelidos continuam, e uma reordenação feita pela pessoa depois disso é respeitada. **Mudou a ordem das seções no template? Suba a versão.** A página de produto do perpétuo usa `perpetuo-3`, e o Resumo usa `perpetuo-resumo-1`, os dois no `.content`.

De quebra: as duas badges de lançamento do Debriefing (`.dbf-launch-badge`) perderam o "vs" — "vs PI-ABR-26" virou só "PI-ABR-26" — pedido explícito junto com o desenho.

## Título sem "Captação/Pré-Quali/Meta/Google/YouTube/TikTok" no texto — vira badge (2026-09-16)

Continuação do fix acima: usuário pediu pra tirar a palavra da etapa (Captação/Pré-Qualificação) e da plataforma (Meta/Google/YouTube/TikTok) do texto de ~19 títulos do Debriefing — a etapa já tinha tag automática, a plataforma não tinha nada. Sequência final pedida: **etapa → plataforma → lançamento atual → lançamento anterior**, todas as badges do mesmo tamanho.

**A pegadinha:** a tag automática (`detectTag()`, `bsInitAccordion()`) funciona escaneando palavra-chave **no texto visível** do título (`title.textContent`). Tirar a palavra do texto quebra a própria detecção que mostra a tag — sem "Captação" no texto, nada dispara o badge "Captação". Resolvido com um atributo `data-tag="Captação"` no `<div class="dbf-section-title">`, que `initAccordion()` agora lê **antes** de cair pra `detectTag(label)`:
```js
var forcedTag = title.getAttribute('data-tag');
return { ..., autoTag: forcedTag || detectTag(label) };
```
Só os ~19 títulos que tiveram a palavra removida ganharam `data-tag` explícito; o resto do sistema (as outras ~29 páginas) continua 100% por detecção automática, sem tocar em nada.

**Plataforma vira badge** — `plat_badge(nome)` (`debriefing/_macros.html`), logo + nome, mesmo tamanho de `.dbf-launch-badge`/`.bs-sec-tag` (11px/700/2px 8px/20px, unificado nos três pro pedido "mesmo tamanho das tag de lançamento"). Usado só nos títulos que tinham a palavra da plataforma solta no texto (ex.: "Top 5 Melhores Ads — Captação (Meta)" → "Top 5 Melhores Ads" + `plat_badge("Meta")`). As variantes por plataforma de "Top 5 Melhores Ads" trocaram o ícone principal de marca (`ti-brand-meta`/`ti-brand-youtube`) por `ti-trophy` genérico — mesmo ícone da variante combinada (Meta+Google), pra não ter 3 ícones diferentes pra 3 recortes do mesmo ranking.

**Ordem das badges já saía certa sem esforço extra:** `bsInitAccordion()` insere a tag automática **antes** do loop que aspira o resto do conteúdo original do título pra `.bs-sec-badges` — como cada template já escreve `{{ plat_badge(...) }}` antes de `.dbf-launch-badge` (atual) antes de `.dbf-launch-badge.prev` (anterior), a ordem final bate exatamente com "etapa → plataforma → lançamento → lançamento anterior" sem precisar de nenhuma lógica de reordenação.

## plat_badge() migrou pra fora do Debriefing + extensão pra 11 páginas (2026-09-16/17)

`plat_badge()` e `_PLAT_BADGE` saíram de `debriefing/_macros.html` pra `_macros_platform.html` (raiz de `templates/`, sem `{% extends %}`, mesmo padrão de `_macros_verba.html`) — pedido do usuário de estender a limpeza de título pras outras páginas, e não fazia sentido um macro genérico morar num caminho com "debriefing". CSS de `.dbf-plat-badge` foi atrás, de `debriefing.html` pra `base.html` (é usado em páginas que não são o Debriefing agora). Depois, outra sessão trocou o ícone branco simples por um círculo branco com o ícone colorido dentro (`.dbf-plat-badge-dot`) e acrescentou WhatsApp/Active Campaign ao dicionário — evolução coerente, não precisou de ajuste.

Mesma limpeza do Debriefing (tirar "Captação"/"Pré-Qualificação"/"Meta Ads"/"Google Ads"/"YouTube"/"TikTok" do texto do título, badge no lugar) estendida pra comparativo, criativos, dashboard, distribuição, funil, google, google-audiences, meta, perpétuo e pré-qualificação. Três armadilhas que apareceram só fora do Debriefing:

1. **"Meta" é ambíguo em português.** `meta.html` tem "Distribuição de Verba Meta Captação vs Meta Estratégica" — aqui "Meta" é a palavra comum (meta estratégica de alocação de verba: 70% Principal / 25% Potencial / 5% Reels), não a plataforma. Trocado por badge teria mudado o sentido da frase. Deixado sem tocar.
2. **Página 100% de uma plataforma/etapa não precisa do badge redundante.** `meta.html`, `google.html`, `meta-audiences`, `google-audiences` já têm "Meta Ads"/"Google Ads" no `<h1>` da página — todo badge de plataforma em toda seção seria ruído. Só a etapa (`Captação`) virou tag onde fazia sentido; a palavra da plataforma nem foi tocada nesses 4 arquivos. Mesma lógica em `pre_qualificacao.html` (h1 já diz "Pré-Qualificação") — a palavra saiu do texto, mas sem tag (senão toda seção da página ganharia a mesma tag óbvia).
3. **`funil.html` já tinha um sistema de badge de plataforma próprio** (SVG hardcoded, `.platform-badge`/`.section-title.platform-meta`/`.platform-google`, de uma feature anterior a este trabalho) — mantido como está (não fazia sentido ter dois sistemas de badge na mesma página); só a palavra duplicada ("Meta Ads -", "Google Ads -") saiu do texto do título, que antes repetia o que o badge já mostrava.

Testado: as 11 rotas devolvem 200 e a inspeção visual (Playwright, funil/pré-qualificação/ captação) confirma ordem e tamanho consistentes com o Debriefing.

## Bug corrigido: etapa "Replay" do Meta sempre caía em "Outros" (2026-09-16)

`categorizar_campanha_meta` (`frontend/db_readers/nomenclatura.py`) casa a chave da etapa contra o colchete **exato** da campanha (`f"[{chave}]" in camp`) — funciona para `[aula 1]`..`[aula 4]` porque a convenção de nome usa um número por colchete. Mas a etapa Replay nomeia a campanha como `[replay aula 1]`, `[replay aula 2]`... — **um colchete só**, com "replay" e o número da aula juntos. `ETAPA_MAP_META` só tinha as chaves genéricas `"replay"` e `"replay aulas"`, que nunca batem com `[replay aula N]` (não é match exato de colchete) — toda campanha de Replay do Meta caía em `"Outros"` e desaparecia de qualquer soma por etapa. O Google não tinha esse bug (casa por substring, não colchete exato), então o sintoma só aparecia no lado Meta.

**Descoberto via:** usuário comparou o relatório diário do Slack (`etl/budget_alert.py`) com o gasto real do PES-SET-26 e viu "Replay: Meta R$0,00" no dia em que a campanha Meta de Replay tinha gastado R$308,19 de verdade — o Google da mesma etapa aparecia certo, o que apontou pro classificador em vez da consulta às contas. Provavelmente afetava **todo lançamento anterior** que já rodou etapa Replay no Meta, não só esse.

**Fix:** adicionadas as chaves específicas `"replay aula 1"`..`"replay aula 4"` em `ETAPA_MAP_META`, mesmo padrão já usado pra `"aula 1"`..`"aula 4"`. `tests/test_nomenclatura.py` é um teste de equivalência contra uma fixture gerada pela implementação antiga (ver seção anterior) — 4 dos 1.311 casos mudaram de resultado de propósito (as 4 campanhas reais de Replay do Meta no banco: PES-MAR-26 aula 1/2/3, PES-SET-26 aula 1), fixture atualizada à mão pra refletir a classificação correta. Suite completa rodada depois do fix, sem outras regressões.

---

## "Vendas Hora a Hora" do dia 1 zerava sem product_ids no launch_config (2026-09-17)

**Sintoma:** em `/comparativo?launch_code=PES-SET-26`, o bloco "Dia 1 — Vendas Hora a Hora" não trazia nada na coluna do PES-MAI-26 (todos os checkpoints zerados), enquanto o resto da página — investimento, leads, vendas totais, ROAS do mesmo PES-MAI-26 — aparecia normalmente.

**Causa:** `read_dia1_sales` (`db_readers/sales.py`) só sabia consultar Hotmart/TMB por `codigo_do_produto`/`lancamento_id`, lidos de `hotmart_produto_ids`/`tmb_produto_ids` do `launch_config`. Quando essas listas vêm vazias, os `if hotmart_ids:` / `if tmb_ids:` pulavam a consulta inteira e os DataFrames ficavam vazios — sem erro, sem log, só zero. O PES-MAI-26 é o único lançamento regular com esses dois campos vazios no `launch_config` (o BV-25 também está vazio, mas não tem `abertura_oficial_carrinho`, então nem chega nessa parte).

Só o dia 1 quebrava porque o `read_vendas` **já tinha** o fallback que faltava aqui: quando não há product_ids, ele consulta por projeto (`SELECT projeto FROM dim_lancamentos`, aplicado via `CASE` em `produto ILIKE`) em vez de por ID. Todos os outros números do PES-MAI-26 no sistema já vinham por esse caminho — o dia 1 era a única leitura que não tinha o par.

**Fix:** mesmo fallback do `read_vendas` no `read_dia1_sales` — sem product_ids, filtra por projeto + o dia da abertura. Com product_ids, nada muda (cláusula e parâmetros idênticos aos de antes), então não há regressão nos lançamentos já configurados.

**Diferença entre os dois caminhos, medida no PES-MAI-26:** filtrar por projeto pega 4 vendas Hotmart a mais no dia (678 vs 674 às 22h, R$760 em R$1,61 mi — 0,4%), provavelmente produto TJ fora do ID principal. Optou-se por **não** preencher os product_ids do PES-MAI-26 no `launch_config`: mexer neles mudaria o total, o ROAS e o debriefing do lançamento inteiro retroativamente, já que hoje tudo dele é calculado pelo fallback de projeto. Do jeito que ficou, o dia 1 passa a bater com o resto dos números do próprio lançamento.

**Como conferir se volta a acontecer:** um lançamento com `abertura_oficial_carrinho` preenchida e dia 1 inteiro zerado (nenhum checkpoint com venda, nenhum "ainda não chegou") é o sintoma — checar `hotmart_produto_ids`/`tmb_produto_ids` e se `dim_lancamentos.projeto` existe pro código.

### Segundo caso, no dia da abertura: TMB entra sem `lancamento_id`

No dia 1 do PES-SET-26 (17/09/26) o TMB continuou zerado mesmo **com** `tmb_produto_ids` cadastrado (`29395`). Causa: a venda nova chega em `tmb_clean_oficial` com `lancamento_id` **NULL** — a classificação só vem depois (196 linhas de set/26 ainda nulas às 8h30, todas do dia). O filtro `lancamento_id = ANY(...)` não casa com NULL, então o dia da abertura — justamente quando a tela é mais olhada — lê zero, e só ficaria certo horas depois.

De novo o `read_vendas` já tratava: o retry dele do TMB dispara **sempre que o resultado vem vazio** (`if tmb_df.empty:`), não só quando faltam IDs. Por isso o total da página mostrava as vendas do dia e o dia 1 não. `read_dia1_sales` passou a fazer o mesmo retry por projeto.

**Efeito colateral aceito:** se um lançamento tiver de verdade zero venda TMB no dia 1, o retry passa a contar as vendas TMB daquele projeto no dia. É o mesmo comportamento que o `read_vendas` já tem desde antes, e no dia da abertura a venda do projeto é a do lançamento — preferiu-se a consistência entre os dois números à precisão teórica de um caso que não apareceu.

### O Hotmart guarda a data como epoch em milissegundos

Investigando o mesmo dia: `hotmart_clean_oficial.data_da_transacao` grava as vendas novas como epoch ms (`1789642687000`), não como `DD/MM/YYYY`. O SQL do dia 1 e o `_hm_data_sql` já tratam os dois formatos — mas **qualquer consulta manual com `LIKE '17/09/2026%'` devolve zero linhas e dá a impressão de que a tabela está parada**. Pra conferir por data, usar sempre o `_hm_data_sql`.

### O cache da página é de 60 min — no dia da abertura isso aparece

`frontend/cache.py::_CACHE_TTL` = 3600s, e `/comparativo` guarda o `ComparativoData` inteiro. Num dia normal ninguém nota; no dia 1, em que os checkpoints viram de hora em hora, um checkpoint que acabou de ficar válido pode levar até 1h pra aparecer. Não é bug do leitor — se o número bate no `read_dia1_sales` direto e não na tela, é cache.

Por isso `/comparativo` ganhou **`?ao_vivo=1`** (17/09/26), mesmo nome do que o `/debriefing` já usava. Não basta ignorar o cache da página: `read_comparativo` chama `read_vendas`, `read_meta` e `read_google`, que têm cache próprio (`_get_or_compute`) e devolveriam o valor velho do mesmo jeito. A rota usa o `force_refresh_start()`/`force_refresh_end()` do `frontend/cache.py` — o mesmo par que o re-aquecimento pós-ETL usa — que faz o `_get_or_compute` recomputar de forma síncrona e gravar por cima. O resultado ainda vai pro cache, então a visita normal seguinte já pega o número novo.

É **lento de propósito** (recalcula tudo, sem stale-while-revalidate): é botão de conferência no dia da abertura, não caminho de uso normal. Vale como padrão pra qualquer página cacheada que precise de um "confere agora" — copiar esse par, não só pular o `_get_cached`.

O botão "Atualizar agora" fica no `.hdr` da página (`.cmp-live-btn`, só o ícone abaixo de 640px), e com `?ao_vivo=1` ativo aparece um "Recalculado agora, sem cache" embaixo do subtítulo. Não tem estado de carregando próprio de propósito: o `base.html` já prende um overlay de carregamento em todo `a[href]` de conteúdo que navega na mesma aba (linha ~2407), então o clique já mostra o overlay com a frase durante o ~1min. Como o resultado vai pro cache, quem clica atualiza pra todo mundo, não só pra própria aba.

**Bônus do mesmo dia:** o bloco "O Paradoxo" (`.cmp-paradox`, `grid-template-columns: 1fr auto 1fr`) não tinha breakpoint e estourava a largura no celular — 285px de overflow a 375px, fazendo a **página inteira** rolar na horizontal. Empilhado abaixo de 768px, igual `.cmp-funnel-grid` e `.cmp-ads-grid` já faziam. Era pré-existente, não veio do botão.

### O aquecimento gravava numa chave que a rota nunca lia

Investigando por que a primeira abertura do `/comparativo` custava ~2min mesmo com o aquecimento ativo: a rota e o aquecimento montavam a chave do cache cada um por sua conta, e as duas divergiram.

| quem | chave | o que calculava |
|---|---|---|
| aquecimento (`fetch.py::f_comp`) | `PES-MAI-26_PES-SET-26` | `read_comparativo(launch, previous)` |
| rota (`/comparativo`) | `PES-MAI-26_PES-SET-26_PES-MAR-26` | `read_comparativo(launch, previous, previous2)` |

O sufixo entrou quando o dia 1 ganhou a variação da coluna "anterior" contra o ciclo dela mesma (o `previous2`); o aquecimento não foi junto. Resultado: ele pagava a consulta inteira, gravava numa chave órfã, e **toda** primeira visita recalculava do zero — inclusive depois de cada rodada do ETL. Ninguém percebeu porque não dá erro: só fica lento.

**Fix:** `comparativo_cache_key()` e `comparativo_cached()` em `services/fetch.py` são agora o único lugar que monta a chave e lê/grava essa entrada; rota e aquecimento chamam a mesma função, e o aquecimento passou a receber `previous2` (`warm_launch` já tinha a lista de lançamentos pra derivar). A lição vale além daqui: **chave de cache montada em dois lugares diverge** — quando mais de um caminho lê a mesma entrada, a chave tem dono único.

## Card "O Paradoxo" do /comparativo — ordem e gasto por plataforma (2026-09-17)

A ordem passou a ser **faturamento → vendas → investimento**, cada um com o detalhe por plataforma logo abaixo do total (pedido do usuário). A caixa de diferença do meio segue a mesma ordem. Plataforma com valor zero não é exibida (macro `plataformas()` em `comparativo.html`).

Dados novos em `ComparativoData`: `receita_hotmart_*`/`receita_tmb_*` (já vinham da consulta, só não eram expostos) e `inv_whatsapp_*`, de `read_whatsapp_messages`, que casa a janela do lançamento com as contas do produto em `config/whatsapp_accounts.yaml`.

**O total do card mudou.** Antes "Investimento" era só mídia de Captação (Meta+Google); agora é `inv_total_* = Meta + Google + WhatsApp`, senão o detalhe embaixo não fecharia com o total. No PES-SET-26 isso é R$ 577.327 → R$ 588.942, e a variação contra o PES-MAI-26 vai de -11,1% para -11,6%. `inv_a`/`inv_b` **continuam sendo só mídia** — são eles que alimentam ROAS, CPA e CPL no resto da página, e mexer neles mudaria essas métricas junto.

**TikTok entra desde 13/11/26** — `inv_tiktok_*` e `inv_tiktok_total_*`, de `tiktok_ads_daily` (ver "TikTok Ads entra no ETL"). Lançamento sem TikTok continua sem a linha (valor zero some).

---

## Método de pagamento vinha em dois idiomas e virava dois cards (2026-09-17)

No "Detalhamento de Vendas por Pagamento" (`/debriefing`) apareciam **CREDIT_CARD com 612 vendas e "Cartão de Crédito" com 1** — o mesmo método, contado duas vezes. Causa: `hotmart.py` agrupava por `metodo_de_pagamento` **cru**, e a coluna guarda os mesmos métodos em dois dialetos, conforme a época da venda:

| era | dialeto | exemplos |
|---|---|---|
| export CSV (início do projeto) | português | `Cartão de Crédito`, `Pix`, `Boleto Bancário` |
| API (atual) | inglês maiúsculo | `CREDIT_CARD`, `PIX`, `BILLET`, `APPLE_PAY` |

São 20 valores distintos na tabela, com **6 pares** que significam a mesma coisa: cartão, pix, boleto, Apple Pay, PayPal e Pix Automático. Depois de normalizar sobram 13 rótulos.

**Fix:** `_metodo_pagamento_pt()` em `_vendas_comum.py`, aplicado no `groupby` do `read_hotmart_details`. Valor não mapeado volta cru de propósito — aparecer em inglês na tela é o sinal de que entrou um método novo pra incluir no dicionário.

**Por que não reusar `_hm_metodo_label`:** ele classifica qualquer `installment` como "Recorrência", mas `HOTMART_INSTALLMENTS` é o parcelado da própria Hotmart, não assinatura — usá-lo aqui trocaria 373 vendas de categoria. Ele continua respondendo "Forma de Pagamento da Entrada", que é outra pergunta. Duas perguntas diferentes sobre a mesma coluna, dois normalizadores.

Na tela, os rótulos perderam o `text-transform: uppercase` (nome em português a 10px em caixa alta fica gritado) e o corte em 20 caracteres, que truncava `HOTMART_INSTALLMEN`.

### À vista x parcelado por método (2026-09-17)

Cada card do método ganhou a divisão entre à vista (1 parcela) e parcelado (2x+), pedida pra saber quanto do cartão é parcelado. Calculada **dentro do grupo do próprio método** (`quantidade_total_de_parcelas` do grupo, sem parcela informada = 1), não a partir dos campos `a_vista_qtd`/`parcelado_12x_qtd` que já existiam: aqueles são do lançamento inteiro e partem de um `df_regular` que tenta remover recorrência por índice, então não fechariam com o número do card. Do jeito que ficou, `a_vista + parcelado == qtd` em todo método — dá pra conferir somando na tela.

A linha só aparece quando há parcelado, senão Pix e Boleto (sempre à vista) ganhariam um "0 parcelado" que é só ruído.

### As duas seções de pagamento viraram uma (2026-09-17)

Havia duas seções respondendo quase a mesma coisa. Ficou **uma**: "Detalhamento de Vendas (Forma de Pagamento)", com barras + pizza por **faixa de parcelamento** e, embaixo, uma tabela por **método** — que era o conteúdo da seção de cards ("Detalhamento de Vendas por Pagamento"), removida.

**A pizza estava sobre um denominador falso.** A versão antiga tinha 5 barras (à vista, 12x, outros, Recorrência, entrada TMB) que somavam 1.586 num lançamento de 1.013 vendas — e a fatia "Recorrência 46,7%" saía dessa soma. A raiz é o `recorrencia_qtd`, que **não conta recorrência**: ele vem do `eh_por_parcela` do `_parcela_unica_info`, cuja condição é `tipo == "recuperador inteligente" or (tipo_vazio and tem_cobrancas)`. Toda venda da era API tem `tipo_de_cobranca` vazio e `quantidade_de_cobrancas` preenchido, então o segundo ramo casa com quase tudo: **740 de 752** no PES-SET-26. Pior, o contador incrementa no laço sobre o `df_paid` **antes** do drop das repetições, somando linhas que nem são venda — das 740, só **197** estavam no painel.

O flag está certo pro que existe: marcar que o valor gravado é o da PARCELA, pra multiplicar e chegar no faturamento. O erro foi reaproveitá-lo como contagem de vendas recorrentes. A barra foi **removida** e as faixas passaram a ser somadas a partir do `a_vista`/`parcelado_12x`/ `parcelado_outros` de cada método (`hotmart.py`), que são exclusivas e fecham com o total — aí a pizza volta a significar algo. `recorrencia_qtd`/`recorrencia_receita` não são lidos por ninguém; o comentário no `hotmart.py` foi corrigido, porque afirmava o contrário e foi o que gerou o erro.

Mudou a forma do `dbf` duas vezes no mesmo dia (a seção de cards entrou e saiu), então `SNAPSHOT_VERSION` foi 12 → 13 → 14. O manifesto **tem que** ser regravado com `ATUALIZAR_MANIFESTO=1 python -m pytest tests/test_dbf_contrato.py` — editar o JSON à mão não basta, porque ele guarda a versão também e o teste acusa "subiu a versão sem o dbf mudar de forma".

### Pendência: o painel soma 30 vendas a mais que o próprio cabeçalho

Já era assim antes desta correção. Na mesma seção, o cabeçalho diz "Hotmart: 662" (vem do `read_vendas`, que descarta linha de recorrência via `_parcela_unica_info`) e os cards somam 692 (vem do `read_hotmart_details.total_vendas`, que não descarta) — 30 de diferença, consistente dentro de cada leitor, divergente entre os dois. Não mexi: decidir se cobrança recorrente conta como venda nesse painel é escolha de negócio, não bug de código.

---

## Página de Afiliados — `/afiliados` (2026-09-18)

Lista quem vendeu pelo programa de afiliados da Hotmart, por lançamento. Entra no grupo **Vendas** do menu, ao lado de Vendas/Hotmart/TMB.

- `frontend/db_readers/afiliados.py::read_afiliados` — única consulta da página
- `frontend/models.py::AfiliadosSummary`
- `frontend/routes/vendas.py::afiliados_page` — não passa pelo `_fetch_all_data` de propósito: é uma consulta só, carregar Meta/Google/Typeform junto custaria mais que a página inteira
- `frontend/templates/afiliados.html`
- `ROUTE_PERMISSIONS["/afiliados"] = _DTLD` (admin/analista), igual às outras páginas de venda. Sem essa linha o default do middleware é `_ALL` e qualquer papel logado leria nome de afiliado e comissão — esconder o item do menu não é a trava.

### Só Hotmart

`tmb_clean_oficial` não tem nenhuma coluna de afiliado, então o item do menu segue `has_hotmart`, não `has_vendas`. Os campos que a Hotmart entrega, todos exibidos na página:

| coluna | o que é |
|---|---|
| `nome_do_a_afiliado_a` | nome do afiliado |
| `comissao_do_a_afiliado_a` | comissão em R$ |
| `venda_feita_como` | papel da conta na venda (Produtor / PRODUCER / Coprodutor) |
| `codigo_src` / `codigo_sck` | como o afiliado marca o tráfego |
| `canal_usado_para_venda` | Página de Produto Hotmart, Mercado da Plataforma… |
| `ferramenta_de_venda` | Produto principal / order bump / Hotmart Recomenda |

### A casa fica de fora — e por quê

`nome_do_a_afiliado_a` traz **"Aprovasim - Cursos, Treinamentos e Coaching Eireli" em 105.955 das 108.227 linhas** da base: toda venda do próprio produtor passa sob a indicação dela. Incluí-la faria a página repetir o faturamento total de `/hotmart` e enterrar os parceiros de verdade, que é o que a tela existe pra mostrar. O filtro está em `_SQL_SO_TERCEIROS`.

Dimensão real do programa, medida em 18/09/26: **43 vendas por afiliado parceiro em toda a história da conta (2022-2026)**, sendo 25 com comissão > 0. Nenhuma linha tem `venda_feita_como = 'Afiliado'` — a conta nunca vendeu *como* afiliado, só *recebeu* venda de afiliado. Uma página vazia aqui quase sempre é o retrato correto, não um bug de leitura.

### Janela do carrinho e o aviso de "fora da janela"

O recorte é o mesmo de `sales.py`: janela do carrinho de `launch_config`, com `dim_lancamentos` de fallback, e escopo por `hotmart_produto_ids` quando o wizard tem os ids (PES-MAI-26 está sem, então cai no CASE de projeto).

Só que **a venda por afiliado aqui é majoritariamente perpétua** — a Mentoria Vitalícia é vendida o ano inteiro, não no carrinho. Dos 20 casos de 2026, só 9 caem dentro de uma janela (PES-MAI-26). Por isso o leitor também conta as vendas do mesmo produto que ficaram **fora** da janela e o template as anuncia: sem esse número a página pareceria vazia quando o que não pega é o recorte.

### Perpétuo

**Implementado em 05/10/26.** `read_perpetuo` lê verba em `meta_ads_daily`/`google_ads_daily` pelo pseudo-lançamento `PERPETUO-*` (analytics) e venda em `hotmart_clean_oficial` pelo código do produto (banco **operacional**, via `_get_users_engine` + `_hm_data_sql`). O mapa vertical → produto vive em `VERTICALS`, no próprio leitor.

A venda **não é atribuída ao anúncio**: o perpétuo vende direto, sem captura de lead, e o `src` da Hotmart chega vazio porque os anúncios não o passam no link de checkout. Custo por venda e ROAS são **teto** — incluem orgânico, e-mail e régua —, e a página diz isso na tela. O que resolve é ad-ops, não código: `?src=` com o código da campanha no checkout dos anúncios `[compra]`.

`read_perpetuo_mensal(meses=6)` (07/10/26) dá o mesmo recorte por **mês civil fechado** e com as 4 verticais juntas, porque o seletor da página é em dias corridos (7/30/90) e nunca fecha um mês. A pergunta "quanto o perpétuo deu em agosto?" é do perpétuo inteiro. Até 25/11/26 essa seção ficava repetida nas 4 páginas de produto; desde então aparece só no Resumo (`/perpetuo`).

**Classificação (21/10/26):** sem a tag `[perpétuo]`, uma campanha cai num `PERPETUO-*` pelo fallback de `etl/launch_resolver.py` — `[compra]` + tag de produto e **nenhum** código de lançamento no nome. Até 21/10 o fallback exigia também `[frio]`, e as search `[compra][quente]` (R$ 7,5 mil, mai–ago/26) ficavam com `lancamento_codigo` NULL; foram reclassificadas no banco. Teste em `tests/test_launch_resolver_perpetuo.py`.

**Aviso de "sem dado" (18/11/26):** quando a vertical não tem linha no período, `read_perpetuo` busca o último dia com gasto (`_ultimo_dia_com_gasto`, Meta + Google pelo `PERPETUO-*`) e a página diz "sem veiculação desde DD/MM/AAAA" — o caso normal é campanha pausada (INSS desde 03/11, BB desde 22/10). O aviso antigo ("não foi renomeada / conta fora do ETL") fica só para vertical que nunca teve gasto.

**Resumo executivo e vendas por dia (25/11/26):** os cartões do topo viraram a seção "Resumo executivo" (`data-sec-key="perpetuo-resumo"`). Sem título, o bloco não era seção do accordion, e a barra de busca/Recolher/Expandir, que o `secoes.js` põe antes da 1ª seção com título, caía abaixo dos cartões. Logo depois vem "Vendas por dia": gráfico de barras (Chart.js) do período do seletor, com uma série só, vendas. Faturamento e investimento do dia aparecem no tooltip e numa tabela recolhível, sem segundo eixo. A série vem de `read_perpetuo()["serie_diaria"]`: `_vendas_por_dia` faz o mesmo recorte de `_vendas` (duas contas Hotmart, status aprovado, valor líquido) com `GROUP BY` dia, e `_serie_diaria` preenche os dias sem venda com zero e soma o investimento Meta + Google do dia. A soma dos dias bate com o cartão "Vendas do produto". Foi conferido em 7, 30 e 90 dias e no período livre. As duas seções levam `data-sec-aberta`, que as deixa abertas na primeira visita.

**Ordem da página de produto (25/11/26, pedido do Michel):** Resumo executivo → Vendas por dia → Criativos Meta → Criativos Google → Públicos.

**Cartões do topo (25/11/26, pedido do Michel):** no Resumo executivo da página de produto e no Painel executivo do Resumo, saíram **Leads/conversões e CPL** e entrou **ROAS (teto)**. O ROAS é o faturamento da Hotmart ÷ o investimento, com delta no modo comparar (`deltas.roas`, calculado em `read_perpetuo` e `read_perpetuo_resumo`). O custo por venda deixou de repetir o ROAS embaixo do número. **Vendas, valor e ROAS por criativo nas tabelas de criativos ficaram para depois:** precisam de colunas novas no banco (compras do pixel por anúncio), e o Michel preferiu não mexer no banco por enquanto. O código está pronto em `outputs/patches/perpetuo_vendas_por_criativo_2026-11-25.patch` (fora do git). A análise equivalente, feita pelas APIs, está no item 64 de [[ACOMPANHAMENTO_PERPETUO_MEQ]].

**Resumo do perpétuo, `/perpetuo` (25/11/26, pedido do Michel):** é o primeiro item do menu Perpétuo, acima das 4 verticais (`_build_perpetuo_nav_items`). A página é `perpetuo_resumo.html`, e a rota fica em `routes/media.py`, declarada antes de `/perpetuo/{vertical}`. Ela tem quatro seções:
- **Painel executivo:** cartões das 4 verticais somadas no período do seletor, com comparação ao período anterior.
- **Por produto:** investido, vendas, faturamento, participação no faturamento, custo por venda e ROAS de cada vertical, com link para a página dela. A vertical sem gasto no período leva o selo "sem anúncio no período".
- **Vendas por dia:** todas as verticais, com a venda de cada produto no tooltip e na tabela.
- **Mês a mês — todas as verticais:** saiu das 4 páginas de produto, onde estava repetida, e passou a existir só aqui.

O leitor é `read_perpetuo_resumo`, que soma `read_perpetuo` das 4 verticais. Por isso os números batem com as páginas de produto. Para a comparação, `read_perpetuo` passou a devolver também `prev`, com os valores absolutos do período anterior, porque delta em % não se soma.

O `page` do contexto é `perpetuo_resumo`, não `perpetuo`. O `page` vira o `data-page` do `<body>`, que é a chave da ordem das seções salva pelo `secoes.js`. Com a mesma chave, as versões de layout diferentes das duas páginas desfariam a ordem uma da outra a cada troca. O `nav_mode` continua `perpetuo`.

### Histórico de UTM por lançamento (`lead_utm_lancamento`)

A `leads` espelha o Active Campaign — **uma linha por contato** — e `etl_active_campaign.upsert()` a sobrescreve quando quem já está na base se cadastra num lançamento novo. Desde 07/10/26, **antes** de sobrescrever, o mesmo `upsert()` grava `lead_utm_lancamento` (`etl/historico_utm.py`), uma linha por `(contact_id, lancamento_codigo, trilha)`:

- mesmo lançamento → a **última** UTM vence (regra do Michel);
- lançamento diferente → linha nova; a do lançamento antigo **nunca é tocada**;
- `trilha` é `''` fora da Black; na Black separa Base Forte × Black Vitalícia (mesmo código BV-26). Guardar separado é a escolha reversível.

O código do lançamento vem **só** da própria `utm_campaign` — UTM que não nomeia lançamento não entra, e o fallback por pasta do modo CSV é ignorado.

O gancho fica **dentro** do `upsert()`, não no `main()`, porque `ressync_leads_ac.py` chama `upsert()` direto — e um ressync completo é a operação que apagaria tudo de uma vez. Roda **antes** da sobrescrita e falha alto: se o histórico não gravar, a `leads` fica como estava.

Semeado em 07/10/26 com o estado atual da `leads` (`semear_da_leads`, INSERT…SELECT no servidor, `DO NOTHING`): **1.898.635 linhas, 24 lançamentos**. A coluna `origem` separa `seed_leads`, `etl_ac`, `csv_ac`, `ressync_ac` e (no backfill) `export_ac`/`backup`.

**Os leitores ainda não usam a tabela** — o frontend segue lendo a `leads`. A migração (view com o formato da `leads`, atribuição primeiro) é o passo 3 de [[CONGELAR_ATRIBUICAO_LANCAMENTO]].

**Como as linhas de lançamentos antigos foram criadas (investigado 17/11/26, PI-AGO-26 e outros 10 de 2026):** a coluna `origem` não mede de onde o lead veio, mede **quando a carga passou pelo contato**. No PI-AGO-26, 240.727 linhas são `seed_leads` (semeadas em 22/09–07/10) e só 27 compradores estão nelas; **1.442 dos 1.797 compradores estão em 14.134 linhas `etl_ac` criadas num único dia (07/10/26)**, mais 326 em `export_ac` (backfill de 12/08). Taxa de compra: seed 0,01%, `etl_ac` 10,2%, `export_ac` 6,6%. A causa provável é o contato ter tido o registro mexido no Active Campaign naquele dia (comprador), enquanto o seed pegou o estado de `leads`, onde quem entrou depois noutro lançamento já tinha a UTM sobrescrita. Consequências: (1) **toda análise que filtre ou estratifique por `origem` mistura população**, não canal; (2) o UTM de cada linha é o último que nomeia o lançamento, mas a troca dentro do mesmo lançamento é rara (53 contatos em `lead_utm_historico` no PI-AGO-26), então o risco de «último toque» é pequeno; (3) `primeiro_visto_em` é a data em que o sistema viu a linha (a maioria cai em 22/09 e 07/10), **não a data do cadastro**: não serve como variável de score; (4) a tabela «Por anúncio» do bloco «Qualidade dos Leads» e a atribuição por cadastro seguem válidas para o UTM, mas a contagem de leads de lançamentos antigos depende dessa história de carga. Em lançamento ao vivo (PES-NOV-26) as linhas nascem na hora, sem esse efeito. **Dentro de cada estrato, o canal separa comprador de não comprador** (AUC 0,53–0,63 na maioria dos 11 lançamentos de 2026; Google > Meta nos recentes), então é sinal real.

Duas armadilhas pegas na construção: o DDL é uma **lista de comandos**, nunca dividido por `;` (comentário com ponto e vírgula quebrou a divisão); e o módulo usa o logger do projeto (o `logging` cru não tem handler no ETL e a linha de contagem sumia).

### Aluno × não aluno nos grupos (`frontend/db_readers/whatsapp_alunos.py`, 08/10/26)

Seção da `/whatsapp`, **só em lançamento Black**. Cruza os membros da tabela de grupo (resolvida com os mesmos apelidos de `whatsapp_groups`) com a régua `aluno_regua`, carregada de arquivo por `scripts/carregar_regua_alunos.py` (foto; recarregar substitui tudo). Regra, em SQL no servidor: a plataforma decide quem é aluno — telefone (DDD + 8) e, sem casamento, telefone → e-mail no CRM → e-mail na plataforma; a lista de ex-aluno do Active só marca ex-aluno de quem não é ativo. ~15 s (o casamento por e-mail varre a `leads`), cache de 1h com recálculo em segundo plano e aquecido junto com o WhatsApp. Conferido contra a análise manual de 05/10: 11 diferenças em 16.614 números.

### Alerta de orçamento na Black (`etl/budget_alert.py`, 08/10/26)

O classificador de campanha (`categorizar_campanha_meta/_google`) só usa o vocabulário da Black quando recebe o **código do lançamento**. O alerta chamava sem ele em quatro pontos, e as campanhas da BV-26 viravam "Outros": nenhuma etapa contava como ativa, o alerta anunciou Aquecimento "encerrado, R$ 0,00", marcou a etapa como pausada e parou de reportar a Black. Agora toda chamada passa `codigo`. Junto: etapa que **nunca gastou** (WhatsApp manual, Reserva) não é mais anunciada como "encerrada" — fica pausada em silêncio. Detalhe no item 204 do `MUDANCAS_BV-26`.

**Regra geral que isso reforça:** toda chamada a classificador de campanha passa o código do lançamento, mesmo onde hoje só há lançamento normal.

### Vigia do ETL (`frontend/services/vigia_etl.py`)

**O site avisa quando o ETL para, porque o ETL parado não consegue avisar que parou.** São serviços separados no EasyPanel. A cada 15 min (primeira rodada 5 min depois do boot) o site lê o `etl_runs` e o histórico de UTM e acusa dois problemas:

1. **ETL parado** — fonte crítica sem carga OK além do limite: Meta e Google 2h, Active Campaign 3h (~4x a cadência real medida no `etl_runs`: 30 min e 60 min).
2. **Histórico não grava** — o Active Campaign carrega mas o `lead_utm_lancamento` não é escrito há mais de 3h. Foi o estado real de 07/10/26 às 16:24: site atualizado, serviço do ETL ainda com o código antigo, reescrevendo 16.271 leads sem gravar histórico. Com o AC parado, só o primeiro aviso sai (o segundo seria consequência).

**Mensagem no Google Chat** (desde 01/12/26, quando o Slack da Brabo fechou), no mesmo espaço do alerta de orçamento ("Orçamento"), pelo webhook `GCHAT_WEBHOOK_URL`. **Essa variável precisa existir no serviço do site** (`brabo-analytics`), não só no do ETL; sem ela o vigia cai no Slack antigo (`SLACK_BOT_TOKEN`/`SLACK_BUDGET_CHANNEL`), e sem nenhum dos dois avisa só na tela e loga um aviso. Emoji vai em Unicode (⚠️ 🚨 ✅): o código `:warning:` do Slack aparece como texto cru no Chat. A mensagem é cortada em 30.000 bytes, porque o Chat recusa acima de 32.000. Uma mensagem quando o problema aparece, lembrete a cada 6h, e uma quando normaliza. Estado em memória: depois de um restart, no máximo uma mensagem repetida.

**Na tela**, faixa vermelha no topo de todas as páginas, vinda do mesmo estado (zero consulta por página). A faixa antiga de "dados desatualizados" (`ETL_STALE_HOURS`, 25h) fica escondida quando o vigia já acusou.

Antes disso ninguém era avisado: a faixa de 25h só aparecia para quem abrisse o site, e o canal de falha do próprio ETL (`ERROR_WEBHOOK_URL`) estava vazio.

A checagem do histórico usa `ORDER BY ultimo_visto_em DESC LIMIT 1` sobre o índice `idx_lead_utm_lancamento_visto` — 0,1 s, contra 3,5 s do `max()`. Precisou de `ANALYZE` depois da semeadura de 1,9 mi de linhas, senão o planejador ignorava o índice.

**Correção junto:** `ler_congelada` chamava `criar_tabela()` a cada leitura — `ALTER TABLE ... ADD COLUMN IF NOT EXISTS` pega lock exclusivo mesmo com a coluna existindo, e isso rodava a cada atribuição de cada página. Leitura não faz mais DDL; quem cria é quem grava.

### `/whatsapp` na Black: dois blocos, Vitalícia e Base Forte (10/10/26)

Num lançamento normal a página tem dois blocos de grupos (Normais e VIP). Na Black são a **Black Vitalícia** (bloco principal: tabela `BV_26`, grupos "Desconto Black Vitalícia" e "Black Vitalícia 2026") e a **Base Forte** (segundo bloco: `base_forte`, gravada com o nome da trilha — `APELIDOS_ARMAZENAMENTO`). Quem decide é `whatsapp_groups._candidatos_tabelas`; os rótulos vêm de `src.constants.rotulos_blocos_whatsapp`. Na série diária do Sheets (`whatsapp_sheets`) as linhas do código `base-forte` viram o bloco `vip` e as de `BV-26` o `normal`. A seção de aluno × não aluno (`whatsapp_alunos`) é calculada por bloco (`"vitalicia"` | `"base_forte"`).

Armadilha que originou isto: o seletor de tabela pega **a primeira candidata com linhas**. Com a `base_forte` na frente, a `BV_26` — vazia até 09/10 — nunca era relida depois de preenchida.

### As páginas passaram a ler o ESTADO, não a `leads` (08/10/26)

**Por quê.** A `leads` tem uma linha por contato; quem se cadastrou depois em outro lançamento some do anterior, junto com a UTM. Medido no PI-AGO-26: **1,9% dos leads mas 18,1% dos compradores** (quem se perde compra 11,6x mais). O estado (`lead_utm_lancamento`) tem uma linha por (contato, lançamento) e é de 10 a 80x mais rápido: contagem do lançamento 0,29 s contra 7,2 s; UTM dos 2,5 mil compradores 0,09 s contra 7,7 s.

**O que leem o estado agora:** a atribuição de vendas (`read_ac_leads_for_attribution`), `read_vendas_consolidado` (leads no CRM e compradores no CRM), as contagens de `core.py` e `whatsapp_groups`, `read_utm_cobertura`, `read_term_campaign_map`, `read_vendas_por_dia_cadastro`, `caminho_comprador`, a busca de compradores em `ads_meta`/`ads_google`, `sorteio` e as consultas de `typeform` (respondente × lead, perfil por anúncio, pesquisa de engajamento). Contagem passa a ser `COUNT(DISTINCT contact_id)`: na Black há uma linha por trilha.

**O que continua na `leads`, e por quê.** `read_leads` (série por dia e por UTM): ela precisa de `created_at` de todos os contatos, que não está no estado, e várias consultas dela se somam na mesma página — misturar as duas fontes faria os totais não fecharem. O `_date_clause` do comparativo (filtro por data de criação), a detecção de lançamentos, as consultas de tags de lançamentos anteriores e a de e-book (dependem de `leads.id` e do `lancamento_codigo` como "lançamento atual do contato"). O passo por telefone da atribuição também lê a `leads` (não há índice por telefone), mas agora só para quem não casou por e-mail.

**Nada cai.** O estado é um superconjunto do que `leads WHERE lancamento_codigo = X` devolvia: (a) `seed_leads`: o que a `leads` tinha em 07/10/26; (b) `export_ac`: o backfill dos exports do Active da época; (c) `seed_fallback`: 20.601 contatos que a `leads` marca com o lançamento pelo caminho legado do modo CSV, sem UTM que o nomeie; (d) `trigger`: tudo daqui para frente. Conferido nos 10 lançamentos: contagem do estado >= `leads` em todos (PI-AGO-26 267.200 → 272.076), compradores no CRM >= em todos (PI-AGO-26 1.473 → 1.799), cobertura de UTM idêntica.

**Regra do backfill (estendida em 08/10/26).** Código do lançamento na `utm_campaign` sempre vale. Quando a campanha **não nomeia nenhum lançamento**, vale o código nos outros campos (nome do anúncio em `utm_term`, nome do público em `utm_content`): os primeiros lançamentos (PBB-JUN-26, PES-MAI-26, PI-JAN-26) nomeavam a campanha só com a data. Se a campanha nomeia **outro** lançamento, não vale: o anúncio pode ter sido reaproveitado. A extensão acrescentou 2.793 contatos, 2.734 no PBB-JUN-26.

**Resultado na atribuição (10 lançamentos fechados):** compradores rastreados **12.467 → 13.698 (+1.231)**, idêntico ao que a trava (`atribuicao_congelada`) já dava — a trava vira rede de segurança, não mais remendo. Fica o `lead_utm_lancamento` como fonte única; `leads_por_lancamento` (visão com junção) foi criada e **não é usada**: 18 a 60 s nas leituras grandes, contra 7 s da própria `leads`.

**Limite conhecido.** Um carregamento pelo modo CSV (plano B) que marque o lançamento só pela pasta, sem UTM que o nomeie, não entra no estado em tempo real (o trigger só registra UTM que nomeia o lançamento) e não aparece nas contagens novas. Só vale para lançamentos antigos, já semeados.

### Trigger do histórico de UTM (`etl/historico_utm_trigger.py`) — INSTALADO em 08/10/26

**Estado: instalado na `leads` de produção em 08/10/26 (~14:57 BRT), com o ok do Michel.** Teste de fumaça no trigger real passou (grava um contato sintético, confere e desfaz). A primeira carga do Active depois da instalação terminou `ok` com 13.496 leads gravados — o trigger não atrapalha a gravação — e ele registrou por conta própria um caso real (contato que trocou para a UTM `pbb-out-25`).

**O passo antigo do ETL foi removido do código** (`gravar_historico_antes` em `etl_active_campaign.upsert`): ele gravava o estado ANTES da `leads`, e por isso escondia do trigger a troca de UTM vinda do ETL. Medido logo após a instalação: o ETL de produção, ainda com o passo antigo, regravou o estado de 12.803 contatos (origem `etl_ac`) e o histórico ficou em 0. **Só passa a registrar as trocas vindas do ETL depois do deploy do serviço do ETL com este código.** Não registra o que não mudou: a carga horária reenvia os mesmos contatos e o trigger só age quando o contato é novo ou a UTM mudou.


O problema é o mesmo do `lead_utm_lancamento` (a `leads` guarda uma linha por contato e quem grava nela sobrescreve a UTM), mas a captura sai do Python e vai para **dentro do banco**: um trigger na `leads` que dispara na mesma gravação de qualquer escritor — nosso ETL, o upsert em tempo real do Mateus, qualquer um futuro. **Zero requisição a mais**, em tempo real, sem ninguém mudar código. É o padrão de mercado do audit trigger: tabela de estado atual + tabela de histórico.

**Duas tabelas, sem duplicar:**
- `lead_utm_lancamento` (já existe, 1,9 mi de linhas): o **estado atual**, uma linha por (contato, lançamento, trilha). É o que as páginas vão ler. Ganha a coluna `utm_desde`.
- `lead_utm_historico` (nova): só as UTMs **substituídas**. Dentro do mesmo lançamento a UTM quase não muda (11 a 57 contatos por lançamento, <0,1%), então é pequena. Uma cópia completa de todo toque seria 99,9% repetida num banco que já está com 8,9 GB.
- Lançamento diferente é outra chave no estado: a linha do lançamento antigo **nunca é tocada**. Primeiro toque = o registro mais antigo do histórico, ou o próprio estado se não houve troca.

**Como o trigger é seguro** (um defeito nele poderia bloquear a gravação na `leads`): `EXCEPTION WHEN OTHERS` vira WARNING — se o histórico falhar, a `leads` grava do mesmo jeito; `SECURITY DEFINER` — escritor sem permissão nas tabelas novas não faz falhar em silêncio; dispara **por comando** com tabelas de transição (uma inserção em lote, não uma por linha); só age quando o contato é novo ou a UTM mudou; só entra UTM que nomeia um lançamento (`link_bio`, `{{campaign.name}}` e orgânico não entram).

**Provas (`tests/test_trigger_utm.py`, 12 casos, numa transação desfeita no fim):** contato novo; UTM sem código não entra; UTM nova no mesmo lançamento guarda a antiga; outro lançamento não toca no anterior; trilhas da Black separadas; atualizar outra coisa não faz nada; voltar à UTM anterior não duplica; maiúscula/espaço não criam UTM nova; **falha no histórico não derruba a `leads`**; lote de 20 mil; regex do código igual à do Python sobre nomes reais. Quebrando o trigger de propósito, 3 testes falham. Custo: 20 mil contatos em 1 comando = +1,2 s; um cadastro isolado ~20 ms com e sem trigger (dentro do ruído).

**Instalar/reverter:** `python scripts/instalar_trigger_utm.py --instalar | --verificar | --remover` (uma transação, `lock_timeout` curto com nova tentativa porque o ETL grava em transações de minutos). `--remover` desliga os triggers e mantém as tabelas e os dados.

### Trava da atribuição (`atribuicao_congelada`)

`_sales_attribution` casa comprador com lead por `leads.lancamento_codigo`. A `leads` tem **uma linha por contato**, então quando a pessoa entra num lançamento novo a linha é reescrita e o lançamento antigo perde o comprador junto com a UTM — 32% a 41% em todo lançamento fechado (medido em 07/10/26, seção 13 de [[METODOLOGIA_EXTRACAO_DADOS]]).

`atribuicao_congelada` guarda a **melhor UTM já observada** por (lançamento, comprador), com o `score` do próprio `_utm_score`. `_sales_attribution` semeia `buyer_utms` com ela **antes** de ler a `leads`; o dado ao vivo só substitui com score maior. Gravação monotônica (`ON CONFLICT ... WHERE EXCLUDED.score > ...`), então congelar de novo nunca piora.

Semear antes, e não depois, é o que faz a trava valer no pior caso — a `leads` não devolver linha nenhuma. Nesse caso o DataFrame vem sem `phone`/`email_norm` (retorno antecipado de `read_ac_leads_for_attribution`), por isso a cascata de telefone tem guarda de vazio.

Alimentada por `scripts/congelar_atribuicao.py --desde-a-live`, que o `etl/scheduler.py` roda **todo dia às 4h10** (job `congelar_atribuicao`, em subprocesso, timeout 30 min, alerta no webhook se falhar) para os lançamentos cuja primeira live já aconteceu.

O que já tinha sido perdido antes da trava foi remontado por `scripts/recuperar_utms_export_ac.py`, a partir dos exports do AC da época em `analises/[LANC]/Active Campaign/` — só UTM que nomeia o lançamento, gravada com `origem = 'export_ac'`. A coluna `origem` separa medida do dia (`ao_vivo`) de história remontada.

`ler_congelada` só engole "relation does not exist" — qualquer outro erro sobe. Engolir qualquer "does not exist" fez a trava devolver vazio quando uma coluna nova ainda não existia (pego no mesmo dia em que foi escrito).

### Lista de cadastrados do lançamento (Meta + Google, job diário)

A regra SEG-4 manda excluir o cadastrado do lançamento atual em todo grupo de captação e pré-quali. O público de site `[SITE] Cadastrados [<LANC>]` sozinho não serve: só entra quem o pixel/tag registrou na página de obrigado e a plataforma identificou. No PES-NOV-26 eram 5–11 mil de 37,7 mil leads (MUDANCAS itens 107–108). Desde 30/10/26 cada lançamento em captação tem também uma lista de clientes tirada da tabela `leads`: Meta `[Lista] Cadastrados [<LANC>]`, na conta de públicos da CA2, compartilhada com as contas de campanha; Google `[LISTA] Cadastrados [<LANC>] - 540 dias`, pela Data Manager.

`scripts/ads/listas_cadastrados.py` cria (`--criar`) e atualiza. `etl/scheduler.py` roda `--ativos` **todo dia às 4h40** (job `listas_cadastrados`, subprocesso, timeout 30 min, alerta no webhook se falhar). Os lançamentos e IDs ficam em `scripts/ads/padroes.py::LISTAS_CADASTRADOS`, cada um até a data `ate`. **As duas listas só crescem** (Meta `POST /users`; a Data Manager só acrescenta). A `leads` tem uma linha por contato, então quem se cadastra no lançamento seguinte some da consulta; substituir tiraria essa pessoa da exclusão. O Google descarta a ingestão feita no mesmo dia da criação (VER-5), por isso o job pula o Google no dia `google_criada`. O Meta recusa atualização enquanto a carga anterior ainda processa (erro 2650/1870145): nesse caso o job falha e alerta. Depende de `google-ads-datamanager` (no `requirements.txt` desde 30/10/26) e de o `GOOGLE_ADS_REFRESH_TOKEN` do servidor ter o escopo `datamanager`.

### Apelidos de armazenamento (`APELIDOS_ARMAZENAMENTO`)

Quando o dado de um lançamento foi gravado sob um nome que **não** é o código do lançamento, o apelido fica em `src/constants.py::APELIDOS_ARMAZENAMENTO` — num lugar só, não espalhado pelos leitores. Hoje tem uma entrada: a automação de grupos de WhatsApp gravou a Black como a trilha, então `BV-26` → (`base_forte`, `base-forte`).

Isso fazia a `/whatsapp?launch_code=BV-26` abrir **toda zerada** (07/10/26), e a armadilha vale registrar: a tabela `BV_26` **existe e tem 0 linhas**. `_escolhe_tabela` prefere a primeira candidata *com* linhas, mas `base_forte` não estava entre as candidatas — então ele caía na vazia e devolvia zero em vez de nada. Zero e "sem dado" são diagnósticos diferentes.

A mesma página tinha um segundo problema, de outra natureza: `read_whatsapp_messages` filtra conta por `product` do prefixo do lançamento, e **a Black é multiproduto** — roda nos números dos três experts e nenhuma conta tem `product: BV`. Para o prefixo `BV` valem todas as contas com produto identificado; `product: null` (institucional não confirmado) continua fora.

O conserto definitivo dos dois é upstream — a automação gravar o código do lançamento —, mas enquanto não for, o apelido resolve na leitura.

---

## "Conversões" da landing page contavam disparo de evento, não pessoa (2026-09-18)

**Sintoma:** o usuário estranhou 1.000 conversões numa LP de Pré-Qualificação do PES-SET-26 — 22,1% de 4.527 sessões, enquanto a versão `-pq-yt` da mesma página fazia 3,7%.

**Causa:** `read_landing_pages_por_etapa` usava `ga4_daily.key_events`, que é **contagem de disparos**, não de pessoas. Medindo pelo `ga4_events_daily`, o evento ocorreu em **636 sessões** e disparou **1.000 vezes** — 1,57x por sessão. Vale pra tudo: a LP de Captação v7 mostrava 20.098 com o evento em 11.318 sessões (1,78x). A prova de que estava errado estava na própria tela: as páginas de obrigado passavam de **100% de taxa de conversão**, o que é impossível.

**Qual evento é o quê** (configuração do GA4, confirmada pelo usuário em 18/09/26 e já descrita no `read_conversao_pagina_captura` desde 06/09/26):

| evento | quando dispara |
|---|---|
| `generate_lead` | a pessoa preencheu o formulário e caiu na página de obrigado — **é o lead** |
| `qualify_lead` | clicou no botão pra entrar no grupo de WhatsApp |

Só o `qualify_lead` está marcado como key event no GA4, então `ga4_daily.key_events` era igual ao `qualify_lead` (conferido linha a linha) — a tabela mostrava a etapa errada do funil, e em contagem de disparo.

**Fix:** a tabela passou a ler o `ga4_events_daily` por sessão, com as duas etapas em colunas separadas: Leads (`generate_lead`) e Grupo WhatsApp (`qualify_lead`). `read_conversao_pagina_captura`, no mesmo arquivo, já fazia assim — este leitor é que estava fora do padrão.

PES-SET-26, Pré-Quali `-pq-fb`: de "1.000 conversões (22,1%)" para **753 leads (16,6%) e 636 no WhatsApp (14,0%)**. Nenhuma taxa passa de 100% agora.

**Pendência conhecida:** boa parte do tráfego dessa LP fica de fora do recorte. O `lancamento_codigo` do `ga4_daily` vem do **nome da campanha** (`resolve_launch_code`), então sessão sem campanha atribuída entra como NULL — a mesma página tem ~10.908 sessões nesse estado, contra 4.527 dentro do lançamento. A etapa já é classificada pelo path da LP (`_etapa_from_landing_page`); dá pra derivar o lançamento do path também, mas isso muda o recorte de todos os números de GA4 e não foi feito agora.

## Egress — o backup do Typeform materializado (2026-09-18)

Medindo o egress restante **por byte** em vez de por linha, o quadro se inverteu: o `read_meta` liderava em número de linhas (51 milhões), mas cada linha tem 333 bytes. O Typeform tinha menos linhas e **4,8 KB cada**, por causa do `answers` (jsonb).

| Consulta | Linhas/dia | Bytes/linha | GB/dia |
|---|---|---|---|
| Typeform `SELECT *` | 8,3 M | 4.791 | **41,4** |
| Typeform 4 colunas | 7,1 M | 4.889 | **34,8** |
| Pesquisa nova (`jsonb_object_agg`) | 5,6 M | 1.309 | 7,4 |
| `read_meta` + `read_google` | 17,7 M | 333 | 5,9 |

São 636 MB por ciclo de pré-aquecimento só de Typeform — a 2 ciclos/hora, 0,92 TB/mês. Sozinho explica o alerta de ~1 TB do Supabase. E o dado é **backup congelado** (última escrita entre 18/08 e 01/09) de três lançamentos encerrados; os ativos usam o sistema de pesquisa novo e têm zero.

**Lição de método:** ranquear consumo por número de linhas engana. `scripts/checar_egress.py` conta linhas e por isso apontou o alvo errado por dois dias.

### O que foi feito

`typeform_respostas_valores` guarda a mesma informação com o `answers` trocado pelos valores que o frontend de fato usa. O `answers` carrega o metadado do Typeform (id, tipo e ref de cada resposta) que `_reconstruct_tabular_df` descarta na hora.

- **464 MB → 48 MB** por leitura do PI-AGO-26 (9,7×)
- A extração roda no servidor (`jsonb_array_elements` + `jsonb_object_agg`), então recriar a tabela **não gera egress**
- Recriação: `python scripts/materializar_typeform.py` (SQL em `etl/materializar_typeform.sql`). Só necessária se `typeform_respostas` receber dado novo — hoje só por execução manual de `etl_typeform.py`

**Resolve junto a falha intermitente:** `read_typeform` do PI-AGO-26 levava ~33s contra o `statement_timeout` de 30s e falhava cerca de metade das vezes (o sintoma aparecia como `DatabaseError`/`SSL connection has been closed`, não como timeout). Depois: três execuções seguidas OK, com `total_tf=47.140` e `total_tf_raw=48.431` idênticos aos valores históricos.

### Duas armadilhas na conversão

A extração em SQL precisou replicar detalhes do Python que, se ignorados, mudariam a saída:

- `str(True)` no Python dá `"True"`; o `->>` do Postgres dá `"true"`.
- Quando o mesmo título aparece duas vezes, o dict do Python fica com o **último** da lista — daí o `WITH ORDINALITY` e o `ORDER BY ord` no `jsonb_object_agg`.

Validação: 360 respostas de 6 formulários comparadas campo a campo contra `_reconstruct_tabular_df`, **zero diferenças**.

### Efeito colateral corrigido: top de estados desempatado

Trocar a origem da leitura reordenou estados **empatados** no top-10 (`top_estados_comp`), sem nenhum número mudar: o `value_counts()` do pandas mantém a ordem de aparição entre contagens iguais. Agora o desempate é pelo nome do estado, o que torna a lista estável independente da ordem em que as linhas chegam.

`total_tf_raw` continua contando a fonte original, incluindo resposta sem e-mail válido (que a tabela materializada não tem, porque `_reconstruct_tabular_df` também as descarta) — por isso `_contar_respostas_brutas` faz um `COUNT(*)` à parte, de uma linha só.

---

## Print da landing page: captura própria no lugar do thum.io (2026-09-18)

A miniatura da LP no "Landing Pages que Mais Converteram" passou a ser **print nosso, guardado no banco**. O thum.io (serviço público, adotado em 16/09) resolvia sem infra, mas não dava controle de nada: renderizava a versão responsiva por padrão, decidia sozinho quando recapturar e ia à rede a cada carregamento da página.

| peça | onde |
|---|---|
| tabela | `lp_screenshots` (banco analytics), `landing_page` como PK |
| captura | `scripts/capturar_lps.py --lancamento PES-SET-26` |
| rota | `GET /api/lp-screenshot/{landing_page}` |
| miniatura | macro `lp_thumb` no `debriefing.html`, 300px de largura |

**Por que script e não parte do app.** A captura exige Chromium (~400MB via Playwright) e a imagem de produção é uma `python:3.14-slim` (3.10 até 26/11/26). Rodando a captura fora do container, o deploy continua leve — o app só lê bytes do banco, sem nenhuma dependência nova. O custo é a recaptura ser manual, o que casa com o fato de a LP mudar poucas vezes por lançamento. Se um dia isso tiver que ser automático, aí sim entra `playwright` no `requirements.txt` e `playwright install --with-deps chromium` no Dockerfile — decisão consciente, não esquecimento. Por isso o `playwright` **não** está no requirements: quem captura instala à parte.

**Layout desktop com arquivo pequeno.** Estreitar o viewport pra diminuir a imagem renderizaria o layout mobile, que é justamente o defeito do thum.io. A saída é `device_scale_factor=0.5`: a página é montada em 1280px CSS (desktop) e o arquivo sai com 640px de largura. Exibida a 300px, ainda sobra resolução pra tela retina.

**Captura é da página inteira, exibição não.** `full_page=True` guarda a página toda, mas a célula mostra só o topo com `max-height` — a imagem tem milhares de pixels de altura e esticaria a linha da tabela. O print completo fica acessível pela URL da rota.

**Duas armadilhas que custaram as primeiras tentativas:**

1. `wait_until="networkidle"` **não funciona nessas LPs.** Elas têm pixel de rastreamento, player de vídeo e polling, então a rede nunca fica ociosa: o `goto` estourou 60s em **100%** das páginas. O certo é esperar `domcontentloaded` + `load` (com o `load` opcional) — pro print o que importa é o DOM montado, não a rede parar.
2. **O domínio das LPs está atrás do Cloudflare**, que barra o User-Agent padrão do Playwright (`HeadlessChrome`). A primeira captura gravou, sem erro nenhum, a tela "Um momento…" do desafio no lugar da página — o defeito só apareceu quando abri a imagem. Basta um User-Agent de navegador real; testei as quatro combinações (headless shell, headless+UA, Chrome real headless, Chrome real com janela) e só a do UA padrão é barrada. O script agora **falha alto** se detectar o desafio, em vez de gravar a imagem errada.

**Página sem captura não quebra a coluna:** o `<img>` tem `onerror` que cai no thum.io. A rota só lê bytes do banco pela chave, nunca busca URL em tempo de request — não dá pra usá-la pra fazer o servidor acessar endereço arbitrário.

---

## Landing pages do PBB nunca apareceram na tabela — o nome da LP não tem o "P" (2026-09-18)

Ao capturar os prints do PBB-AGO-26, saíram 9 páginas e **todas eram de obrigado** (`/obg-...`), nenhuma LP. Não era falta de atribuição: as LPs têm `lancamento_codigo` preenchido e **371.323 sessões** em 9 páginas.

**Causa:** `_etapa_from_landing_page` exige o código do lançamento inteiro dentro do path, e a LP do PBB não tem o "P":

| página | path | contém `pbb-ago-26`? |
|---|---|---|
| landing page | `/projeto-bb-ago-26-v2` | **não** (é `projeto-bb-`) |
| obrigado | `/obg-pbb-ago-26-v2` | sim |

Por isso só as páginas de obrigado passavam no filtro. Valia para **todos** os lançamentos do produto — PBB-FEV-26, PBB-ABR-26, PBB-JUN-26 e PBB-AGO-26, todos com 0 LPs listadas. INSS e TJ-SP não sofrem porque o path repete o código inteiro (`projeto-inss-pi-ago-26`, `projeto-escrevente-pes-set-26`).

**Fix:** aceitar também o slug sem a primeira letra (`bb-ago-26`). Não corre risco de pegar lançamento vizinho porque o mês/ano continua no meio do termo — conferido que nenhum lançamento passa a listar página de outro. PBB-AGO-26 foi de 0 para 9 LPs; PES-SET-26 e PI-AGO-26 não mudaram.

### Print: recortar na largura do viewport, não na do documento

A v5 do PBB-AGO-26 tem um marquee que estica o `scrollWidth` para **7.975px**. Com `full_page` puro, o print saía um retângulo quase vazio com o conteúdo espremido em 13% da imagem. A captura agora usa `clip` fixo na largura do viewport (1280) e teto de 6.000px de altura. Várias outras LPs também estouravam de leve (1.492, 1.658) — o recorte normaliza todas.

### Segunda rodada: não precisamos dos valores, só do e-mail (2026-09-18)

A materialização cortou 9,7×, mas a pergunta certa era outra: **precisamos ler a tabela toda?** Não — e nem os valores.

O `TypeformSummary` tem 45 campos e **todos são agregados**: percentuais por categoria, listas de top-10, contagens. Nenhum precisa da linha individual. Só que há um detalhe decisivo:

**Nenhum formulário tem título de pergunta legível.** As chaves são todas id de campo (`fAY7LnIKilfk`) — conferido nas 697 mil respostas, zero com título. O backup não guardou `field.title` e a conta foi cancelada antes de o mapeamento id→título ser salvo. Como toda a demografia (gênero, situação, nível, idade, obstáculos, estado) é descoberta procurando o **nome** da pergunta, nada casa e essas seções saem vazias de qualquer jeito.

Ou seja: o sistema transportava 48 MB de valores para alimentar seções que retornam `{}`.

O que de fato se usa das respostas do Typeform é o **e-mail** — cruzamentos com CRM e compradores, contagem, e o fallback de estado pelo CSV local (que casa por e-mail). Então `_registros_materializados` só traz `valores` quando `_tem_titulo_legivel` encontra alguma pergunta com nome de verdade. A checagem fica no código em vez de a decisão ser assumida: se o mapeamento for recuperado um dia, volta a trazer tudo sozinho.

**464 MB → 1,2 MB por leitura do PI-AGO-26 (387×).** Por ciclo de aquecimento: 636 MB → ~2,5 MB.

### O passo que faltava: CLUSTER

Reduzir o payload não bastou — a leitura ainda levava 21,5s. O plano mostrava o índice sendo usado (10 ms) e depois **39.460 páginas de heap** lidas. Causa: a tabela tem ~85 mil páginas e as respostas de um formulário estavam espalhadas por ela toda, então o bitmap scan tocava 46% do arquivo mesmo pedindo uma coluna só.

Duas correções, nesta ordem de importância:

- `CLUSTER typeform_respostas_valores USING idx_tf_val_fid_email` reordena fisicamente por formulário: **21,5s → 0,9s**.
- Índice de cobertura `((upper(coalesce(form_id,''))), email_norm)`, que também torna o índice só de `form_id` redundante — e aquele ainda fazia o planejador preferir bitmap scan, que nunca é index-only.

`CLUSTER` e `VACUUM` não rodam dentro de transação; `scripts/materializar_typeform.py` faz os dois fora, com `isolation_level(0)`.

### Armadilha que eu mesmo criei e corrigi

A primeira versão de `_tem_titulo_legivel` usava o `where` completo do chamador com `LIMIT 1`. Um `LIMIT 1` sobre um padrão que **nunca casa** não sai cedo: varre tudo procurando o que não existe — e no `read_perfil_por_anuncio` ainda arrastava junto a subconsulta de `leads`. Estourou o `statement_timeout` e derrubou a seção. A checagem agora olha só o `form_id`, com `LIMIT 200` interno: as perguntas são as mesmas em todas as respostas do formulário, então a amostra basta.

## ETL — cadência por natureza do dado (2026-09-18)

O scheduler rodava uma carga única a cada 30 min. Medido sobre 7 dias de `etl_runs`, o ciclo levava **19 min em média e 74 min no pior caso** — 247% da janela. Nem todas as fontes custam o mesmo nem mudam no mesmo ritmo:

| fonte | média | máx | falhas (7d) |
|---|---|---|---|
| `active_campaign` | **538s** | 942s | **26** |
| `instagram` | 290s | 394s | 0 |
| `meta_ads` | 124s | 612s | 14 |
| `ac_ebook` / `whatsapp` / `ac_campaigns` | 80s / 70s / 34s | — | 3 |
| `ga4` / `google_ads` / `sheets_contagem` | 27s / 17s / 9s | — | 2 |

Agora são dois jobs no mesmo processo (nada de container novo):

- **Rápido, a cada 30 min** — `meta_ads`, `google_ads`, `ga4`, `sheets_contagem`: 177s de trabalho, ciclo de ~3 min contra 19. É o que sustenta decisão de verba.
- **Lento, de hora em hora** (`minute=20`, deslocado do `:00/:30` do rápido e do `:15` do alerta de orçamento) — `active_campaign`, `instagram`, `ac_ebook`, `whatsapp`, `ac_campaigns`.

### Por que não uniformemente de hora em hora

Medido no pico de Captação do PES-SET-26 (08-13/09): entram **~55 leads e ~R$ 1.187 de gasto a cada meia hora** no horário comercial. Dobrar o atraso do gasto é caro — há regra fixa de orçamento diário e já houve estouro real de 337%. Já 110 leads acumulados não mudam decisão nenhuma. Por isso a divisão é por **natureza do dado**, não uniforme.

### Dois cuidados que o desenho embute

**Locks separados.** Com lock único o ciclo curto seria pulado durante os ~17 min do longo e perderia o ganho todo. As fontes não se cruzam; e as três que batem na mesma API do Active Campaign estão todas na cadência lenta, no mesmo processo, então seguem serializadas entre si.

**Só o ciclo curto avisa o dashboard.** Avisar nos dois levaria a 72 invalidações de cache por dia em vez de 48, aumentando o egress que passamos dias reduzindo. O dado do ciclo longo entra no re-aquecimento seguinte, no máximo 30 min depois (`rodar_carga(avisar=...)`).

O isolamento de falha que um desmembramento em serviços traria **já existia**: cada fonte é um subprocesso com timeout próprio de 15 min, e o orquestrador segue para a próxima quando uma falha (`run_all.py`). O apagão de 7h12 em 17/09 não foi passo travado — foi o `scheduler.py` não subir por import quebrado, e nove containers teriam o mesmo import quebrado.

### Rede de testes contra os dois apagões de setembro

Dois apagões com três dias de intervalo, ambos invisíveis para o CI:

| Quando | O quê | Custo | Coberto por |
|---|---|---|---|
| 17/09 | `budget_alert.py` importava nome que a refatoração moveu; `scheduler.py` o importa no topo e entrou em crash-loop | **7h12 sem ETL** | `tests/test_imports.py` |
| 18/09 | commit `c8c9421` passou a gravar `customer_id` em duas tabelas sem criar a coluna | ~3h de `google_ads` falhando | `tests/test_etl_schema.py` |

O segundo é o mais traiçoeiro: **import saudável não garante schema compatível.** O código importava, o CI passava, e o ETL falhava com `UndefinedColumn` a cada rodada — só apareceu quando alguém leu o log.

`test_etl_schema.py` monta o DataFrame de cada ETL e confere contra o `information_schema` que toda coluna que ele pretende escrever existe. Dois detalhes fazem funcionar sem rede nem fixture pesada:

- os builders leem a linha da API com `r.get(...)`, então passar `[{}]` devolve as colunas certas com valores nulos;
- os `upsert` gravam com `df.to_sql(...)`, que usa exatamente `df.columns` — é o mesmo conjunto que iria pro `INSERT`.

Precisa de banco, então roda no marcador `smoke` (o CI não tem banco). Conferido que falha removendo `customer_id` e volta a passar com a coluna de volta.

Cobre hoje os 7 pares builder→tabela de `etl_google_ads` e `etl_meta_ads`. Os demais ETLs têm formato diferente e ficaram de fora **de propósito**: melhor não cobrir do que cobrir errado. Ao adicionar um builder novo, some uma linha em `CONTRATOS`.

---

## "Form performance" do Typeform (Starts/Submissions/Completion rate/Tempo) no debriefing (2026-09-17)

Novas tabelas `typeform_insights`/`typeform_insights_2` (mesmo banco analytics, uma linha por `form_id`, colunas `total_visits`, `unique_visits`, `responses_count`, `completion_rate`, `average_time`, `platforms`/`fields` em jsonb) — snapshot da **Insights API** do Typeform (`/insights/{form_id}/summary`), capturado num backup pontual fora deste repo (conta cancelada, mesma razão do backup de `typeform_respostas_backup*`/`typeform_forms*`). Diferente da tabela de respostas, não é histórico incremental: uma linha por formulário, sobrescrita a cada captura.

`read_pesquisa_engajamento()` (`frontend/db_readers/typeform.py`) resolve o `form_id` do lançamento do jeito que já fazia (`_resolve_typeform_ids`) e junta mais uma consulta pequena (`UNION ALL` das duas tabelas de insights, `WHERE upper(form_id) = :fid`) no mesmo dict de retorno: `form_starts` (= `total_visits`, é o que o Typeform chama "Starts" na tela — "Views" não vem dessa API, só existe na UI do Typeform), `form_submissions`, `form_completion_rate`, `form_avg_time` (segundos) e `form_avg_time_fmt` (`"MM:SS"`).

Comparativo vs lançamento anterior segue o padrão já usado pra `prev_respostas` (`frontend/services/fetch.py::_pesquisa_engajamento`, badge `dbadge()` de `debriefing/_macros.html`) — `prev_form_starts`/`prev_form_submissions`/ `prev_form_completion_rate`/`prev_form_avg_time`, mesmo cache por `launch.code`.

**Achado ao mexer no `_pesquisa_engajamento`:** a rota lazy (`/debriefing/secao/pesquisa_engajamento` em `frontend/routes/analytics.py`) chamava `_pesquisa_engajamento(launch)` **sem** `previous` — só o branch irmão `funil_pesquisa` passava. Resultado: o comparativo só aparecia quando a página vinha do `debriefing_snapshot` (o caminho comum) ou em `modo=slides`; no live/`?ao_vivo=1` sumia sem erro nenhum. Corrigido junto (agora os dois branches resolvem `previous` e chamam igual).

Template (`_secao_pesquisa_engajamento.html`) usa `pe.get('form_starts') is not none` — não `pe.form_starts is not none` — de propósito: uma linha de `debriefing_snapshot` gravada antes desse deploy não tem essas chaves, e o acesso direto por atributo em Jinja devolve `Undefined` (que passa em `is not none`), renderizando a seção nova com zeros até o próximo rebuild do snapshot. `.get()` num dict comum resolve isso sem precisar forçar rebuild.

Pendência (fora deste repo): `docs/negocio/BRABO_ANALYTICS_APRESENTACAO_EXEC.md` deveria registrar essa mudança também, mas esse arquivo não está neste checkout (só `docs/sistema/` é versionado aqui, ver nota no topo do arquivo/CLAUDE.md) — quem tiver o vault completo precisa atualizar lá.

---

## Conta do Meta fora do ETL, e as armadilhas do backfill (2026-09-18)

**O que estava errado.** O `META_AD_ACCOUNT_ID` do servidor tinha 3 contas; o `.env` local, 5. As duas ausentes eram `act_1572917053349409` (CA Ivan Anunciante) e `act_754583761035107` (Brabo Editora). Efeito no debriefing: o "Total Investido" do PES-SET-26 mostrava R$ 696.856 em vez de R$ 712.522 — faltava a campanha `[MA][cadastro][captação][específico][principal]`, que roda na conta do Ivan (R$ 15.612,65). O ROAS ficava otimista na mesma proporção e o segmento Específico aparecia com gasto zero.

**Como foi achado:** confrontando campanha a campanha contra a Marketing API. Google bateu (3 centavos em R$ 274 mil); Meta acusou uma campanha com gasto na API e **nenhuma linha** no banco. O `account_id` no `meta_ads_daily` (gravado desde 16/09) confirmou: só 2 das 5 contas apareciam.

**Lição de escopo — meça antes de reprocessar.** A reação inicial foi reprocessar mai–set inteiro das duas plataformas. O usuário questionou *"por que puxar os lançamentos de novo?"* e a medição deu razão a ele: comparando API x banco por lançamento, **o dado de lançamento já estava completo** (Google: R$ 0,48 de diferença em R$ 1,49 mi). Todo o buraco — R$ 122 mil somando as duas plataformas — estava em **distribuição e perpétuo**, porque as contas ausentes só tinham campanhas sem tag de lançamento (fora o Específico, já corrigido por um backfill dirigido com `--launch-code`). Reprocessar lançamento era risco pelo risco.

### Quatro armadilhas do backfill longo

1. **`run_all.py` mata a fonte em 900s.** Meta em nível de anúncio, 6 semanas, não cabe. Morre sem gravar nada — o ETL busca tudo antes de escrever, então o timeout não corrompe, só perde o trabalho. Para período longo, chamar o script da fonte direto.
2. **Janela longa faz o Meta devolver 500.** Mai–set numa sequência só: `500 Internal Server Error`. Fatiado por mês, passa. Daí `scripts/backfill_ads.py`, que também limita o estrago: o upsert apaga o período que vai reinserir, então uma fatia que falha deixa as outras de pé.
3. **O upsert é DELETE + INSERT do período.** Sem `--launch-code`, apaga todos os lançamentos da janela e reinsere só o que a API devolveu — uma busca incompleta vira perda permanente. Daí `scripts/backup_ads_periodo.py`, que tira a foto antes e gera o resumo por lançamento usado na conferência depois. Com `--launch-code`, o filtro vale pro DELETE **e** pro dataframe, então dá pra reprocessar um lançamento sem tocar nos vizinhos.
4. **Backfill não sobrevive à causa raiz.** O scheduler roda um job profundo de **18 dias** toda madrugada (`etl_carga_profunda`, 3h40). Como o upsert apaga a janela inteira sem filtro de conta, tudo que foi backfillado dentro desses 18 dias é apagado na madrugada seguinte se a conta de origem não estiver no `.env` **do servidor**. Aconteceu com o perpétuo: o backfill de 21/09 (R$ 3,7 mil do Google) durou menos de 24h e o dado voltou a terminar em 03/09 — ver [[ACOMPANHAMENTO_PERPETUO_MEQ]] § 3. **Ordem certa: corrigir a variável → redeploy → backfill.**

**`PAGE_SIZE` de 50 → 500** em `etl_meta_ads.py` (insights de anúncio, demografia e região). Medido na conta mais pesada, 3 dias, mesmas 1.126 linhas: 50 → 23 páginas em 103,9s; 200 → 6 em 37,0s; 500 → 3 em 22,1s; 1000 → 2 em 18,2s. 500 pega 4,7x do ganho; de 500 pra 1000 sobra 18% e não compensa o risco de timeout em janela longa.

**Falha de rede parece falha de dado.** Duas fatias abortaram com `getaddrinfo failed` / `ConnectionReset` — queda de DNS local, não a API. O log do `run_all` truncado escondia isso; sempre rodar com `python -u` e salvar o log **inteiro** (nada de `| tail`, que trunca e ainda segura a saída até o fim).

**Resultado:** +R$ 122.211 recuperados (Meta R$ 63.333, Google R$ 58.878), nenhum lançamento perdendo um centavo, e campanhas `[ivan neto]` que estavam rotuladas como DISTRIBUICAO-BRABO-CONCURSOS reclassificadas corretamente nas duas plataformas.

## CSS e JS saíram do `base.html` para `/static` (2026-09-21)

O `base.html` tinha **5.053 linhas**: 1.827 de CSS e 2.343 de JS inline, mais 883 de markup. Como todo template faz `{% extends "base.html" %}`, qualquer ajuste de estilo ou de comportamento passava por esse arquivo — e ele não era cacheável, porque o middleware manda `Cache-Control: no-store` em tudo que é `text/html`. Ou seja: **cada navegação rebaixava 200 KB de CSS e JS que nunca mudam**.

Agora são 16 arquivos em `frontend/static/` (8 CSS + 8 JS), servidos por um mount novo, e o `base.html` ficou com **942 linhas** só de markup. O mapa de qual arquivo tem o quê está em [[DESIGN_SYSTEM]], na seção "Onde estão as coisas".

**A extração não mudou nenhuma regra nem nenhuma função.** Os 16 arquivos são byte-a-byte iguais ao que estava inline, com exatamente duas exceções, ambas porque Jinja não roda em arquivo `.css`/`.js`:

| o que era | virou |
|---|---|
| `--bs-accent: {{ accent }}` dentro do `:root` | valor fixo em `tokens.css`; a cor do lançamento continua vindo do `<style id="brabo-accent">`, que segue inline e sobrescreve — era o que já acontecia antes |
| `var PAGE = '{{ page }}'` dentro do JS | `document.body.dataset.page`, com o `<body>` recebendo `data-page="{{ page }}"` |

**Duas coisas continuam inline de propósito:** o `<style id="brabo-accent">` (depende de `{{ accent }}`) e o script anti-flash do tema no `<head>` — esse precisa rodar antes do primeiro paint, e num `<script src>` a rede entraria no caminho crítico, trazendo de volta o flash de tema errado que ele existe para evitar.

**Cache-busting é obrigatório aqui.** As URLs saem de `static_url()` (`frontend/core.py`), que anexa `?v=<mtime>`. Sem isso, o navegador serviria o CSS antigo depois de um deploy — o `no-store` do middleware só cobre `text/html`, e nada mais forçaria a atualização. O `stat` roda a cada render de propósito: com cache em memória, editar um `.css` em desenvolvimento não apareceria sem reiniciar o servidor, já que o `--reload` do uvicorn só observa `.py`.

**O mount `/static` já era esperado pelo código.** O middleware de autenticação em `frontend/app.py` liberava `path.startswith("/static")` desde antes da pasta existir. Cuidado relacionado: `frontend/static/calendario/` foi um caminho morto que causou dois bugs silenciosos (ver a seção do calendário acima). Ele não voltou — a pasta nova tem só `css/` e `js/`, e o parser do calendário continua lendo de `analises/calendario/`.

**Ordem de carga é contrato.** Os `<link>` e `<script>` no `base.html` estão na ordem da cascata do CSS e das dependências do JS; reordenar quebra em silêncio. Os `<script>` são síncronos, sem `defer`/`async`, pelo mesmo motivo.

**Como foi verificado:** 85 testes unitários (inclui a compilação de todos os templates), 21 páginas no smoke contra o banco real, os 16 estáticos respondendo 200, e uma passada de Playwright em 6 páginas conferindo tokens computados, largura da sidebar, contagem de seções, troca dos 10 temas, busca de seções, accordion e abertura do wizard — **zero erros de console**.

---

## Visualização salva "perdia" seções em outro lançamento (2026-09-21)

**Sintoma:** no `/debriefing` de um lançamento, o Resumo Executivo parecia ter sumido; só voltava clicando em **Seções → Ordem original do sistema**. Quem não tinha visualização salva nunca viu o problema.

**Causa:** a chave de cada seção sai do **texto do título** (`slugKey(title.textContent)`), e três títulos carregam a badge com o código do lançamento — Resumo Executivo, Detalhamento de Tráfego e Detalhamento por Dia. A mesma seção virava chave diferente em cada lançamento:

| lançamento aberto | chave gerada |
|---|---|
| PES-SET-26 | `resumo-executivo-pes-set-26-pes-mai-26` |
| PES-MAI-26 | `resumo-executivo-pes-mai-26-pes-mar-26` |

A visualização salva guarda a chave de **um** lançamento. Ao abrir outro, essas seções não eram reconhecidas e caíam no `meta.forEach(... indexOf === -1) container.appendChild(...)` — ou seja, iam para o **fim da página**. Não ficavam ocultas; ficavam no rodapé, o que passa a impressão de terem sumido.

**Fix (`static/js/secoes.js`):** a chave passa a sair do título **sem** as `.dbf-launch-badge` (clona o nó, remove as badges, gera o slug). As três viram `resumo-executivo`, `detalhamento-de-trafego` e `detalhamento-por-dia` em qualquer lançamento. O `label` continua com a badge, que é o que aparece na lista de Seções.

**Views antigas continuam valendo:** `k()` ganhou um passo que remove o padrão de código de lançamento da chave salva antes de desistir (`-pes-set-26`, `-bv-25`…), e cada seção registra a chave antiga do lançamento aberto em `deLegacy`. Verificado no navegador: com uma view gravada com as chaves do PES-SET-26, o PES-MAI-26 abre com o Resumo Executivo na posição salva em vez de no rodapé.

**Nota de escopo:** este bug é diferente de "o debriefing não é igual em todos os lançamentos". Cinco seções (Typeform ×3, Leads × Grupos de WhatsApp, Páginas de Captura) realmente não são renderizadas quando a fonte não existe naquele lançamento — Typeform foi cancelado e o GA4 só passou a ser coletado depois de mai/26. Mostrar a seção com `sem_dados()` em vez de omitir segue como decisão em aberto com o usuário.

### Datas de cadastro dos leads — resolvido (2026-09-21)

A carga de 13/08/26 gravou datas trocadas por `dayfirst=True`: com data ISO, o pandas troca mês e dia quando o dia é ≤ 12 (`2026-01-12` virava `2026-12-01`) e descarta a linha como nula quando é > 12. Resultado: **136 mil leads sem `created_at`** (10,9% da base) e 23 mil com data no futuro — qualquer corte por período simplesmente não os enxergava.

A causa já estava corrigida no código desde 02/09 (formato explícito no lugar do `dayfirst`), mas o dado gravado não. Não dava para consertar com `UPDATE`: existe transformação inversa exata (trocar mês/dia e somar 3 horas, validada em 25 de 25 casos contra a API), mas ela só podia ser aplicada onde a troca era **certa** — nas 411 mil linhas de data passada com dia ≤ 12 a troca produziu outra data plausível, e rodar ali corromperia as ~78% corretas.

**Ressincronizado contra o `cdate` do Active Campaign entre 18 e 21/09/26.** Medido em 21/09: `created_at` nulo e data futura em **zero**, e o total de leads subiu de 1.247.308 para 1.247.392 — datas foram preenchidas, nenhuma linha removida. O `lead_lancamentos` passou de 153.374 para 364.773 pares na mesma passada.

Detalhe do registro: **quem executou e por qual método não ficou documentado** — não houve commit correspondente no repositório. Se o problema reaparecer, esse é o rastro que falta.

---

## /pesquisas entra no acordeão padrão (2026-09-22)

A página estava fora do padrão das demais: dois blocos grandes ficavam **soltos**, como filhos diretos do `.content`, então o acordeão não os enxergava — não dava pra recolher, reordenar nem ocultar:

| bloco | virou |
|---|---|
| `.tp-kpi-grid` (respostas, respondentes, leads, faturamento) | seção "Resumo da Pesquisa" |
| `.grid` com Top Estados + Top Anúncios | seção "Top Estados e Anúncios" |

O acordeão descobre seção por `.section > .section-title` (`static/js/secoes.js`); bloco fora dessa estrutura simplesmente não existe pra ele. Com o ajuste, a página foi de 6 para **8 seções** reconhecidas, e nada mais sobra solto.

Os outros 6 títulos ganharam ícone (`<i class="ti …">`), que era a outra diferença visível pro resto do sistema — no debriefing todo título abre com ícone.

**O que NÃO foi mexido:** a página tem um acordeão caseiro (`toggleAccordion`, classes `.accordion-item/.accordion-header/.accordion-content`) usado **dentro** da seção "Roteiros e Ganchos de Copy" pra abrir cada roteiro. É aninhado e por item, não concorre com o acordeão de seção — trocar por outra coisa seria mexer no que funciona.

Conferido no navegador: 8 seções, 8 com ícone, 8 chevrons, barra de controles presente, Recolher/Expandir levando de 8 pra 0, zero erro de JS e zero overflow horizontal.

---

## /google-audiences e /meta-audiences entram no acordeão padrão (2026-09-22)

Mesmo caso do `/pesquisas` no dia anterior: a faixa de KPIs (`.tp-kpi-grid`) ficava solta, como filho direto do `.content`, fora de qualquer `.section`. O acordeão descobre seção por `.section > .section-title`, então o bloco não podia ser recolhido, reordenado nem ocultado. Virou a seção **"Visão Geral"** nas duas páginas.

Nenhum dos títulos tinha ícone — as duas páginas foram as únicas assim. Todos ganharam (`ti-` temperature/bulb/trophy/users/layout-grid), que é como o resto do sistema escreve título de seção.

**Armadilha de verificação:** o primeiro teste automático disse "4 de 4 títulos com ícone" quando nenhum tinha. O seletor era `title.querySelector('i.ti')`, e o **chevron** do próprio acordeão é um `<i class="ti ti-chevron-down">` dentro do título — todo título "tinha ícone". O teste certo ignora quem tem a classe `bs-chevron`. Vale pra qualquer checagem futura de ícone em título.

Conferido: google-audiences 5 seções, meta-audiences 6, todas com ícone de verdade, nada solto, Recolher/Expandir levando tudo a 0 e de volta, zero erro de JS e zero overflow horizontal.

---

## /leads: "compradores sem CRM" era falso, e a página ganhou anúncio (2026-09-22)

**Conferência pedida pelo usuário.** Os números de topo batem com as fontes: 56.461 leads = linhas da tabela `leads` do lançamento; 1.440 compradores = `read_vendas` (a fonte correta, ver `feedback_vendas_fonte_correta`). O card **"Compradores sem CRM — 529"**, porém, estava errado.

**O que ele media de verdade:** o casamento comprador↔lead roda com `WHERE lancamento_codigo = :code AND LOWER(TRIM(email)) = ANY(:buyers)` — só e-mail, e só leads **deste** lançamento. Quem não casava caía em "sem CRM". Medido no PES-SET-26, **nenhum dos 1.440 compradores está fora do CRM**:

| onde o comprador está cadastrado | qtd |
|---|---|
| lead deste lançamento (o que a página contava) | 910 |
| lead **sem código de lançamento** | 486 |
| lançamentos anteriores (PES-MAI/MAR/JAN, PI-AGO…) | ~100 |
| casou só por **telefone** neste lançamento (comprou com outro e-mail) | 116 |

Ou seja, era recompra e falha de etiquetagem sendo lida como furo de rastreamento. Por e-mail casam 910; incluindo telefone, 1.415 dos 1.440.

**Fix:** o card virou dois — "Compradores que já eram base" (530) e "Compradores fora do CRM" (0, buscando por e-mail **ou** telefone, em qualquer lançamento) — mais a seção 7, que mostra em quais lançamentos essa gente está cadastrada. A soma das origens passa do total de propósito: a mesma pessoa aparece em mais de um lançamento.

**Armadilha no meio do caminho:** a primeira versão do `OR telefone` usava a agenda inteira de compradores em vez de só os do `resto`, e a quebra por origem acusava 1.007 no próprio lançamento — gente que já tinha casado por e-mail. O filtro de telefone tem que ser dos mesmos compradores da consulta.

**Seção nova: "Qualidade por Anúncio (ADxxx)".** O código do anúncio vem no `utm_term` do lead (não no `utm_content`) e está preenchido em ~100% da base — 59 anúncios com 10+ leads no PES-SET-26. Mostra que volume e venda não andam juntos: AD347 traz 6.757 leads e converte 1,60%, enquanto o AD290 traz 4.412 e converte **1,97%**; já o AD366 traz 3.677 e converte 0,44%. É consulta agregada própria — juntar `utm_term` ao GROUP BY principal multiplicaria a cardinalidade de todas as outras quebras (ver a nota de egress no próprio `read_leads`).

**Ainda parado na tabela `leads`**, se quiser ampliar mais: `gclid` (19,6%) e `fbclid` (79,0%), insumo do projeto de conversão offline; e `tags`/`ativo`/`status_listas` (93%), que dariam saúde da base — quem segue ativo, quem descadastrou.

## O upsert de `leads` apagava coluna que o ETL não conhece (2026-09-22)

**Sintoma:** colunas de `leads` gravadas por fora do ETL voltavam a NULL sozinhas, de hora em hora. Quem percebeu associou ao scheduler — `active_campaign` está em `FONTES_LENTAS`, cron `minute=20`.

**Causa:** `upsert()` em `etl/etl_active_campaign.py` era `DELETE FROM leads WHERE id = ANY(...)` seguido de `INSERT (col_list)`, e `col_list` vem de `list(df.columns)` — as colunas do **DataFrame**, não as da tabela. Toda coluna que existe em `leads` e não vem no ETL era recriada no default (NULL) em cada linha tocada. Silencioso por construção: `INSERT` não reclama de coluna ausente, só grava NULL.

**Fix (`f358ae6`):** virou `INSERT ... ON CONFLICT (id) DO UPDATE SET`, com o `SET` montado só a partir das colunas do DataFrame. O que está fora dele não é tocado. Corrige a classe inteira do problema sem o ETL precisar saber quais colunas existem — que é o ponto, porque hoje ele não sabe. `updated_at` entra no `SET` explicitamente: o `DEFAULT NOW()` da coluna só vale no `INSERT`, então sem isso ele congelaria no valor antigo a cada atualização.

Vale para quem chama `upsert()` de fora também: `etl/ressync_leads_ac.py` (linhas 230 e 303) importa a mesma função, então a recarga completa do Active Campaign usa este mesmo caminho.

**O que isso protege:** `ativo` (843.386 valores) e `status_listas` — em produção, **fora do `schema.sql`**, sem registro de decisão. Já `tags`/`tags_atualizado_em` têm decisão registrada de descartar (`ee4e361`), mas nunca foram dropadas do banco; o fix passa a preservá-las como efeito colateral. Se a decisão continua de pé, o caminho é um `DROP COLUMN` explícito, não deixar um ETL apagar por omissão.

**O segundo escritor tem nome: o Mateus.** Confirmado pelo usuário no mesmo dia. Ele rodou um upsert de todos os leads do Active Campaign por fora do repositório — `ativo`, `status_listas` e `tags` são colunas dele. Isso fecha, de uma vez, por que não estão no `schema.sql`, por que nenhum código nosso as grava, e por que os números pareciam impossíveis:

- a recarga de 3.969.286 linhas rodou 09:31–11:24 por esse caminho, com o código **antigo** (o arquivo só foi modificado às 11:31, depois do fim — `git status` às 09:45 não tinha nenhum arquivo tracked modificado, confirmado por três sessões);
- ainda assim `ativo` ficou em 843.386 antes e depois, número idêntico;
- não há `DEFAULT` em `ativo` nem trigger em `leads`;
- nenhum código desta máquina (`etl/`, `scripts/`, `src/`, `.py` não rastreados) grava `ativo` ou `status_listas`;
- linhas com e sem `ativo` compartilham o mesmo `min(updated_at)` ao microssegundo, então vieram da mesma transação.

O `min(updated_at)` idêntico era do lote **dele**, não do nosso. Não havia trigger nem default a procurar: havia uma pessoa.

**Por que ainda importa.** `leads` tem dois escritores legítimos que não se conhecem. O nosso ETL só faz upsert de quem tem `utm_content` ou `utm_term` — 1.936.550 das 3.969.286 linhas — e nessa população 99,2% tem `tags` e 657.120 têm `ativo`. Era exatamente aí que o `DELETE+INSERT` mordia o trabalho dele. O `ON CONFLICT` elimina a interação: cada um escreve as suas colunas e nenhum apaga as do outro.

**O que os dados NÃO sustentam:** a taxa de perda por ciclo. O total de `tags` não caiu entre 11:55 e 14:09 (3.954.186 nas duas medições), mesmo com um ciclo lento no meio que reescreveu 14.830 linhas, das quais só 0,86% tinham `tags`. Pode ser que já estivessem sem as colunas antes. A interação destrutiva está provada por leitura do código; o quanto ela de fato apagou, não.

É o mesmo padrão de `ee4e361` ("colunas criadas por fora do fluxo rastreado em 18/09/26") e do `customer_id` do Google Ads (`c8c9421`): trabalho legítimo entrando pelo banco antes de entrar pelo repositório. Enquanto `ativo`/`status_listas` não estiverem no `schema.sql`, ele não descreve a produção — mas agora isso é combinação com o dono das colunas, não descarte.

**Não validado contra o banco.** O fix passa nos 86 testes de import; a verificação em produção foi negada por permissão nesta sessão. As medições acima vieram de outra sessão, não de leitura própria.


## Integracao YouTube Analytics API e Multi-Token por Canal (2026-09-22)

A API do YouTube Analytics foi integrada com suporte a multi-canal (diferentes contas Google para cada expert/canal):

- **Mateus Andrade (@mateusandrade.me)**: Lan?amentos PI-* via token YOUTUBE_REFRESH_TOKEN_PI.
- **Ivan Neto (@braboconcursos)**: Lan?amentos PES-* via token YOUTUBE_REFRESH_TOKEN_PES (pendente autoriza??o da conta Google).
- **Felipe Graton**: Lan?amentos PBB-* via token YOUTUBE_REFRESH_TOKEN / YOUTUBE_REFRESH_TOKEN_PBB (pendente autoriza??o).

### Mudan?as Implementadas
1. **Script de Autentica??o OAuth2 (etl/get_youtube_token.py)**:
   - Gera URL de consentimento com escopos youtube.readonly e yt-analytics.readonly (--gerar-url).
   - Troca o c?digo retornado na URL de callback pelo refresh token permanente (--trocar-codigo).
2. **Roteamento de Tokens no ETL (etl/etl_youtube_analytics.py)**:
   - _load_client_credentials(launch_code) e _get_access_token(launch_code) selecionam a vari?vel de ambiente correspondente ao prefixo do lan?amento.
   - Extrai m?tricas agregadas por v?deo (youtube_aulas_stats) e curvas de reten??o minuto a minuto / percentual (youtube_video_retencao).
3. **Carga Inicial Conclu?da (3/3 Lan?amentos PI)**:
   - PI-JAN-26: 5 aulas sincronizadas com dados reais de visualiza??es, watch time e reten??o.
   - PI-ABR-26: 5 aulas sincronizadas.
   - PI-AGO-26: 5 aulas sincronizadas.
   - Total de 15 aulas integradas no banco de dados SQLite/Postgres.

### Verificação do acesso (2026-09-22)

O token `YOUTUBE_REFRESH_TOKEN_PI` foi testado direto contra as duas APIs e responde:

- `POST oauth2/token` → 200, escopos `yt-analytics.readonly` + `youtube.readonly`.
- Data API `/channels?mine=true` → canal **Mateus Andrade - O Brabo dos Concursos** (`@mateusandradeobrabo`, id `UC6yeThdN8E9i1go5dZ2TttA`), 2,05 mi de inscritos, 462 vídeos.
- Analytics API `/reports` → série diária de `views`/`estimatedMinutesWatched` sem erro.

Não há escopo monetário (`yt-analytics-monetary.readonly`), então métrica de receita não sai por esse token — só audiência e retenção.

O ETL rodou ponta a ponta em PI-AGO-26 e PI-JAN-26 (exit 0, 5 aulas cada), com split live/replay preenchido.

### Duas armadilhas encontradas no roteamento de token

1. **A janela de datas precisa cobrir a publicação das aulas.** A Analytics API devolve `rows: [[0,0,0,0]]` — não erro — para vídeo publicado fora do `--start-date/--end-date`. Uma primeira rodada de PI-AGO-26 com 20/07→10/08 gravou 4 das 5 aulas zeradas, porque as aulas 2–5 saíram entre 12 e 18/08. Confira `published_at` antes de escolher o período.
2. **Fallback silencioso para o canal errado.** `_load_client_credentials` caía em `YOUTUBE_REFRESH_TOKEN` (canal do BB) quando a variável do prefixo estava vazia — o caso atual de PES e PBB. O resultado seria a tabela inteira zerada sem nenhum aviso. Agora esse caminho emite `logger.warning` nomeando a variável que faltou. O log de sucesso também foi corrigido: dizia sempre "Usando YOUTUBE_REFRESH_TOKEN do .env", mesmo usando o `_PI`.

---

## Egress — refresh seletivo pós-ETL, vendas sem `SELECT *`, pesquisa nova materializada (2026-09-30)

Painel da org em 30/09 (ciclo 12/09–12/10, 18 dias): **588,7 GB** de egress, US$ 30,48 de excedente — `marketing_project` 495,8 GB e `comercial_project` 92,8 GB. O `comercial_project` é o banco **operacional** deste dashboard (`SUPABASE_USERS_URL`: hotmart, tmb, users, launch_config), então os dois números são nossos. Pelo `pg_stat_statements`, o que sobrou depois das correções de 14–18/09 tinha três causas, atacadas aqui nesta ordem de impacto.

### 1. O aviso do ETL recomputava tudo, a cada 30 min

O ciclo curto do scheduler (`meta_ads`, `google_ads`, `ga4`, `sheets_contagem`) chama `POST /api/etl/refresh`, e o dashboard respondia com `warm_active(invalidate=True)`: **todos** os leitores dos lançamentos ativos (e dos anteriores, via comparativo) eram recomputados — Typeform congelado, pesquisa nova, `leads`, grupos de WhatsApp, vendas — embora só os anúncios tivessem mudado. O que de fato muda a cada 30 min cabe em 1–2 GB/dia; o resto era releitura de dado parado. Foi por isso que dobrar `PRE_WARM_INTERVAL_MIN` (18/09) quase não apareceu no egress: a cadência efetiva era a do ETL.

**O que mudou** (`frontend/cache.py`, `frontend/services/prewarm.py`, `frontend/routes/api.py`):

- `force_refresh_start(readers=…, codes=…)` — o contexto do refresh forçado carrega um conjunto de **prefixos de leitor** (parte da chave antes de `::`) e de **códigos de lançamento**. `_get_or_compute` só recomputa no lugar a chave que está nos dois escopos; o resto segue no TTL de 1h. Sem argumentos, o comportamento é o antigo (tudo) — é o que o aquecimento periódico, o ETL manual e o `?ao_vivo=1` continuam usando.
- `LEITORES_POR_FONTE` (prewarm.py) diz que leitores dependem de cada fonte do ETL. `LEITORES_VENDAS` entra em todo aviso de propósito: vendas não têm fonte no ETL (Hotmart e TMB sincronizam por fora), mas o dia 1 do carrinho é acompanhado hora a hora.
- `/api/etl/refresh` aceita `{"sources": [...]}` no body. O scheduler ainda não manda; enquanto isso o dashboard descobre pela `etl_runs` (`fontes_recem_concluidas`: rodadas `ok` nos últimos 15 min). Se não der pra saber, recomputa tudo, como antes.
- O escopo por código deixa o lançamento **anterior** (lido pelo comparativo do ativo) no TTL normal em vez de recomputá-lo a cada aviso.

Pré-requisito que não mudou: o aviso só existe se `ETL_REFRESH_TOKEN` e `FRONTEND_URL` estiverem configurados nos dois serviços. Sem eles, só o aquecimento periódico (1h, tudo) roda.

### 2. Vendas: `SELECT *` de 66 colunas e histórico inteiro por chamada

No banco operacional, `hotmart_clean_oficial` tem 66 colunas e **636 bytes por linha**; o dashboard usava ~13 delas (~120 bytes). Três leituras respondiam pela maior parte do egress desse banco (`pg_stat_statements` desde 12/02/26):

| Leitor | Antes | Agora |
|---|---|---|
| `read_vendas` (`sales.py`) | `SELECT *` (66 col.) na Hotmart, `c.*` no TMB; 37 mil chamadas / 39 M linhas | só as colunas que o loop usa (13 Hotmart, 9 TMB) |
| `read_hotmart_details` (`hotmart.py`) | `SELECT *` | 11 colunas |
| `read_dia1_sales` (`sales.py`) | baixava **toda** venda aprovada do produto (~5,5 mil linhas/chamada, 109 M acumuladas) e recortava o dia no pandas | recorte do dia no SQL (`ts BETWEEN`); o filtro em pandas ficou como estava |
| `read_hotmart_recompra` (`hotmart.py`) | histórico inteiro de `hotmart_oficial` (~17,8 mil linhas/chamada, 180 M acumuladas) | pré-filtro de data no SQL com 1 dia de folga; só os 3 formatos de data conhecidos são recortados — formato desconhecido passa e o pandas decide, como antes (a tabela é crua, um cast que falhe derrubaria a consulta) |

Saída idêntica: verificado com `tests/test_caracterizacao_readers.py` contra baseline gerado com o código anterior minutos antes (PBB-ABR-26 e PI-AGO-26; ver "Como validar mudança de reader sem regressão").

### 3. Pesquisa nova materializada

`_read_novo_sistema_respostas` agregava `jsonb_object_agg(p.titulo, r.valor)` sobre o JOIN de 929 mil respostas a cada recarga, devolvendo ~20 mil linhas de ~1,8 KB por lançamento (2,6 GB/dia). O envelope de cada resposta (`{'texto'}`, `{'opcao','texto_outro'}`, `{'opcoes'}`) era descartado logo em seguida pelo `_extract_valor`.

- `etl/materializar_pesquisa.sql` cria a **materialized view** `pesquisa_respostas_valores` (uma linha por submissão: `submissao_id`, `formulario_id`, `created_at`, `email_norm`, `valores` jsonb já extraído — mesma regra do `_extract_valor`, replicada em SQL) e agenda `REFRESH MATERIALIZED VIEW CONCURRENTLY` no **pg_cron a cada 15 min** (job `pesquisa_respostas_valores_refresh`). Aplicada em produção em 30/09/26: 54.661 linhas, 94 MB, ~1,4 KB/linha, refresh em ~4 s. Como o leitor cacheia por 1h, o atraso de até 15 min não aparece. É um arquivo à parte, como `etl/materializar_typeform.sql` — falta entrar no `etl/schema.sql`.
- O leitor lê da view (`ORDER BY submissao_id`, então a ordem passou a ser determinística); se a view não existir, cai no JOIN antigo (`_read_novo_sistema_respostas_join`). Os dois caminhos passam por `_wide_pesquisa`, que monta o DataFrame — e foram comparados célula a célula nos formulários 9 (PBB-AGO-26, 27.160 × 20) e 13 (PES-SET-26, 17.206 × 20): **zero diferenças**, inclusive depois do `drop_duplicates(keep="last")`. Leitura 2× mais rápida.
- Mudou a regra de extração no Python? Mude na view também e rode o `REFRESH`.

### Como conferir se valeu

`python scripts/checar_egress.py` (pesa por byte) depois de um `pg_stat_statements_reset()` com o código novo no ar. No banco operacional o `pg_stat_statements` nunca foi zerado (desde 12/02/26) — zerar lá também antes de medir. Meta: os dois projetos somados abaixo de ~8 GB/dia (250 GB/mês).

Reverter: `_backup_egress_leitores_20260930/` no repo tem os originais; a materialização pode ficar (o código antigo não a usa).

### Vendas da Black no dashboard (10/10/26)

Todo `CASE` produto→projeto dos leitores de venda (`sales`, `hotmart`, `tmb`, `afiliados`, `launches`) tem o ramo `produto ILIKE '%black vital%' THEN 'BLACK'`. Sem ele os produtos da Black caíam em `OUTRO` e nunca casavam com `dim_lancamentos.projeto='BLACK'` (BV-25 mostrava 0 venda; agora 3.551). BV-26: `launch_config.hotmart_produto_ids = ['8643509','8680648']` (Black Vitalícia 2026 e a BLP das 16h40). TMB ainda sem ID cadastrado — cai no filtro por projeto. Teste: `tests/test_projeto_black_vendas.py`.

## Auditoria das LPs dos anúncios + GTM/PageSpeed (2026-10-10)

- **`scripts/ads/auditar_lps.py`** (`python -m scripts.ads.auditar_lps <LANC> [--todos] [--sem-velocidade]`): só leitura. Junta as URLs de todos os anúncios do lançamento (Meta `links_do_criativo`; Google `ad_group_ad.ad.final_urls`), normaliza (sem query, com barra) e, por URL distinta:
  1. confere em `padroes.LPS_OFICIAIS` (lançamento → {url: tag esperada});
  2. abre no Chromium (Playwright, user-agent de celular: o Cloudflare segura o headless padrão e o `curl`). Depois **rola a página**, porque o site adia GTM/pixel até a 1ª interação. Lê `_form_NNN` no HTML, `gtm.js?id=` e o pixel em `facebook.com/tr` (GET com `?id=` **ou** POST multipart com `name="id"`; o fbevents.js usa os dois);
  3. lê o formulário em `GET /api/3/forms/{id}` do AC: `name` e as ações `add-a-tag` de `actiondata`;
  4. PageSpeed Insights (mobile) com OAuth. Sai com 1 se alguma LP tiver alerta. Testes em `tests/test_ads.py`.
- **Acesso Google novo:** `GTM_REFRESH_TOKEN` (escopos `tagmanager.readonly` + `openid`; mesmo OAuth client do Google Ads; gerado por `etl/get_gtm_token.py`). O `openid` é o que a PageSpeed aceita em OAuth: sem auth a API devolve 429 (cota compartilhada), e com os tokens de Ads/GA4 devolve 403.
- **`meta_ads_daily.landing_page_views`** (desde 10/10/26, backfill a partir de 23/09/26; antes disso fica 0): `actions[landing_page_view]` dos insights, gravado por `etl_meta_ads.build_df_from_api`. **Atenção ao ler:** a LP só carrega o pixel depois da 1ª interação, então LPV/clique subconta quem abre e sai sem tocar. Não é medida pura de velocidade (MUDANCAS_BV-26 item 264).
- **Fix `campanha_historico.classificar`:** em janela longa, o nome congelado deixava `lancamento_codigo` = NaN (float) nas campanhas sem lançamento, e `uses_legacy_ad_codes` quebrava no `.strip()`. Isso derrubava qualquer backfill do Meta com campanha de distribuição renomeada. O scheduler (3 dias) não era afetado. Agora o que não é string vira `None`.

### Carregamento da página em /meta + LP por anúncio (2026-10-10)

- **Tabela `ad_landing_pages`** (analytics, PK `platform, ad_id`): URL da LP de cada anúncio, normalizada sem query (`src/landing_pages.py`, compartilhado com a auditoria). O `etl_meta_ads` busca os criativos uma vez por rodada (`fetch_creative_details`) e usa o resultado para as LPs (`upsert_landing_pages`) e para as miniaturas (`build_thumbnails_df(df, details)`). Link editado no anúncio sobrescreve a URL, e o histórico do anúncio passa a contar para a LP nova.
- **`frontend/db_readers/carregamento_lp.py::read_carregamento_lp`** → seção "7. Carregamento da Página" de `meta.html` (rota `/meta`): link_clicks → landing_page_views → leads, por LP e por campanha, só a partir de `LPV_DESDE` (2026-09-23).
- **Auditoria** (`scripts/ads/auditar_lps.py`) passou a ler: a página de obrigado do form (`submitdata.url`), que precisa casar com os gatilhos de Lead da versão publicada do GTM (`gatilhos_de_lead`); e a taxa real do Meta dos últimos 3 dias (mesmo reader do dashboard).

### Página /landing-pages + lista oficial + auditoria agendada (2026-10-11)

- **Rota** `GET /landing-pages` (`frontend/routes/media.py`, permissão `_MEDIA`), menu em Leads & Audiências e em Audiências (tráfego). Leitor `frontend/db_readers/lp_pagina.py::read_landing_pages`: junta `lp_oficiais` (operacional), `lp_auditoria`, Meta (`carregamento_lp`), Google (`google_ads_daily` × `ad_landing_pages` platform='google') e GA4 (`ga4_daily` por caminho da LP). Não confundir com `db_readers/landing_pages.py`, que é a versão da LP por ADxxx do debriefing (via `ad_copy_textos`; ver [[PLANO_VERSAO_LANDING_PAGE]]).
- **Lista oficial** `lp_oficiais` no banco operacional (`src/db/migrations/012_lp_oficiais.sql`), editada por `POST /api/landing-pages/{LANC}/oficiais` e `/oficiais/remover` (admin/analista/tráfego, produto no escopo do usuário). Saiu de `scripts/ads/padroes.py`.
- **Auditoria** grava `lp_auditoria` (analytics; `dados` JSONB com tudo o que leu) e o mapa anúncio → LP do Google em `ad_landing_pages`. Modo `ativos` = lançamentos com gasto nos últimos 3 dias. Agendada em `.github/workflows/auditoria-lps.yml` (9h/14h/20h): roda no Actions porque precisa de navegador, e o container do scheduler não tem Playwright.
- **Faixas de leitura** (bom/precisa melhorar/ruim do Google) num lugar só: `src/landing_pages.FAIXAS_CWV`, usadas pela auditoria (alerta no "ruim") e pelo filtro Jinja `faixa`.
- A seção "7. Carregamento da Página" do /meta virou um link para a página nova.

- **Print da LP na página (2026-10-20):** cada cartão de /landing-pages mostra o print da página, o mesmo do debriefing (`lp_screenshots`, servido por `/api/lp-screenshot/<caminho>`). Chave = caminho sem barra no fim (`scripts/capturar_lps.chave_da_url`, formato do GA4). `scripts/capturar_lps.py --lancamento X --oficiais [--dias N]` captura a lista oficial; a auditoria chama `capturar_urls(..., dias=7)` a cada rodada, então LP nova ganha print sozinha e o print é refeito a cada 7 dias. O workflow passou a instalar o `requirements.txt` inteiro, porque a captura importa os leitores do dashboard.

### Criativos da Black por expert e Validado × Novo (11/10/26)

Nas linhas dos blocos por etapa (`_bloco_criativos`), só na Black, entram `expert` (prefixo do código: FE/IV/MA; TR = Trio/misto) e `selo` (`validado` = mesmo código e mesmo nome em lançamento anterior; `reaproveitado` = código já usado com outro criativo; `novo`). O histórico vem de `ads_meta.get_historico_ad_nomes`, não de `get_historico_ad_codes` (que só reconhece `AD\d+`). O macro `bloco_criativos` agrupa por expert com subtotal; `/criativos` mostra, em cada etapa, YouTube (Google) e depois Meta. Lançamento normal: linhas e página inalteradas. Teste: `tests/test_criativos_expert_validado.py`.


### Menu e Captação por trilha na Black (11/10/26)

`_build_funis_nav_groups` troca, só na Black, "Pré-Qualificação" por "Aquecimento" e divide "Captação" em "Captação Base Forte" (`/captacao?trilha=base-forte`) e "Captação BV" (`/captacao?trilha=vitalicia`). Na trilha, `/captacao` troca investimento/leads/público por `por_trilha_captacao` e `por_temperatura_por_trilha` e esconde o que não existe por trilha (receita, ROAS, UTM, WhatsApp, diário, conversão de páginas, vendas, verba). Leads no Active da trilha: `read_leads_por_trilha` (estado de UTM). Teste: `tests/test_menu_black.py`.


### Snapshot do debriefing com carrinho aberto (15/10/26)

A venda (Hotmart/TMB) entra no banco operacional sem passar pelo ETL, então nada re-aquece o snapshot quando ela chega. Com o carrinho aberto (`carrinho_start_date`..`carrinho_end_date` contém hoje) e o snapshot com mais de 10 min, `/debriefing` serve o snapshot e dispara `schedule_warm([código], invalidate=True)` em segundo plano, no máximo a cada 10 min por lançamento. Fora do carrinho nada muda (ciclo periódico + pós-ETL). Teste: `tests/test_debriefing_carrinho_aberto.py`.

### Páginas de venda com carrinho aberto: cache de 5 min (15/10/26)

Mesma causa, outro sintoma: `/hotmart`, `/vendas`, `/tmb` e os cards de venda do Início leem do cache em memória (`vendas::`, `hotmart_details::`, `tmb_details::`, `vendas_consolidado::`, `dia1_sales`, `forma_pagamento_entrada::`), com TTL de 1h. Na abertura do BV-26 a tela mostrava 147 vendas com 304 já no banco. `fetch.ttl_vendas(code)` devolve **300 s** quando `fetch.carrinho_aberto(code)` (mesma regra do snapshot acima) e `None` (1h) fora do carrinho; todos esses leitores passam esse TTL ao `_get_or_compute` — inclusive `sales.read_vendas`, que tem o próprio cache. O stale-while-revalidate continua: expirado, a primeira visita ainda vê o valor antigo e dispara o recálculo; a seguinte vê o novo.

Dois acertos na mesma tela, achados no mesmo print:
- **"Abertura" da timeline do `/hotmart`** era o menor dia com venda. Uma venda antecipada (14/10) virava o D1 e a abertura real (15/10) ia pra cauda. Agora `is_d1` usa `abertura_oficial_carrinho` do wizard; sem ele, o mínimo como antes.
- **Card "Concentração Abertura vs Cauda"** mostrava sempre "0 vendas" no D1 e 100% na cauda: `{% set %}` dentro de `{% for %}` não escapa do laço no Jinja. Virou `namespace`.

### Google Ads API v22 → v23 (20/10/26)

O Google começou a desligar a v22: primeiro `UNSUPPORTED_VERSION` intermitente (19–20/10), depois explícito, *"Version v22 is deprecated. Requests to this version will be blocked."* Tudo que roda em produção passou para **v23**: `etl/etl_google_ads.py` (`API_VERSION`; o `etl_copy_google.py` herda), `frontend/ad_accounts.py`, `scripts/ads/padroes.py` (`GOOGLE_API_VERSAO`, usado por `Google()`, `conferir`, `auditar_lps`, `ajustar_verba_lista`), `scripts/orcamento.py` e `scripts/apply_daily_budget*.py`. Os `scratch_*` e `scripts-python/_debug` ficaram na v22 (descartáveis).

Campos renomeados na v23 (GAQL): `campaign.start_date`/`end_date` → **`start_date_time`/`end_date_time`** (`"AAAA-MM-DD HH:MM:SS"`); `metrics.video_views` → `video_trueview_views`; `video_view_rate` → `video_trueview_view_rate`; `average_cpv` → `trueview_average_cpv`. O ETL já usava `video_trueview_views`; suas 6 consultas e a do copy rodaram iguais na v23. Ajustados `Google.campanhas/_campanha/definir_fim/conferir_campanha` (fim = `end_date_time` às 23:59:59) e o fim do Google no `orcamento.py`. Testado: `tests/test_ads.py` + `test_saude_lancamento.py` (42), `conferir PES-NOV-26`, `orcamento.py --dry-run`, fetch do ETL sem gravar, e `definir_fim` com `validate_only`. **Só vale no servidor depois do deploy.**

Junto: `meta.expert_do_nome` passa a tirar o expert do código do lançamento (`[PES-…]` → ivan, `[PI-…]` → mateus, `[PBB-…]` → felipe) quando o nome não tem tag de expert, que é só das Blacks. O `conferir` acusava "sem tag de expert" em todo lançamento normal.

### Deploy automático no push do `main` (21/10/26)

Até aqui o deploy era manual: push no GitHub e alguém clicava **Deploy** no EasyPanel. Agora os dois serviços do projeto `typebot` no EasyPanel — `brabo-analytics` (dashboard) e `brabo-analytics-scheduler` (`python etl/scheduler.py`) — têm um webhook no repositório `trafego4-baboconcursos/brabo-analytics` (evento `push`, `application/json`) que chama o `/api/deploy/<token>` de cada serviço. **Todo push no `main` vai para produção nos dois**, inclusive o ETL do scheduler; testar antes do push deixou de ser cuidado e virou a única barreira.

- O botão "Auto Deploy" do EasyPanel (`enableAppGithubDeploy`) falha com 404 em `/repos/.../hooks`: o token do GitHub ligado ao painel não gerencia webhooks. Por isso os webhooks foram criados à mão no GitHub e o campo `autoDeploy` do serviço continua `false` — o deploy vem do webhook, não do painel.
- O content type **tem** que ser `application/json`: com `x-www-form-urlencoded` o endpoint responde **415**. O "Redeliver" do GitHub reenvia com os headers originais, então uma entrega que falhou como formulário continua 415 mesmo depois de corrigir o webhook.
- A URL de deploy carrega o token do serviço; se vazar, `refreshAppDeployToken` no EasyPanel gera outro (e o webhook precisa ser atualizado).

### Vendas por anúncio na Black (27/10/26)

`frontend/services/attribution.py::_sales_attribution` extraía o código do anúncio das UTMs com `_extract_ad_code` (`\bAD\d+\b`), que não reconhece a convenção da Black (`AD-TR35`, `ADC-MA38`). Resultado: **0 vendas atribuídas a anúncio na BV-26** (1.163 vendas), e a coluna de vendas/ROAS do `/criativos` vazia. Agora, quando `uses_legacy_ad_codes(launch.code)` (todo `BV-*`), usa `src/ad_codes.extract_ad_code(texto_utm, launch.code)`, a mesma regra que o `/criativos` já usava para o gasto, e as chaves casam. Demais lançamentos seguem com `_extract_ad_code`, sem mudança (PI-AGO-26 idêntico antes/depois: 1.984 vendas em 57 anúncios). BV-26 depois: 452 vendas em 80 anúncios; na captação, 397 vendas / R$ 687.885 em 60 anúncios, todos com gasto casado. Ainda com a regex clássica (não afetam o `/criativos`): `db_readers/caminho_comprador.py`, `db_readers/typeform.py` (pesquisa por anúncio) e `services/copys.py`.

## Grupos de WhatsApp — modelo novo por eventos (27/10/26)
Desde 22/10/26 a automação grava um **evento por entrada/saída** em `leads_grupos_eventos` (analytics DB: `timestamp` com hora real, `nome_grupo`, `ent_sai` Entrou/Saiu, `numero_lead`, `nome_campanha` = "Projeto INSS [PI-NOV-26]" no normal, "Grupo VIP [PI-NOV-26]" no VIP) e um resumo por pessoa em `leads_grupos` (só o último status — **defasada, não usar como base**). Não existe mais tabela `<COD>_API` por lançamento nem linha na planilha para os lançamentos novos. Leitor: `frontend/db_readers/whatsapp_eventos.py`, usado **só como alternativa** (`whatsapp_sheets.contar_lancamento`/`historico_diario`/`pico_por_bloco` e `whatsapp_groups._read_whatsapp_uncached`) quando o lançamento não tem dado no modelo antigo; a Black fica de fora. Contas: pessoa ativa = último evento Entrou em ≥1 grupo; entradas do dia = primeira entrada no bloco; saídas do dia = pessoas com evento Saiu; "leads totais" = total limpo ao fim do dia (dia em Brasília). Validado: PI-AGO-26 bate exato com a tabela antiga (409.919/380.537); PBB-AGO-26 a 17 pessoas; view `vw_leads_ativos_grupos` a ~0,2%. O dia 22/10/26 é a carga inicial da automação. **Premissa a confirmar:** os grupos do PES-NOV-26 saem como `[PES-PPE-26]` (Pós-Edital); o mapa fica em `CODIGOS_EVENTOS`.

## Faxina da raiz do repositório e `outputs/` separado (2026-10-28)

- **`outputs/backups/`** recebe todo backup de banco ou planilha feito antes de uma alteração (`backup_*`, `backfill_reversao_*`). Os 8 scripts que gravavam na raiz de `outputs/` passaram a gravar aqui e criam a pasta se ela não existir: `backfill_lancamento_codigo`, `backup_ads_periodo`, `cadastrar_lancamentos_2025`, `corrigir_janelas_e_atribuicao_20260921`, `definir_inicio_leitura_2025`, `migrar_classificacao_campanhas`, `planilha_anuncios_ordenacao` e `provisionar_etapas_pi_nov_26`.
- **`outputs/exports/`** guarda extrações pontuais (listas do AC, inventários de público, PDFs de criativos, `pg_stat_statements`).
- As duas pastas estão no `.gitignore` porque têm e-mail e telefone de lead. Antes, `outputs/` inteiro estava fora do `.gitignore`. Na raiz de `outputs/` ficam só `analysis.db`, `reports/`, `snapshots/` e `customer_match_requests.jsonl`, que os scripts leem por caminho fixo.
- Os caminhos citados nos `MUDANCAS_*` foram reescritos para o novo lugar, e as 54 referências foram conferidas.
- **`_arquivo/`** (raiz, também ignorado) é o arquivo morto local. Recebeu os 10 `_backup_*` de código de setembro, os `scratch_*.py` de jul–ago, prints, `form.html` e logs do uvicorn/ngrok. Esses arquivos continuam no histórico do git.

## Distribuição: vence o expert que aparece primeiro no nome (2026-10-28)

`etl/launch_resolver.py::resolve_perpetuo_or_distribuicao_code` escolhia o código da distribuição pela **ordem do `config/instagram_accounts.yaml`** (experts sem Instagram primeiro, depois as contas na ordem do arquivo). Como "Brabo Concursos" vem antes de "Felipe Graton" no YAML, as duas campanhas de YouTube do Felipe (`[felipe graton][brabo concursos]`, customer `1450466453`) caíam em `DISTRIBUICAO-BRABO-CONCURSOS`. Foram **R$ 133,9 mil** desde set/25, cerca de R$ 12 mil/mês. Em `/lancamentos`, o cartão "Brabo Concursos · Ivan Neto" somava esse gasto ao do Ivan (`backup_de`), e o cartão do Felipe mostrava só o Meta.

Agora, entre os nomes encontrados na campanha, vence **o que aparece primeiro**. A convenção é `[expert][perfil]`, então `[ivan neto][brabo concursos]` continua no Ivan. Testes em `tests/test_launch_resolver_perpetuo.py::test_distribuicao_por_expert`. A simulação sobre todos os nomes do banco mudou só essas 2 campanhas (de 25).

**Deploy feito em 29/10/26** (commit `a901237`; o ETL das 15:05 já gravou os últimos 3 dias certo). **Histórico corrigido em 29/10/26:** 9.333 linhas / R$ 131,9 mil das campanhas `21779366345` e `22671102707` (set/25–out/26), por UPDATE dirigido com backup (não usar `--reavaliar`, que reavalia o banco inteiro) — ver [[MUDANCAS_DISTRIBUICAO-FELIPE-GRATON]], item 5.


### Card "% com anúncio identificado" da Captação e o cache que deixava o número velho (2026-10-29)

`read_utm_cobertura` (`frontend/db_readers/leads.py`) mede, em `lead_utm_lancamento`, a parcela de contatos com o código do anúncio (`ADxxx`) em `utm_term` **ou** `utm_content` — a convenção mudou entre lançamentos (PBB-ABR-26 no `utm_content`; PI-AGO-26 e PES-NOV-26 no `utm_term`, com o nome do público no `utm_content`). Antes contava `utm_content` preenchido e dava ~100% sempre. Limite conhecido: a tabela só recebe contatos cuja UTM nomeia o lançamento, então lead sem UTM não entra no denominador.

`_utm_cobertura` e `_total_leads_active` (`frontend/services/fetch.py`) **não usam mais `_get_or_compute`**: com stale-while-revalidate e sem nenhum aquecimento que as chamasse, a Captação mostrava o valor da visita anterior (24.500 na tela × 30.055 no banco). Regra geral: leitor barato e sem aquecimento não deve ficar atrás do cache com SWR — ou entra no `warm_launch`, ou lê direto.
- **`img/` → `assets/` (2026-10-29).** A pasta de logos e favicon e a URL mudaram juntas: `ASSETS_DIR` em `frontend/app.py`/`core.py`, `app.mount("/assets", ...)` e a liberação sem login (`path.startswith("/assets")`, senão o logo some da tela de login). Os 37 templates passaram a usar `/assets/...`, e `/img/...` deixou de existir (redireciona para o login). Pendência anterior à troca: `meta.html`/`google.html` apontam para `/assets/placeholder-ad.png`, que nunca existiu na pasta, então o fallback de thumbnail dá 404.

### WhatsApp por etapa na Captação + comparativo antes da captação (2026-10-29)

- **Problema:** `/captacao` do PI-NOV-26 mostrava "Investimento total R$ 26.658" antes de existir captação — era o custo de WhatsApp da janela inteira do lançamento (começa na pré-quali); e o comparativo com o anterior usava "1 dia equivalente" e dava −100% em tudo.
- **Agora:** `frontend/db_readers/whatsapp_messages.py::custo_por_etapa(wa, cfg)` reparte a série diária por número entre Pré-Qualificação / Captação / Aulas / Carrinho / Outros pelas datas do `launch_config`; dia em duas etapas vai para a mais adiantada (Carrinho > Aulas > Captação > Pré-Qualificação — decisão do usuário 29/10: sobreposição pré-quali × captação conta como Captação). `/captacao` soma só a fatia "Captação". `kpis_captacao_periodo_comparavel` (`frontend/services/orcamento.py`) devolve `None` antes de `captacao_start_date`.
- **Limite:** o banco só tem custo por dia × número × categoria. O custo por template existe na API (`/{waba}/template_analytics`, `metric_types` com `COST`), mas em 12–28/10 cobriu só US$ 562 de ~R$ 26,6 mil no INSS — os templates usados pelo Unichat (sufixo `_copy_N`) somem da lista. Os números também são compartilhados entre lançamentos: em 15/10 o WABA `1067144278825913` (99402-6712) disparou a Matrícula da Black (BV-26) e entrou no PI-NOV-26. Mapa dos templates: `outputs/templates_whatsapp_20261029.csv`.

### Criativo "rastreado por UTM" não herda mais o gasto de campanha com anúncios próprios (2026-10-29)

`frontend/services/criativos.py`: código ADxxx que só existe na UTM de comprador recebia gasto/conversões da **campanha inteira** do Google citada no `utm_campaign`. No PI-AGO-26 o `AD333` (UTM colada à mão) virou uma linha de R$ 143.253,96 = `[GA][captação][quente][principal][PI-AGO-26][27.07.26]`, cujo gasto já estava nos 6 anúncios reais (verba contada duas vezes). Agora `GoogleSummary.campanhas_com_ad_code` (`frontend/db_readers/ads_google.py`) lista as campanhas com algum anúncio com ADxxx no nome, e essas não emprestam gasto; o código fica só com as vendas, na seção "vendas sem veiculação". Campanha sem nenhum ADxxx nos anúncios continua sendo casada pela UTM como antes. Diário: [[MUDANCAS_PI-AGO-26]] item 60.
### Página `/publicos`: públicos em uso por lançamento (2026-10-30)

Mostra, por lançamento, **quais públicos cada conjunto (Facebook/Meta) e cada grupo (Google) inclui e exclui**, o tamanho e a saúde de cada um, e os alertas da regra SEG-4. Fica no grupo "Leads & Audiências" (e em "Audiências" para o perfil tráfego), ao lado de Meta/Google Audiências, com a mesma permissão (`_MEDIA`). Plano de origem: [[PLANO_ABA_PUBLICOS_RODANDO]].

**Fluxo:** `scripts/ads` (leitura das APIs, a mesma da conferência SEG-4) → `etl/etl_publicos.py` → 3 tabelas no banco analytics → `frontend/db_readers/publicos.py` → `frontend/routes/media.py::publicos_page` → `publicos.html`. A rota não chama Meta nem Google.

- **Tabelas** (criadas pelo próprio ETL com `CREATE IF NOT EXISTS`; referência em `etl/schema.sql`): `publicos_snapshot` (o público como a plataforma o vê: tipo, tamanhos, status, retenção, atualização), `publicos_uso` (lançamento → campanha → conjunto/grupo → público, papel `inclui`/`exclui`; o papel `nenhum` marca o conjunto/grupo sem nenhum público, que senão sumiria da tela) e `publicos_tamanho_diario` (um tamanho por público por dia). O uso de um lançamento é **trocado inteiro** a cada coleta, numa transação, e só depois de a plataforma ter respondido por inteiro: falha de API não apaga o que já estava gravado. Meta e Google falham de forma independente.
- **ETL:** fonte `publicos` do `run_all.py`, no ciclo lento do scheduler. Lançamentos ativos = `dim_lancamentos` de 14 dias antes do início a 3 dias depois do fim (a pré-quali e a captação são criadas antes de o lançamento começar). Pula o lançamento coletado há menos de 6 h (`--forcar` ignora). `--launch X --dry-run` lê e relata sem gravar. Dura ~2,5 min por lançamento, quase tudo na leitura dos grupos do Google.
- **Alertas calculados no reader, não no ETL:** uma mudança de regra vale sem recoletar. Violações da SEG-4 vêm de `scripts.ads.publicos.problemas_publico` (o frontend importa as funções puras de `scripts/`, que vão na imagem do Docker); tamanho, lista vazia/inelegível/fechada, lista velha (> 30 dias, só o Meta informa a data), público de outro lançamento e nome repetido saem do snapshot.
- **Limites que a tela explica:** (1) o Meta **nunca informa tamanho abaixo de 1.000** (o menor valor devolvido é 1000, mostrado "≤ 1.000"); por isso o alerta "< 500 pessoas" só é confiável no Google, e no Meta o sinal é o `delivery_status`. (2) Segmento personalizado e interesse não têm tamanho na API. (3) O gasto de um conjunto não se divide por público: a coluna do público é o gasto **dos conjuntos que o incluem**, e não soma.
- **Primeira coleta (PES-NOV-26):** 92 públicos, 118 conjuntos/grupos; reproduz os achados já conhecidos (2 grupos do Google que não entregam por lista vazia, 3 listas < 500 dentro de público combinado, pré-quali do Google sem exclusão de aluno; Facebook limpo).
- **Não feito ainda:** CPA por conjunto/grupo (hoje gasto, leads e CPL; o CPA exige a atribuição de vendas por conjunto).
- Testes: `tests/test_etl_publicos.py` (normalização e usos), `tests/test_publicos_reader.py` (alertas e visão), `/publicos` no `tests/test_frontend_smoke.py`.

---

**CPA por conjunto (Facebook/Meta) e por grupo (Google) na `/publicos` (23/11/26).** Colunas **Vendas** e **CPA** nas duas tabelas (no público, como gasto e leads, é a soma dos conjuntos que o **incluem** e não soma entre públicos), mais uma linha com a cobertura por plataforma. Não é atribuição nova: `frontend/services/vendas_por_grupo.py` pega a UTM que o motor de sempre escolheu para cada comprador (`_sales_attribution_calc(..., devolver_utms=True)`, só e-mail/telefone, com a UTM congelada) e descobre a que conjunto/grupo ela aponta. `utm_campaign` = nome da campanha; `utm_content` = nome do conjunto (Meta) ou slug do nome do grupo (Google, `08-envolvimento-todos-365d`). O `vk_ad_id` seria a chave exata, mas vem vazio nos leads (0 de 6.681 no PES-NOV-26). Como `meta_ads_daily`/`google_ads_daily` guardam só o **nome atual**, a ligação tenta, aceitando só resposta única: (1) campanha + nome do conjunto/grupo, sem acento/caixa/pontuação; (2) campanha + número do grupo (`04 - ...`), que cobre o conjunto renomeado depois do clique (os quatro "04 - Viu vídeos" do PES-NOV-26, 37 vendas); (3) só o nome, se ele existe uma vez no lançamento. Sobra como "sem conjunto identificado" (link da bio, `unichat_comentario`, renomeado sem o número). Cobertura em 23/11/26: PI-NOV-26 Meta 676/690 (98%), Google 672/677 (99%); PES-NOV-26 Meta 693/695, Google 319/325 (98%). Lançamento antigo cobre menos (PI-AGO-26 Meta ~40%: conjuntos com o mesmo nome em várias campanhas e renomeados). **Custo:** refaz a atribuição (40–70 s frio num ativo) e não reaproveita o cache da atribuição das outras páginas, que não guarda a UTM por comprador (mudar isso mexeria nos baselines de caracterização); cache próprio `vendas_por_grupo` de **3 h** no ativo e 6 h no encerrado, stale-while-revalidate. Falha na ligação: a página segue sem as colunas preenchidas (log). `Desempenho` ganhou `vendas`, `receita`, `cpa` e `roas`; `read_publicos(code, vendas_por_grupo)`. Testes: `tests/test_vendas_por_grupo.py`.

## ETL do Active Campaign estourando o timeout: escrita em lote (2026-11-03)

**Sintoma:** banner "ETL parado: Active Campaign sem carga desde 03/11 05:45". Em `etl_runs`, toda rodada do `active_campaign` do ciclo lento a partir das 06:20 terminou em `timeout apos 1800s` (limite de `_TIMEOUTS_POR_FONTE` no `run_all.py`). As durações já vinham subindo ao longo de 02/11 (1.105 s → 1.577 s) até cruzar os 30 min.

**Causa:** a janela de 3 dias inflou, e não por limpeza nenhuma: é a captação do PI-NOV-26 e do PES-NOV-26 em velocidade de cruzeiro. Rastreando pela API as atividades dos contatos "updated" de 02/11 (domingo): 163 de 200 entraram em automação naquele dia, sendo `Entrada [PI-NOV-26]` (131), `Fluxo Email PI-NOV-26` (126), `Entrada [PES-NOV-26] - UnniChat` (34) e `Fluxo Email PES-NOV-26` (33); as inscrições vieram do formulário 702 `FORMULÁRIO INSS 2026 [PI-NOV-26] - V9` (13.721 entradas desde 08/10) nas listas 22 `INSS` e 124 `Escrevente 360`; e a campanha 4726 "Seu acesso para o Curso Gratuito do INSS" (disparada pela automação 367) chegou a 55.863 envios. 78% dos contatos da amostra foram criados em 2026. As tags `[LIMPEZA]`/`[LIMPEZA TOTAL]` que apareceram na primeira amostra eram de 2023 a 08/2026, em contatos antigos que se recadastraram; não houve ação manual. Tudo foi criado pelo usuário compartilhado "Aprovasim Cursos" (`marketing@aprovasim.com`), então a API não diz qual pessoa. Números: 50.088 contatos atualizados em 02/11 e 25.166 até as 14h de 03/11, contra 4 a 9 mil por dia nas semanas anteriores; a janela do scheduler ficou com 84.060 contatos (841 páginas). Vai se repetir em toda captação grande. A API do AC não é o gargalo: ~1 s por página de 100, mesmo em offset 80.000 (~14 min de paginação). O gargalo era a gravação: `_upsert_batch` e `_exec_chunk` usavam `conn.execute(text, lista)`, que o SQLAlchemy executa como `executemany`, ou seja, **uma ida ao banco por linha**. 84 mil leads + ~235 mil pares contato×lançamento = ~320 mil round trips; medido em ~15 ms cada, mais de 1 h só de escrita.

**O que mudou (`etl/etl_active_campaign.py`):** `_exec_chunk` passou a montar um único `INSERT ... VALUES (...),(...)` por bloco com `psycopg2.extras.execute_values` (via `conn.connection.cursor()` dentro do `engine.begin()`, então o retry por bloco e a atomicidade continuam iguais). `_upsert_batch` usa o mesmo caminho e o lote de leads subiu de 200 para 1000 linhas. Os triggers de `leads` são `FOR EACH STATEMENT` com tabela de transição, então veem as mesmas linhas. Teste em tabelas temporárias (`LIKE leads` / `LIKE lead_lancamentos`): 2.501 pares em 0,20 s e 1.500 leads em 0,25 s, com `ON CONFLICT` atualizando e `COALESCE` preservando `tagged_at` nulo. Suíte unitária do ETL: 53 passed.

**Resultado medido (deploy do scheduler às 14:13 de 03/11, commit `920fa52`):** primeira rodada terminou `ok` em **1.082 s** (18 min) com a mesma janela de 84 mil contatos: ~16 min de paginação e ~2 min de escrita (82.399 leads atualizados, 55.559 pares do PI-NOV-26 e 13.192 do PES-NOV-26 gravados). Antes, só a escrita passava de 1 h. As duas linhas `running` de 14:07 e 14:10 em `etl_runs` são processos interrompidos pelo próprio redeploy e ficam assim para sempre (o `finish_run` nunca roda); não indicam problema.

**Segunda rodada do mesmo dia, 15h: o volume dobrou e a paginação virou o gargalo.** Às 15:40 a janela de 3 dias tinha **167 mil** contatos (159 mil só de 03/11, contra 25 mil às 14h). Rastreando 150 contatos atualizados nas últimas 3 h: 124 receberam e-mail das automações `Fluxo Email PI-NOV-26` (campanha 4726, 59 mil envios) e `Fluxo Email PES-NOV-26` (4710, 62 mil), e a campanha 4313 "Do zero à sua aprovação no concurso do INSS" (automação 345) acumula 283 mil envios. **Todo e-mail enviado por automação atualiza o `udate` do contato**, então durante uma captação a janela é do tamanho da base que recebe e-mail por dia, não dos leads novos. A API respondia cada página em 1,7 a 1,9 s: 1.675 páginas em sequência dariam ~50 min; a rodada das 14:33 estourou de novo e a das 15:20 ia estourar.

Mudança: `load_from_api` lê a primeira página, pega o `total` do `meta` e pede as demais por offset em **5 threads** (`_PARALELO`), absorvendo os resultados no thread principal na ordem das páginas (os dicts não têm lock e a ordem decide quem ganha em chave repetida). Medido em 60 páginas reais: **4,6 páginas/s contra 0,55 sequencial**, ou ~6 min pra 1.675 páginas, com ~170 req/min dos 500 que a conta permite. Offset sobre lista que muda durante a leitura pode repetir ou pular contato na borda da página: repetição o upsert absorve; o que escapar entra na rodada seguinte, como já era. O timeout do `active_campaign` em `run_all.py` subiu de 1800 para 2700 s como folga pra API lenta.

**Resultado da segunda mudança (scheduler em `e0d15b9`, 15:47):** rodada `ok` em **16 min 35 s** com 160.267 leads gravados sobre uma janela de ~167 mil contatos. Mais lento que os ~6 min projetados a partir de 60 páginas (a API degrada com 5 páginas em voo e a janela seguiu crescendo), mas cabe com folga nos 45 min de timeout e no ciclo de 1 h. Se voltar a apertar, o próximo passo é a decisão de produto: ler `created_after` + tags de lançamento em vez de `updated_after` reduz o volume em ~10x, ao custo de não capturar UTM alterada em contato antigo.

**Pendências vistas no caminho:** `etl_runs.rows_upserted` nunca é preenchido pro `active_campaign` (0 em 191 rodadas); `queryServiceLogs` do EasyPanel antigo responde HTTP 400 (Loki desligado), então o log do scheduler só pela tela do painel. Enquanto a janela de 3 dias contiver 02/11 (até 05/11) o volume segue alto, mas com a escrita em lote cabe com folga no timeout.

## Verba diária das campanhas no scheduler (2026-11-04)

Job `verba_diaria` do `etl/scheduler.py` (00h05, Brasília) → `etl/verba_diaria.py`: baixa `config/orcamentos/*.json` da `main` (só `.json` do próprio repositório; cai para a imagem se o GitHub falhar), valida com `ler_plano` e aplica cada plano com `aplicar_em` = hoje via `scripts/ajustar_verba_lista.py` (valores absolutos, então reaplicar é seguro). Tetos: `VERBA_MAX_CAMPANHA` (R$ 15.000) e `VERBA_MAX_DIA` (R$ 150.000, soma dos planos do dia); acima disso o plano não é aplicado e vai alerta. Teto por campanha de um dia específico: `config/orcamentos/tetos.json` (`{"campanha_por_dia": {"AAAA-MM-DD": valor}}`, fora dos planos porque a assinatura da prévia cobre o plano inteiro); só sobe, nunca acima de `TETO_CAMPANHA_LIMITE` (R$ 30.000); valor inválido vira alerta e vale o padrão. Primeiro uso: PI-JAN-27 em 05/01/27, R$ 18.000 (Meta Quente Principal R$ 17.030,13). Falha → webhook de erro. Fora do `run_all.py`: não usa o lock nem o circuit breaker do ETL. Na subida do scheduler entre 00h05 e 02h aplica o plano do dia (catch-up). Substitui os workflows de verba do GitHub Actions (que atrasavam). Plano: [[PLANO_CRON_VERBA_EASYPANEL]].

**TikTok (2026-12-28):** planos com `plataforma: tiktok` e `conta` em dígitos entram pelo `scripts/ads/tiktok.py`, com as mesmas travas (nome, status, `valor_atual`, assinatura e releitura). Só campanha manual com orçamento diário na campanha; Smart+ é recusada. Usa `TIKTOK_ACCESS_TOKEN`, o mesmo do ETL do TikTok. Os planos ficam em arquivos separados, para uma falha do TikTok não travar Meta e Google.

## Ações agendadas nos anúncios do Facebook (2026-11-05)

Job `acoes_agendadas` do `etl/scheduler.py` (a cada 5 min) → `etl/acoes_agendadas.py`: troca o status (PAUSED/ACTIVE) de anúncio, conjunto ou campanha do Facebook (Meta) numa hora marcada. Cada pedido é um `config/acoes/*.json` com `executar_em` (hora de Brasília) e a lista `acoes` (`plataforma: meta`, `id`, `nome`, `status`). Vem da `main` como os planos de verba (`verba_diaria.baixar_planos(pasta_repo="config/acoes")`), então pedido novo vale sem redeploy, só com push.
- Executa quando `executar_em` passou há no máximo 30 min (`JANELA_MIN`), uma vez por processo. Arquivo velho nunca reexecuta e não desfaz mexida manual posterior. Restart dentro da janela executa de novo, o que é seguro: o status é absoluto.
- Depois de aplicar, relê o status de cada id. Diferença ou erro → webhook "Ação agendada não aplicou".
- Valida antes de chamar a plataforma: id numérico, status PAUSED/ACTIVE (Meta) ou PAUSED/ENABLED (Google), até 300 ações. Status não cascateia: listar o nível que se quer.
- **Google (desde 29/12/26, pedido do Michel):** só status de CAMPANHA, nunca VIDEO. Por `conta` + `id` + `nome` exato (o nome é conferido antes de mexer; divergência não mexe e vira falha), ou, só para PAUSED, por `campanhas_com` (todos os trechos no nome, só as ENABLED, inclusive campanhas criadas depois do pedido, como renovações). Relê o status depois. A frase antiga "nada automático no Google" (PI-NOV-26) era sobre assets gerados automaticamente. Primeiro uso: PI-JAN-27, ativar as `[best-ads]` em 29/12 23h50 (início delas é 30/12 00h) e pausar a captação do Google em 11/01/27 18h (Meta e TikTok já terminam sozinhos às 18h).
- 1º uso: `PI-NOV-26-pausar-AD304-2026-11-05-22h.json` (13 anúncios do AD304, 05/11 22h).

## Robô de CPA desejado do Google (2026-12-29)

Jobs `robo_cpa_*` do `etl/scheduler.py` → `etl/robo_cpa.py`: mudam o CPA desejado dos grupos das campanhas `[cadastro][captação]` Demand Gen, nas contas de `GOOGLE_CONTAS`, pela regra `CPA-4` do brabo-brain, e avisam no Google Chat com o antes e o depois. Às 12h, 18h30 e 23h00, se alguém já mudou um CPA desejado na janela da rodada, o robô não faz nada naquela conta.

| Rodada | Janela conferida | O que faz |
|---|---|---|
| 8h00 | por grupo, desde o corte da noite | desfaz o corte automático: volta ao valor de antes, ou 8% abaixo dele se o grupo está caro |
| 12h00 | desde 10h30 | grupo abaixo do CPA da campanha sobe 7%, acima baixa 8% |
| 18h30 | desde 17h30 | igual à de 12h |
| 23h00 | desde 22h30 | baixa 20% em todos os grupos |

- **Por que 18h30 e 23h00:** a ponte da máquina do Murilo roda às 19h00 e 23h30. Rodando antes, com folga para os até 3 minutos do histórico do Google, a ponte vê a mudança do robô e não age. Ela só entra se o robô não tiver mudado nada. O Murilo confere e, se quiser, ajusta por cima.
- **Horas comparadas às 12h e às 18h30:** as 5 anteriores à última hora fechada (12h usa das 6h às 11h; 18h30, das 12h às 17h). A última hora ainda recebe conversão, e somar desde a 0h misturava a madrugada cara. Em 29/12/26, com as conversões atrasadas, 6 dos 30 grupos teriam outra decisão às 12h.
- **Volta das 8h (não está na `CPA-4`):** só desfaz corte com cara de automático (20%, ou parado no piso, das 23h às 24h). Corte manual e grupo alterado depois ficam como estão. Sem conversões desde a 0h, o grupo volta ao valor anterior. Com conversões, mesmo fracionárias, aplica-se a regra de custo sem mínimo de volume.
- **Limite para subir:** no PI, grupo com CPA acima de R$ 9 não sobe às 12h nem às 18h30, e às 8h volta com 8% a menos (`SUBIR_ATE`). Os outros produtos ainda não têm limite.
- **Travas:** piso e teto por produto (`LIMITES`; produto fora da lista não é alterado). Nas rodadas de comparação, CPA calculável do grupo, CPA positivo da campanha, diferença de 10% ou mais para a campanha e nenhuma mudança de verba da campanha nas últimas 2h.
- **Gravação:** `Google.definir_cpa_grupos` confere se o alvo ainda é o lido, simula (`validateOnly`), grava uma vez e relê. Só toca em `target_cpa_micros`. O antes e o depois vão para o log antes de gravar.
- **Diário:** cada rodada que altera CPA acrescenta uma entrada, com o antes e o depois, no fim de `DIARIO_<LANC>_2-CAPTACAO.md` do brabo-brain, pela API do GitHub (`registrar_diario`). Se alguém gravar ao mesmo tempo, relê e tenta de novo, até 4 vezes. Se não conseguir, a rodada segue valendo e a mensagem do Chat pede o registro à mão.
- **Variáveis do scheduler:** `BRAIN_GITHUB_TOKEN` (token do GitHub restrito ao brabo-brain, só `Contents: Read and write`), `GOOGLE_CHAT_WEBHOOK_URL_ROBO_CPA` (sem ela o robô não grava, só calcula no log), `ROBO_CPA_MODO=sugestao` (volta a só sugerir) e `ROBO_CPA_DESLIGADO=1` (desliga).
- **Prévia no terminal, sem gravar nem enviar:** `python etl/robo_cpa.py noite`.
- O CPA usado é o informado pelo Google, não o do cadastro real.

## Comercial — motor de comissão, fase 1 (2026-11-06)

Primeira parte da área Comercial ([[PLANO_AREA_COMERCIAL_COMISSOES]], plano [[PLANO_IMPLEMENTACAO_COMERCIAL_FASE1]]). **Sem tela e sem gravar no banco ainda** — só o cálculo e a conciliação com a planilha do comercial.

- `frontend/services/comercial/` (puro, sem banco): `regras.py` (código AT, modalidade, categoria TMB, janela Reativa, Ativa/Reativa, prevista/elegível/cancelada), `tabelas.py` (percentual com vigência e regra por vendedor, valor-base, participação), `modelos.py` (`Venda`, `Cadastros`), `calculo.py` (`calcular`, `resumo_por_beneficiario`).
- `frontend/db_readers/comercial.py`: `ler_vendas` lê **só** `hotmart_oficial` / `hotmart_estado_transacao` / `tmb_oficial` (SELECT), 1ª cobrança, dedupe por transação, datas em horário de Brasília, recorte de data por chave texto `YYYYMMDD` (data inválida não derruba a query). `ler_janelas` lê `launch_config`. DDL das tabelas `comercial_*` existe mas **não foi executada** (Fase 2).
- Achados de dado: nas linhas da API da Hotmart o valor de busca do valor-base é `valor_de_compra_sem_impostos + taxa_de_processamento`; ~100 vendas/mês vêm sem `nome_deste_preco` (código AT recuperado pelo `codigo_do_preco`); a janela Reativa sai de `evento_start_date` (a live), não de `aulas_start_date`.
- Scripts: `scripts/comercial_carga_inicial.py --dry-run` (cadastros a partir das planilhas, em memória) e `scripts/comercial_conciliar.py --mes AAAA-MM` (sistema × planilha venda a venda). Out/26: R$ 23.031,91 × 23.713,99 (−2,9%), toda diferença classificada.

## Comercial — leitura da Hotmart pelo índice de data (2026-11-10)

O Mateus criou `idx_hotmart_oficial_data_da_transacao` (btree no texto cru) e revogou a escrita de `anon`/`authenticated` nas `comercial_*`, na `hotmart_oficial` e na `tmb_oficial`. `_SQL_HOTMART_PERIODO` (`db_readers/comercial.py`) agora filtra antes do CASE, num `UNION ALL` de três partes excludentes:
1. **ISO** `AAAA-MM-DD`, por faixa no índice;
2. **epoch em ms**, 13 dígitos, por faixa no índice;
3. **outros formatos** (231 linhas em DD/MM/AAAA de jul–set/26 e qualquer formato desconhecido), pelo predicado `PREDICADO_OUTROS_FORMATOS`.

As faixas (`_limites_prefiltro_hotmart`) vão de 2 dias antes a 3 dias depois do período, por causa do fuso. O filtro exato continua sendo o CASE de fora. Conferido no banco: o resultado é **idêntico** ao da consulta antiga, linha a linha, de jan a nov/26. Medido em out/26: as partes 1 e 2 levam **16 ms** (antes, 3,2 s em Seq Scan). O índice parcial `idx_hotmart_oficial_data_outros_formatos` (231 linhas, 32 kB, **mesmo predicado**) foi criado pelo Mateus em 10/11/26. Na medição de ponta a ponta, com a transferência das ~15 mil linhas, a leitura de um mês caiu de **4–5 s para 0,3–1,2 s**, com resultado idêntico ao da consulta antiga de jan a nov. Se o predicado mudar no código, o índice precisa ser recriado (há um teste que trava o texto).

## Comercial — tela Desempenho, atendente IA e ranking sem números alheios (2026-11-10)

V2 etapa 1 (plano [[PLANO_IMPLEMENTACAO_COMERCIAL_V2_DESEMPENHO]], spec [[PLANO_AREA_COMERCIAL_COMISSOES]] §11.1):
- **Motor.** `LinhaComissao.produto` (default `""`) e `papel="ia"` para a atendente IA **Camila**: venda sem AT cujo nome do preço termina em "- Camila" (`regras.extrair_atendente_ia`). A linha IA tem base, valor 0 e não gera participação. Fica fora de `resumo_por_beneficiario`, dos totais congelados do fechamento, do ranking e de qualquer total do time. Continua **reivindicável** como a venda `sem_codigo`, aparece em "Vendas sem código" com o chip "Camila (IA)", e a atribuição aprovada a transforma em venda normal. No xlsx aparece como "IA (sem comissão)".
- **`/comercial/desempenho`** (`services/comercial/desempenho.py`, `comercial_desempenho.html`, menu logo depois de Ranking). Mostra resumo do time, por vendedora, por produto, o bloco IA (só gestor) e a evolução em Chart.js, com os dados via `application/json`. Comparação padrão com o período anterior; mês corrente compara os mesmos dias. Vendedora só compara com mês. Meta do time = soma das metas (`ler_metas_mes(mes, None)`), visível para todos; as metas individuais seguem recortadas.
- **Isolamento.** A vendedora vê os números gerais do time e os próprios, a posição e a contribuição (período, ano e meta), e nunca um número individual de outra vendedora. O mesmo vale para o **Ranking** e o **Top 3** da Visão geral: das outras, só posição e nome, e a vendedora ordena só por vendido.
- **Acumulado do ano.** Lê os snapshots **guardados** (`snapshot.ler_guardado`, sem recalcular). Mês passado sem snapshot **não é calculado na requisição**: o acumulado vira "—" com a nota "acumulado incompleto". Os meses de 2026 precisam estar guardados (aquecimento feito após o deploy).

## Comercial — busca alternativa do valor-base (2026-11-09)

O gestor viu duas vendas em "Sem valor-base" (HP1930038622, Cross 10x; HP1190909150, Parcelamento Inteligente 12x). A busca por `sem_impostos + taxa` não achava a base. Agora `Venda.valores_alternativos` (montado em `db_readers/comercial.py::_valores_alternativos`) e `calculo._base` tentam, **só se o valor de hoje falhar**, parcela × N no Parcelamento Inteligente e depois o `valor_de_compra_com_impostos`. A venda que já achava base não muda. Detalhe e números em [[METODOLOGIA_EXTRACAO_DADOS]] §14. Os snapshots dos meses abertos precisam ser recalculados (o próximo ETL invalida).

## Comercial — fase 2 (2026-11-06)

Telas, gravação e fechamento da área Comercial ([[PLANO_AREA_COMERCIAL_COMISSOES]], [[PLANO_IMPLEMENTACAO_COMERCIAL_FASE2]]). Código na branch `comercial-fase2` (aguardando revisão final e merge); **em validação — o pagamento ainda sai pela planilha**.

**Tabelas** (banco operacional, `SUPABASE_USERS_URL`; DDL em `frontend/db_readers/comercial.py`): `comercial_vendedores` (código AT → pessoa), `comercial_acessos` (e-mail → nível), `comercial_regras_percentual` (% por plataforma/modalidade/tipo/categoria/vendedor, com vigência), `comercial_valores_base` (valor-base por oferta, com vigência), `comercial_participacoes` (Rafael Batista/Lago no time), `comercial_ofertas` (codigo_do_preco → código AT), `comercial_atribuicoes` (reivindicação/atribuição manual de venda, com aprovação), `comercial_janela_reativa` (janela manual por lançamento), `comercial_metas`, `comercial_bonus`, `comercial_decisoes_reembolso` (mantém/tira), `comercial_ajustes` (com justificativa), `comercial_historico` (quem/quando/antes → depois de toda alteração), `comercial_snapshot` (resultado do mês pré-calculado) e `comercial_fechamentos` (mês congelado). Editar percentual, valor-base ou participação **versiona** (fecha a vigência anterior, insere a nova), nunca dá UPDATE no valor.

**Acesso.** `comercial_acessos` guarda o nível: `master`, `coordenador`, `vendedor` (+ código AT) ou `consulta`. Master = coordenador = tudo; vendedor só o próprio; `admin` do painel = master. `consulta` (Financeiro/RH, desde 2026-11-10) só tem `ver_time`: vê tudo o que o gestor vê (time, comissão de cada vendedora, Excel, mês fechado, pendências), mas nenhuma ação — os formulários somem (`edita`/`edita_bonus`/`fechar`/`reabre` exigem a permissão da ação) e o POST devolve 403; "Regras e vendedores" fica fora do menu. O CHECK de nível da tabela foi trocado pela migração `SQL_MIGRACAO_ACESSOS_CONSULTA`. O isolamento do vendedor é na **camada de serviço** (a consulta já filtra), não no template. Toda rota está em `ROUTE_PERMISSIONS` (`_CMRC_AREA`); o nível fino é checado no handler. Não pode remover o próprio acesso nem rebaixar o último master.

**Ajustes de 2026-11-10 (pedido do comercial).**
- **Atendimento:** só gestor vê (`acesso.ve_atendimento`). Vendedor e `consulta` não veem, seja qual for o papel no painel. O papel `comercial` só vê com master/coordenador; o marketing segue vendo. O menu e as quatro rotas `/atendimento*` checam isso. A home do papel `comercial` passou a ser `/comercial`.
- **Venda sem código AT é venda do marketing.** Não aparece nas Inconsistências, nem na tabela e no Excel de Comissões do gestor (`telas._do_marketing`). As vendas da Camila (IA) seguem no bloco próprio do Desempenho.
- **Reivindicação:**
  - Para a vendedora, o menu se chama "Reivindicações".
  - Ela busca a venda pelo **telefone do contato**: vendas sem código ou da Camila, no mês atual e no anterior, se estiverem abertos. A comparação é por DDD + 8 últimos dígitos (`com.transacoes_do_telefone`), feita só sobre as vendas candidatas.
  - Ao reivindicar, informa a conexão (lista fixa `inconsistencias.CONEXOES`), o telefone e a justificativa. Os três são obrigatórios e ficam nas colunas novas de `comercial_atribuicoes` (migração `SQL_MIGRACAO_ATRIB_JUSTIFICATIVA`).
  - O gestor vê os três dados e responde com 👍 Aprovar ou 👎 Recusar; o motivo da recusa é opcional. A resposta aparece em "Suas reivindicações".
- **Desempenho:**
  - Os meses guardados ficam decodificados na memória do processo, presos à versão do mês (`snapshot.versoes_guardadas`, uma consulta leve sem o jsonb).
  - Com isso, o acumulado do ano caiu de ~27 s para ~1 s depois da primeira leitura.
  - O aquecimento (`prewarm.warm_comercial`) já deixa o ano carregado no boot e depois de cada ETL.
  - Store injetado (testes) não usa o cache.

**Visão geral: todas as vendas (2026-11-11, pedido do Rafael).** Abaixo do Top 3, `/comercial` lista uma linha por venda do período (`telas.todas_as_vendas`), da mais recente para a mais antiga. Ela recebe as linhas já filtradas por `linhas_visiveis`: o gestor vê o time e a vendedora só as próprias, sem a coluna Vendedora. Ficam de fora a participação, que repetiria a venda, e a venda do marketing; a IA entra, marcada "IA (sem comissão)". Ajuste ou atribuição manual leva a etiqueta "manual". Tem uma busca na própria página (nome, código, transação ou produto, lidos de `data-busca`) e um botão "Baixar Excel", que é o mesmo `/comercial/comissoes.xlsx`.

**Ajustes de 2026-11-18 (pedido do Rafael). Valem para o ano inteiro.**
- **Reativa só para venda LEAD.**
  - Dentro da janela do lançamento, só é Reativa a venda de categoria com LEAD (`regras.categoria_permite_reativa`). Apostila, planner e venda sem categoria são Ativa.
  - Nas categorias mistas ("LEAD/CROSS SELL"), quem decide é o "Nome deste preço": "COM. CROSS…" e "COM. UP…" são Up/Cross Sell e portanto Ativa (`_RE_ALUNO_NO_NOME` passou a reconhecer "COM. UP"). O resto é LEAD.
- **Black Vitalícia segue só o período** (`regras.JANELAS_BLACK`): de 12 a 19/10/26 é Reativa e fora disso é Ativa, seja Lead, Cross ou Up Sell. A janela do lançamento não conta. A Black é reconhecida por `_e_black`: categoria começando com BLACK ou produto com "black".
- **Gestor que também vende.**
  - `comercial_acessos.vendedor_codigo` passou a valer também para master e coordenador. O campo é opcional e o código precisa estar cadastrado; o nível consulta nunca tem código.
  - Com código, a página Inconsistências mostra a ele, além da fila de gestor, os blocos "Reivindicar uma venda (suas vendas)" e "Suas reivindicações" (`inconsistencias.pode_reivindicar`).
  - Sem código no formulário, a reivindicação vai para o código dele (`codigo_do_pedido`), e ele aprova na mesma fila das vendedoras. Caso real: o Rafael, AT12.
- Impacto medido em 18/11, comparando a regra nova com a antiga sobre os mesmos dados: +R$ 140,84 no ano. Outubro não muda, porque a janela da Black já era de 12 a 19/10.

**Reivindicação ágil (2026-11-25, pedido do Rafael: "muito lento para alimentar e para o gestor aprovar").**
- Causas medidas:
  - Cada aprovação marcava o mês como desatualizado, e a página para onde o gestor voltava recalculava o mês inteiro na hora (~12 s mais a gravação; ~25–30 s por aprovação).
  - Achar uma venda para validar ou para descobrir o mês a invalidar baixava o snapshot inteiro do mês (2,5–4 s).
  - A busca por telefone baixava o mês anterior inteiro.
  - Cada consulta custa ~1 s, entre pre-ping, `SET statement_timeout`, a consulta e o rollback.
- O que mudou:
  - **Recálculo em segundo plano.** Depois da ação, `snapshot.recalcular_em_segundo_plano` roda um recálculo por mês. Pedidos durante o cálculo viram uma rodada a mais, então 10 aprovações seguidas dão 2 recálculos. Ao terminar, guarda o mês na memória com a versão nova.
  - **Página servida da memória.** A página de Inconsistências usa `obter_mes_tela`: devolve o mês da memória mesmo desatualizado e pede o recálculo. Sem memória, usa o caminho normal. Comissões, Visão e Ranking seguem estritos, com `obter_mes`, que espera o recálculo em andamento em vez de duplicá-lo.
  - **Leitura cirúrgica.** `snapshot.linhas_das_transacoes` traz só as linhas pedidas do jsonb, via `jsonb_array_elements` no banco, do congelado se o mês está fechado. `snapshot.transacoes_candidatas` traz só os códigos reivindicáveis. `inconsistencias.linha_guardada` e a busca (`buscar_telefone_rapido`) usam essas funções, com uma consulta de telefone para os dois meses.
  - **Menos consultas em sequência.** `exigir_venda_de_mes_aberto` pula duas consultas quando não há mês fechado. A rota roda em paralelo o mês e a fila, e depois os conflitos e a busca. Os meses fechados e as candidatas do mês anterior também saem juntos.
  - **Venda que chegou depois do cálculo (2026-11-26).** Caso real: o pedido TMB 2385433, efetivado em 21/11, só apareceu na tabela da TMB em 25/11, depois do snapshot das 16h35, junto com outros 56 pedidos de 19 a 23/11. Na reivindicação pelo código, `linha_da_venda(..., recalcular_se_faltar=True)` resolve: se a venda não está no snapshot mas existe na plataforma (`data_da_venda`) num mês aberto, recalcula esse mês na hora e procura de novo. Código inexistente ou de mês fechado não recalcula. A busca por telefone continua dependendo do último cálculo: o refresh do ETL, o dia seguinte ou o botão "Recalcular".
- Medido do PC, contra o banco real:

  | Ação | Antes | Depois |
  |---|---|---|
  | Página depois de aprovar | ~15–20 s | ~1,9 s |
  | Busca por telefone | ~9,5 s | ~4,5 s |
  | Achar uma venda | ~4 s | ~1,2 s |
  | Conferir mês aberto | ~3,2 s | ~1,1 s |

**Desfazer recusa por engano (2026-11-27, Rafael: o gestor recusou sem querer uma reivindicação que era para aprovar, e a vendedora não conseguiu pedir de novo).** A `comercial_atribuicoes` tem uma linha por venda (`plataforma, transacao`), então a recusa trava um novo pedido (`ja_recusada`) de propósito: só o gestor desfaz. Na fila de Reivindicações, o gestor tem agora a lista **Recusadas recentemente** (as 30 últimas de origem `reivindicacao`, `SQL_FILA_RECUSADAS` em `ler_fila`), com o botão **Desfazer recusa e aprovar** → `POST /comercial/atribuicoes/desfazer-recusa` → `com.desfazer_recusa`: declaração exata `SQL_ATRIB_DESFAZER_RECUSA` (na guarda, `ESCRITAS_TELA`) que só sai de `recusada` para `aprovada`, grava `motivo = 'recusa desfeita pelo gestor'` e o histórico `recusada (ATx) → aprovada (ATx): recusa desfeita pelo gestor`. A origem continua `reivindicacao`, então a venda segue em "Suas reivindicações" da vendedora (a atribuição direta, `SQL_ATRIB_GESTOR`, trocaria a origem para `gestor` e a tiraria dessa lista). Mesmas travas da aprovação: mês aberto (Ruling 17), nível `aprovar`, recálculo do mês em segundo plano. Testes em `tests/test_comercial_inconsistencias.py` (`desfazer_recusa`, `recusa_por_engano_desfeita_pela_tela`).

**Vendas da Hotmart Brabo Editora no comercial (2026-11-30, Rafael: a venda HP3169195746 não aparecia para reivindicar).** Desde 19/11/26 a conta Brabo Editora também vende Black Vitalícia 2026, Mentoria Vitalícia BBSA e apostilas pelo comercial (nome do preço com "COM. LEAD - AT9" etc.), mas o motor só lia a `hotmart_oficial` e a `tmb_oficial`. Agora `ler_vendas` lê também a `hotmart_editora_oficial` (`_SQL_EDITORA_PERIODO`, só `produtor_a = PRODUTOR_EDITORA`, tabela de ~6 mil linhas lida inteira) e junta às da principal como plataforma `hotmart`: mesma chave HP…, mesma tabela de valor-base, mesmas regras; transação já presente na principal nunca entra duas vezes. A busca por telefone (`SQL_FONES_HOTMART`), a data da venda para recalcular venda tardia (`SQL_DATA_DA_VENDA_HOTMART`) e o nome da oferta pelo código do preço (`_SQL_NOMES`) olham as duas tabelas. Efeito em nov/26, medido no banco real: 16 vendas com código passam a ter comissão (Black Vitalícia: AT4 6, AT11 5, AT9 4, AT12 1), 5 ficam "sem valor-base" (Mentoria BBSA pela Editora e uma apostila: preço fora da tabela), 96 sem código ficam reivindicáveis; +R$ 977,51 de comissão com as participações. Teste: `tests/test_comercial_vendas_editora.py`.

**Recálculo da comissão: aviso do ETL + rede de segurança de 30 min (2026-11-30).** Venda da Hotmart/TMB entra no banco operacional por fora do ETL, às vezes atrasada (o lote TMB de 19–25/11 só apareceu em 26/11, e o pedido 2384816 ficou invisível na busca por telefone). Quem mantém o snapshot em dia é o aviso do ETL: cada ciclo curto do scheduler (~20–30 min) chama `/api/etl/refresh`, e `warm_active(origem="etl")` marca o comercial desatualizado e recalcula o mês corrente e o anterior (conferido em 30/11: ETL terminou 10h03 → comercial invalidado 10h05; 10h27 → recalculado 10h35). Como rede de segurança para quando o ETL parar de avisar, `prewarm.schedule_periodic_comercial` (startup do app) roda a cada `COMERCIAL_RECALC_MIN` (padrão 30; 0 desliga): lê só as versões (`snapshot.versoes_guardadas`) e, se todo mês aberto tem snapshot com até 30 min e não desatualizado (`prewarm.comercial_em_dia`), não faz nada; senão roda `warm_comercial` (pula mês fechado, mais o acumulado do ano). `warm_comercial` não reentra; rodada que falha vira log e o ciclo segue. Atenção: o conector do Easypanel devolve o env dos serviços como `[REDACTED]` — não serve para saber se uma variável está definida (em 30/11 isso levou à conclusão errada de que faltava o `ETL_REFRESH_TOKEN`), e `updateAppEnv` substitui o env inteiro: variável de produção se muda pela interface. Testes em `tests/test_comercial_snapshot.py` (`ciclo_do_comercial`, `comercial_em_dia_regra`).

**Categoria TMB pelo nome do produto (2026-11-30, autorizado por Michel).** A categoria da venda TMB (LEAD / CROSS SELL / UP SELL) vinha só de `utm_campaign` e `oferta`, que na maioria dos pedidos chegam "Organico" ou vazias; a categoria está no sufixo do produto ("Mentoria Vitalícia - INSS - Lead17990", "…Crossell8995", "…UpSell8909"). Sem categoria, a venda com código caía em "sem valor-base" (comissão R$ 0) e nunca virava Reativa. Agora `regras.categoria_tmb(utm_campaign, oferta, produto)` lê o produto por último, com padrão estrito (`_CATEGORIA_NO_PRODUTO`: palavra começando em LEAD, CROSS ou UP SELL); "Ancoragem", "Downsell" e produto sem sufixo seguem sem categoria. Efeito medido no banco em 30/11: outubro 13 vendas com código passam a ter comissão (+R$ 537,19 com participações), novembro 45 (31 Reativa, 14 Ativa; +R$ 980,08). Teste: `tests/test_comercial_regras.py::test_categoria_tmb_pelo_nome_do_produto`.

**Custo por consulta: conexão sem idas e voltas extras (`src/db_engine.py`, 2026-11-26).** Vale para as duas engines, do painel e do ETL.
- Os dois bancos passam pelo pooler do Supabase em modo transação (porta 6543), a ~0,2 s de ida e volta do PC.
- Antes, cada uso de conexão fazia 5 idas e voltas (~1 s): pre-ping (`SELECT 1`), `BEGIN`, `SET statement_timeout` no checkout, a consulta e o `ROLLBACK` da devolução.
- O que mudou:
  - **Limite de tempo.** Vai como `SET LOCAL statement_timeout = <limite>` colado na primeira consulta de cada transação, na mesma ida e volta: o evento `begin` marca a transação e o `before_cursor_execute` prefixa. `LOCAL` vale só naquela transação, que é o que o modo transação exige, porque cada transação pode cair num backend diferente. Quem sobe o limite com o próprio `SET LOCAL` (aquecimento do debriefing, `ler_vendas`) continua valendo, porque vem depois.
  - **Teste de vida.** Só roda em conexão parada há mais de 60 s (`_PING_SE_PARADA_S`). A conexão que falha vira `DisconnectionError` e o pool abre outra.
  - **Ficam sem prefixo:**
    - conexão em autocommit, porque `REFRESH ... CONCURRENTLY` e `VACUUM` não aceitam outro comando na mesma mensagem;
    - cursor nomeado e `executemany`, que recebem o `SET LOCAL` numa execução separada;
    - `raw_connection()`, que não passa pelos eventos de cursor: o script define o próprio limite.
  - A guarda de escrita das tabelas somente-leitura olha o SQL original, antes do prefixo.
- Medido do PC:
  - Consulta simples: ~1,0 s → ~0,6 s. O `BEGIN` separado do psycopg2 é o que sobra.
  - Página de Inconsistências depois de aprovar: 1,9 → 1,5 s.
  - Achar uma venda: 1,2 → 0,95 s.
  - Conferir mês aberto: 1,1 → 0,6 s.
- Testes: `tests/test_db_engine_conexao.py`.

**Snapshot.** `obter_mes` devolve `comercial_snapshot` e só recalcula se faltar, se tiver `invalidado_em` ou se `gerado_em` for de dia anterior (SP). O refresh do ETL (`/api/etl/refresh`) chama `marcar_desatualizado()`; o warm-up recalcula o mês corrente e **não recalcula mês fechado**. Período livre: só gestor, até 92 dias; `?mes=` de 2026-01 ao mês corrente.

**Guarda de escrita.** `exigir_so_comercial` só deixa passar: INSERT em tabela da allowlist `comercial_*`, os textos exatos registrados (constantes do módulo, comparados após normalizar espaços — UPDATE/upsert/DELETE só assim, nunca por padrão genérico) e as migrações registradas (`ALTER TABLE comercial_snapshot ADD COLUMN IF NOT EXISTS invalidado_em`). Qualquer outro SQL estoura; `hotmart_*`/`tmb_*` continuam só-leitura.

**Telas.** `/comercial` (visão geral), `/comercial/comissoes` (+ `.xlsx`, com prefixo anti-fórmula), `/comercial/ranking`, `/comercial/inconsistencias` (reembolso a verificar, conflito de código, sem valor-base, sem regra; venda sem código AT é orgânica e vira lista pesquisável para reivindicar), `/comercial/regras` (vendedores, acessos, percentuais, participações, bases, ofertas, janelas, metas). POSTs: `recalcular`, `reivindicar`, `atribuicoes/aprovar|recusar`, `atribuir`, `reembolso`, `ajuste`, `bonus`, `fechar-mes`, `reabrir-mes`, `regras/*`. Os templates não levam dado em JS inline (`data-*`).

**Fechamento e estorno.** Fechar congela as linhas, bônus e totais em `comercial_fechamentos`; `obter_mes` passa a devolver o congelado. Total pago = elegível + prevista + bônus (**opção A, confirmada pelo usuário em 06/11/26**: a prevista é paga no fechamento e um cancelamento dentro do prazo vira estorno no mês seguinte). Exige 0 "reembolso a verificar". Estorno = linha congelada cuja venda hoje está cancelada (≤7 dias) ou com decisão "tira" → linha negativa no **1º mês aberto** seguinte; venda tardia de mês fechado também cai no 1º mês aberto, sem duplicar. Horizonte determinístico: `HORIZONTE_MESES = 2` meses fechados contíguos antes do mês, mais qualquer linha com decisão "tira" (qualquer idade). Só o **último** mês fechado reabre (`reabrir_ordem`). Escritas são recusadas pelo **mês de efeito** (`mes_fechado`, `fora_do_horizonte`, `mudou_durante_o_fechamento`). Venda congelada que hoje está "reembolso a verificar" sem decisão aparece no 1º mês aberto com valor 0 ("venda de AAAA-MM (fechado)"), entra na fila de Inconsistências e trava o fechamento desse mês até o gestor decidir ("tira" vira estorno).

**CLI.** `scripts/comercial_carga_inicial.py --dry-run|--gravar|--migrar` (`--gravar` cria só o que falta, em lote numa transação, idempotente; semeia `comercial_acessos` só se a tabela estiver vazia, para não devolver acesso removido; `--migrar` = só tabelas e migrações, sem dados) e `scripts/comercial_conciliar.py --cadastros banco|planilha` (sistema × planilha usando os cadastros do banco ou da planilha).

## Tabelas de anúncios — consulta de histórico, transação das cargas e schema (2026-11-09)

Saiu da revisão [[REVISAO_TABELAS_ADS_2026-11-09]].

- **Histórico de criativos de lançamentos anteriores** (`frontend/db_readers/ads_meta.py`, `_ler_nomes_anteriores`, usado por `get_historico_ad_codes` e `get_historico_ad_nomes`). Era a query mais cara do banco: ~12,5 h de CPU entre 21/09 e 09/11/26. O filtro `lancamento_codigo ILIKE 'PI-%'` forçava seq scan. Agora é faixa de texto, `>= 'PI-' AND < 'PI.'`, que vale porque o código é sempre maiúsculo e `.` vem logo depois de `-` em ASCII. O resultado é idêntico ao do `ILIKE` (conferido em 6 lançamentos nas duas tabelas) e cai de 150–2.300 ms para 17–54 ms. As duas funções leem os nomes uma vez só e têm cache por processo de 6 h (antes: 30 min numa e nenhum na outra). 11/11/26: as duas funções compartilham a mesma leitura (`_nomes_anteriores`). Na Black, com o cache frio, a consulta rodava duas vezes. O cache é esquecido (`reset_historico_cache`) no aquecimento pós-ETL quando rodou `meta_ads` ou `google_ads` (`prewarm.warm_active`). Teste: `tests/test_historico_ad_codes_cache.py`.
- **Públicos/demografia do Google e região/demografia do Facebook (Meta)** (`upsert_audiences`/`upsert_demographics` em `etl_google_ads.py`, `upsert_region`/`upsert_demographics` em `etl_meta_ads.py`). O `to_sql` agora roda na mesma transação do DELETE, como já acontecia na diária desde 27/10. Antes, a janela ficava vazia entre os dois passos. Validado com a rodada de 09/11, as quatro tabelas gravadas.
- **`etl/schema.sql` alinhado ao banco:** `google_ads_daily.customer_id`, `idx_meta_lancamento_date`/`idx_google_lancamento_date` e `idx_meta_conta`/`idx_google_conta`, que existiam só em produção. Os quatro índices também estão em `etl/indexes_performance.sql` (CONCURRENTLY).
- **`GET /api/launch-config/{code}` (wizard), 11/11/26.** A rota é `async`, mas rodava `read_launch_config` e `_compute_launch_defaults` direto no loop, e o servidor inteiro parava enquanto isso. A primeira chamada para PI-NOV-26 levou 58 s, dos quais 28 s eram o `COUNT(*)` em `leads`, perto do `statement_timeout` de 30 s. As duas funções agora rodam em `run_in_threadpool`. `autodetect_launch_data` (`launches.py`) tem cache por processo de 10 min. Uma falha não fica no cache: quando a contagem passa de 30 s, o wizard abre sem `meta_leads` e a próxima abertura tenta de novo. Teste: `tests/test_autodetect_launch_cache.py`.
- **Manutenção do banco, 11/11/26.** Seis índices sem uso foram apagados: o duplicado de `leads.lancamento_codigo`, `idx_leads_utm_content`, `idx_*_ad_id` e `idx_*_lancamento`. A `leads` ganhou autovacuum com scale factor 0,02. Depois do `VACUUM`, a contagem por lançamento caiu de 30 s para menos de 1 s. Detalhes e definições para recriar: [[REVISAO_TABELAS_ADS_2026-11-09]].
- **Grupos de WhatsApp (`whatsapp_eventos.py`): leitura incremental, 11/11/26.**
  - **O problema:** com o cache de 5 min, o leitor baixava todos os eventos do lançamento a cada rodada (165–187 mil linhas em PES-NOV-26 e PI-NOV-26). Isso dava ~4 GB/dia de egress no Supabase, mais da metade do ciclo, e colocou a organização perto da cota de 250 GB.
  - **Como funciona agora:** o processo guarda os eventos (`_eventos`). A cada rodada, relê só as últimas 3 h (`_JANELA_RELEITURA`) e troca essa janela pelo que o banco devolve; um evento atrasado ou apagado dentro dela sai certo. A cada 6 h (`_RECARGA_TOTAL`) relê tudo, o que corrige atrasos maiores que a janela. Há uma trava por lançamento.
  - **Resultado:** ~1–2 mil linhas por rodada, em 0,1 s em vez de 4–6 s. Card idêntico ao da leitura completa, conferido nos dois lançamentos com o cache simulado de 1 h e de 24 h atrás.
  - Teste: `tests/test_whatsapp_eventos_incremental.py`.
- **Grupos de WhatsApp: filtro por nome exato, com índice, 26/11/26.**
  - **O problema:** mesmo incremental, o filtro era `nome_campanha ILIKE '%[COD]%'`. Com `%` no começo, nenhum índice serve, e toda chamada lia a tabela inteira (2 mi de eventos, 330 MB, 42 mil blocos), inclusive em lançamento sem evento nenhum. Somava ~45% do tempo e do disco lido do banco: 1.020 chamadas e 242 GB lidos do disco desde a troca para o Medium. Expulsava do cache o resto do painel, e foi parte do travamento de 25/11 (ver [[REVISAO_TABELAS_ADS_2026-11-09]]).
  - **Como funciona agora:** `_consultar` lê os nomes distintos de campanha (~30) com um "loose index scan" (`_SQL_NOMES`). Escolhe em Python os que contêm "[COD]" (`_nomes_do_lancamento`, a mesma regra do ILIKE, com `CODIGOS_EVENTOS`) e filtra com `nome_campanha = ANY(:nomes)`. Lançamento sem nome não consulta a tabela.
  - **Índice novo:** `idx_leads_grupos_eventos_camp_ts ON leads_grupos_eventos (nome_campanha, "timestamp")`, 40 MB, criado com `CONCURRENTLY` em 26/11. A tabela é da automação e não está no `schema.sql`, por isso a definição fica registrada aqui.
  - **Resultado:**
    - Os mesmos eventos linha a linha nos 11 casos testados: completo e janela de 3 h, em PI-NOV-26, PES-NOV-26, PES-SET-26, PES-JAN-26, PI-AGO-26 e PBB-JAN-27 (sem evento).
    - PI-NOV-26 completo: de 3,45 s e 42 mil blocos para 0,24 s e 15 mil blocos.
    - Lançamento sem evento: de 6,2 s para 0,1 s.
  - Teste: `tests/test_whatsapp_eventos_nomes.py`.
- **`VACUUM (ANALYZE) lead_utm_lancamento`, 26/11/26.** A tabela nunca tinha passado por vacuum e só 64% das páginas estavam marcadas como visíveis. Com isso, `COUNT(DISTINCT contact_id) ... WHERE lancamento_codigo = ...` (2.193 chamadas, chamado do comparativo, de vendas, do Typeform e dos grupos) ia à tabela a cada linha. Depois do vacuum: 100% visível, consulta só no índice (`idx_lead_utm_lancamento_lanc_contact`, 0 heap fetches), de 1,4 s em média para 68 ms no PI-NOV-26.

## `/verba` no layout da planilha "Verba Diária" (2026-11-10)

A página espelha a planilha do Drive, de cima para baixo: 4 cards (Previsão, Investido, Captação Previsto, Captação Realizado — estes com total por plataforma e % Google/Meta/TikTok), blocos da Pré-Qualificação (Previsão / Verba investida / Restante: total, por dia e % por público), tabela "Dias da Semana" (investida × previsão diária, gasto × previsto até hoje) e divisão por público em cada dia. As curvas com o diário de ações, o previsto × realizado por dia e as sub-etapas de remarketing ficam abaixo, como extras.

- Dados: `resumo_por_plataforma`, `blocos_pre_quali`, `tabela_dias_semana`, `hoje_brasil` em `frontend/services/orcamento.py`; a rota só monta o contexto (`verba_page`).
- "Por dia" da pré-quali: previsão ÷ dias da etapa, investida ÷ dias decorridos, restante ÷ dias que faltam (a planilha misturava divisores).
- `previsto_por_etapa` agora cai no `total` da etapa quando `meta_investimento_pre_quali/captacao` do `launch_config` está vazio (PI-NOV-26 estava; o card de previsão saía zerado).
- Fora do layout: "Orçamento Diário das Campanhas – Pré Quali" (divisão manual por sub-campanha) e a linha "PQ / Impulsionar" (sem categorização no sistema, aparece como "–").

## Debriefing: forma de pagamento com valor recebido × projetado (2026-11-11)

A seção de forma de pagamento (barras, pizza, tabela de métodos Hotmart) saiu de depois do "Detalhamento de Oferta" e agora fica logo abaixo de "Vendas por Dia — Carrinho Aberto", dentro do Resumo Executivo, com uma tabela nova **Recebido × Projetado × A receber** por forma (Hotmart + TMB).

- **Projetado** = valor contratado da venda (o mesmo que soma a Receita Líquida).
- **Recebido, Hotmart** = soma de tudo que foi cobrado dentro do período, inclusive as cobranças seguintes de um parcelado (as linhas que `_parcela_unica_info` marca como repetição e que não contam como venda). Limitado ao projetado do método. Campos `projetado`/`recebido` em `HotmartDetails.pagamentos`.
- **Recebido, TMB** = só contrato quitado (status Efetivado/Pago). A exportação do TMB não traz as parcelas pagas de um contrato "Em Dia", então o parcelado em andamento entra inteiro em "A receber" (conservador). Campo novo `TmbDetails.pagamentos`.
- Montado em `frontend/services/debriefing.py` (`pagamentos_valores`, `pv_projetado`, `pv_recebido`).
- Baseline de caracterização regravado só para `read_hotmart_details` e `read_tmb_details` (campos novos); `ATUALIZAR_BASELINE=1` sobrescreve o arquivo inteiro com as entradas dos testes selecionados — enxertar as duas entradas à mão, como foi feito.

**Atualização 11/11/26 — só carrinho aberto.** `read_hotmart_details` e `read_tmb_details` liam o período inteiro do lançamento (pré-quali em diante) enquanto `read_vendas` já usava só a janela do carrinho; a tabela de forma de pagamento mostrava 66 vendas no PES-NOV-26 (contra 20 do carrinho). Agora os dois usam `carrinho_start_date`..`carrinho_end_date` (a segunda da live até o fim do carrinho), a mesma janela do `read_vendas`. Baselines de caracterização do Hotmart/TMB regravados (janela menor nos lançamentos fechados).

## Debriefing: seção "Métricas do lançamento" (2026-11-11)

Os quadros que ficavam no fim do Resumo Executivo — Pico Grupos VIP / Normais, os 4 quadros da Hotmart (pago, taxa de parcelamento, taxa Hotmart, líquido do produtor) e a linha de Leads/CPL da Captação e por fonte — saíram de lá e formam uma seção própria, **"Métricas do lançamento"**, logo abaixo de "Compradores pelo Dia que Entraram no Grupo". Só mudou a posição no template (`frontend/templates/debriefing.html`); os dados são os mesmos. A chave da seção (slug do título) é nova: visualizações salvas antes de 11/11/26 mostram a seção no fim da página até alguém reordenar e salvar.

**Barra de controles fixa (12/11/26).** No debriefing, a barra "Recolher / Expandir / Seções / Buscar / Atualizar agora / Gerar PDF" (`.dbf-accordion-controls`) agora é `position: sticky` e acompanha a rolagem, logo abaixo do cabeçalho (`.hdr`, também sticky). O topo exato (`--dbf-sticky-top` = topo + altura do `.hdr`) é medido por um script pequeno na própria página, porque muda com o subnav e no celular; a barra ganha sombra (`.is-stuck`) quando está grudada e volta ao fluxo normal na impressão.

## Oferta avulsa de outro produto contando num lançamento (2026-11-12)

`launch_config.hotmart_produto_ids` agora aceita, além do id do produto, **`oferta:<codigo>`** — o `off=` do link de checkout (coluna `codigo_do_preco`, em minúsculas). A venda daquela oferta entra no lançamento mesmo que o produto seja de outro projeto. Caso de uso: o upsell "Black Vitalícia 2026 — Oferta Funil de Vendas TJSP" (`oferta:izfne8k1`, produto `8643509` da Black) que é do funil do PES-NOV-26.

- `frontend.utils.split_hotmart_ids` separa (produtos, ofertas); `read_vendas` e `read_hotmart_details` filtram `(produto do projeto OU oferta listada)`. Sem coluna nova nem mudança no wizard.
- Entra em `read_vendas`, no detalhamento do debriefing (oferta, forma de pagamento, timeline) e no total.
- **Fora, por enquanto:** `read_dia1_sales` (curva da 1ª hora), afiliados e perpétuo seguem só por produto.
- A mesma venda continua contando também no lançamento dono do produto (BV-26 tem o `8643509` inteiro): não há desconto automático entre lançamentos.

**Vendas por produto em "Métricas do lançamento" (12/11/26).** A seção ganhou a tabela "Vendas por Produto": cada produto que compõe a venda do lançamento (Hotmart + TMB) com vendas, % de vendas, faturamento líquido, % do faturamento e ticket médio, mais o TOTAL (fecha com a Receita Líquida). Uma oferta avulsa de outro produto (`oferta:<codigo>`, ex.: upsell da Black no funil do PES) aparece em linha própria. Dados: `HotmartDetails.produtos` e `TmbDetails.produtos` (agrupados no leitor, só carrinho aberto) → `vendas_por_produto` em `frontend/services/debriefing.py`. Baselines de caracterização do Hotmart/TMB regravados pelo campo novo.

## Página /resumo — painel de vendas numa tela só (2026-11-12)

Nova aba **Resumo** no menu (Visão Geral, último item, depois de Verba do Lançamento). A **disposição dos dados** segue um painel de referência — 4 cartões (Receita Líquida, ROAS*, Qtd. de Vendas, Ticket Médio), Número de Vendas (por produto), Vendas por Dia, Já eram alunos × Novos alunos, Modelo de Pagamento, Investimento, Lucro e a hora da venda mais recente — mas o **visual é o do tema** (tokens `--bs-*`, cabeçalho `.hdr`, grade de 8px; os gráficos leem as cores dos tokens). Rota `resumo_page` (`frontend/routes/analytics.py`), contexto em `frontend/services/resumo.py`, tela `frontend/templates/resumo.html` (Chart.js).

- **Números:** receita/vendas de `read_vendas`; investimento = Meta + Google + WhatsApp (o mesmo do `/funil`); ROAS = receita ÷ investimento; Lucro = receita − investimento. Conferido com o painel de referência do PES-SET-26: ROAS 3,41 contra 3,40 e pico de 1.128 vendas em 17/09, com diferença de ~0,3% de receita por vendas lançadas depois.
- **Vendas por produto:** `HotmartDetails.produtos` + `TmbDetails.produtos`; o sufixo de oferta do TMB ("- Lead…", "- Crossell…", "- UpSell…") sai do nome para a mesma Mentoria não virar várias barras; oferta avulsa de outro produto (`oferta:<codigo>`) fica em barra própria.
- **Modelo de pagamento:** as 4 faixas exclusivas do debriefing (à vista, 12x, outras parcelas, entrada de boleto parcelado) — não tem as categorias de recorrência do painel de referência.
- **Aluno × novo:** não existe cadastro de alunos no banco. `read_perfil_compradores` (`frontend/db_readers/resumo.py`) classifica cada comprador do lançamento (por e-mail) pelas compras pagas ANTERIORES ao início do carrinho (Hotmart + TMB): do mesmo projeto, de outro projeto ou nenhuma (novo aluno). É aproximação pelo histórico de vendas, não pelo LMS.
- **Hora da última venda:** `ultima_venda` em `HotmartDetails`/`TmbDetails` (`parse_ts_brt`, horário de Brasília).

**Produtos nas Matrículas (12/11/26).** O cartão "Matrículas" do debriefing ganhou, **dentro do bloco colorido do lançamento atual**, uma linha "Produtos:" com um chip por produto que compõe a matrícula (nome, vendas e etiqueta): **Lançamento** para os produtos do próprio lançamento (principal e BLP) e **Upsell · oferta de outro produto** para a oferta avulsa de outro produto (`oferta:<codigo>`, ex.: upsell da Black no funil do PES). Usa `dbf.vendas_por_produto`, o mesmo dado da tabela "Vendas por Produto" de Métricas do lançamento.

**Tabela "Hotmart — por método de pagamento" diagramada (12/11/26).** Largura limitada (1040px, as colunas deixam de ficar coladas à esquerda com vão à direita), números alinhados à direita e sem quebra de linha nos nomes ("Parcelado Hotmart", "À vista"), coluna de % com barra de proporção, linha de TOTAL e cabeçalho "Outras parcelas" por extenso.

## Tela de loading: 100 frases e retrato do autor (2026-11-12)

O overlay de navegação (`#bs-loading-overlay`, `base.html` + `static/js/carregamento.js` + `static/css/layout.css`) passou de 34 para **100 frases** no conjunto padrão (`BS_QUOTES`) e ganhou o **retrato do autor** dentro do anel de carregamento.

- **Frases:** filósofos, grandes pensadores, bíblicas (texto da NVI 1993/2000, a NVI-PT do Bible Gateway, com autor, livro e versículo, ex.: "Salomão · Provérbios 16:3") e cientistas. Cada item é `[frase, autor, slug]`. Critério: só frase com fonte primária (obra, carta, discurso ou entrevista documentada) e na redação documentada. Conferência de 12/11/26 (Quote Investigator, Wikiquote, textos originais): saíram as atribuições erradas que vinham da lista antiga ("Somos o que fazemos repetidamente" era do Will Durant, "A simplicidade é a sofisticação máxima" não é do Leonardo, as duas do Drucker e as duas do Confúcio não se sustentavam), e as redações populares de Lavoisier, Russell, Suassuna, Goodall e Darcy Ribeiro foram trocadas pelo texto documentado. Frase nova precisa da mesma conferência. Os conjuntos dos temas de filme (Outatime, Predador, Homem-Aranha, Aranhaverso) não mudaram e não têm slug.
- **Anel:** `.bs-loading-spinner` agora tem 128px. O anel gira num `::before` e o retrato (`.bs-loading-foto`, 104px) fica parado dentro, com contorno na `--bs-accent`. A foto aparece e troca junto com a frase (depois de 400ms, a cada 7s). Os temas de filme continuam escondendo o anel e mostrando o sprite 8 bits deles (ver "Loadings 8 bits" abaixo).
- **Cor do tema:** os retratos são sanguínea/sépia; um overlay `mix-blend-mode: color` com 55% de opacidade em `--bs-accent` (`.bs-loading-foto::after`) tinge a foto com a cor do tema ativo.
- **Arquivos:** `frontend/static/img/pensadores/<slug>.webp`, 208px, cerca de 10 KB cada (77 autores, menos de 1 MB). O navegador baixa só o retrato da frase que aparece, e a próxima é pré-carregada. Se o arquivo falhar, aparecem as iniciais do autor no lugar (`.sem-foto`).
- **Geração:** `scripts/gerar_retratos_pensadores.py`. Gera por IA (ElevenLabs Flows, `POST /v1/flows/image`, modelo `gemini-3-pro-image`, 1:1 1K) no estilo estudo de Leonardo da Vinci e recorta para 208px. Por padrão gera só os slugs sem arquivo; `--so <slug>` refaz um retrato. O dicionário `PESSOAS` tem a descrição visual de cada slug. **Frase com autor novo exige uma entrada ali e rodar o script.** Os PNG brutos ficam em `outputs/_retratos_pensadores_bruto/` e não são versionados.

**Tema "Diretiva Primária" (12/11/26).** Easter egg do RoboCop (1987), chave `diretiva`, último da lista de temas de filme no seletor (ícone `ti-robot`). Paleta escura de aço azulado (`--bs-accent` `#5b9bd5`), cromo no `--bs-accent-2`, vermelho só no perigo e no ponto "ao vivo", ciano de HUD no info; números em Russo One (somada ao `@import` de `tokens.css`). No loading, o anel dá lugar a um capacete com o visor e a varredura vermelha indo e voltando (sprite 8 bits), e as frases vêm de `RC_QUOTES` (falas do filme, sem slug). Peças: `temas.css`, `layout.css`, `base.html` (SVG + opção no menu), `tema.js` (`BS_THEME_LABELS`), `carregamento.js` e o baseline de tokens de `tests/test_visual.py`.

**Temas de Natal (12/11/26).** Dois easter eggs para o fim de ano, logo depois da Diretiva Primária no seletor, pelas mesmas peças:
- **"Esta Casa É Minha"** (chave `kevin`, Esqueceram de Mim): tema **claro** (creme, vermelho `#c41e3a` no accent, verde-pinheiro na sidebar e no `--bs-accent-2`). Mountains of Christmas só nos títulos (nos números ela desenha o zero como "o"); números em Playfair Display com `lining-nums`. Loading: casa com janelas acesas e pisca-pisca no telhado (sprite 8 bits), frases em `KV_QUOTES`.
- **"Quemlândia"** (chave `grinch`, O Grinch): escuro verde, accent `#6fa82f` (o limão `#8cc63f` dava contraste 2,05 com texto branco; esse dá 2,87), vermelho de Papai Noel no `--bs-accent-2`, Chewy nos números. Loading: coração que cresce três tamanhos em degraus (sprite 8 bits), frases em `GR_QUOTES` (livro do Dr. Seuss e filme de 2000).
- Nos dois, neve no fundo do overlay (`#bs-loading-overlay::before`, `z-index:-1`, cor em `--bs-neve`), parada com `prefers-reduced-motion`.
- **Funil como árvore de Natal** (só no tema `kevin`, só CSS em `temas.css`): o "Funil de Conversão Geral" de `/funil` (`.funil-viz`) usa `column-reverse`, então vendas fica no alto e o topo do funil na base; o HTML não muda. Andares verdes com largura fixa por posição contada do fim (36/52/68/84/100%, funciona com e sem a etapa de pesquisa), bolas abaixo do texto, pisca-pisca no pé de cada andar, estrela (`::after`) e tronco com presentes (`::before`). Sem dados (`.no-data`), nada muda (`:has`).

**Loadings 8 bits dos temas de filme (12/11/26).** Os sete temas de filme trocaram os ícones vetoriais do loading por pixel art: Outatime (DeLorean voando, com rodas recolhidas, brilho azul, fogo no escape e linhas de velocidade), Predador (mira com a tríade de lasers), Amigão da Vizinhança (aranha descendo no fio), Aranhaverso (a mesma aranha com fantasmas rosa/ciano e tremor), Diretiva Primária (capacete com a varredura no visor), Esta Casa É Minha (casa com neve e pisca-pisca) e Quemlândia (coração crescendo três tamanhos). Os SVGs são **gerados** por `scripts/gerar_pixel_loading.py` (mapas de caracteres + paleta; um `<path>` por cor, `crispEdges`) em `frontend/templates/_loading_pixel.html`, incluído no overlay do `base.html` — não editar o partial à mão; `--check` diz se está desatualizado. A animação é CSS no bloco "Loadings 8 bits" de `layout.css`: quadros `<g class="fr frN">` alternados por opacidade com `steps(1)` (`--t`, `--i`, `--n`) e movimentos em unidades do grid. Com `prefers-reduced-motion`, fica parado no primeiro quadro. Os SVGs vetoriais antigos (relógio, mira, teia, visor, casa, coração) saíram.

**Faixas de pagamento como cartões (12/11/26).** Em "Forma de Pagamento", os marcadores de baixo (À vista, Parcelado em 12x, Outras parcelas, Entrada de boleto parcelado) viraram os mesmos cartões `.dbf-kpi` dos KPIs do topo — cantos arredondados, valor (vendas), variação e "ant." do lançamento anterior — em vez de só o rótulo com a variação em %.

**Matrículas — linha resumida (12/11/26).** Os chips por produto no bloco colorido viraram uma linha curta entre "matrículas / vs anterior" e o período: `Mentoria TJSP: 775 · Black Vitalícia: 37 UPSELL`. Os produtos do lançamento (principal + BLP/boleto, e as ofertas do TMB) somam numa linha só ("Mentoria <projeto>"); cada oferta avulsa de outro produto (`oferta:<codigo>`) vira uma linha com o nome curto e a etiqueta UPSELL. Função `_resumo_matriculas_produtos` em `frontend/services/debriefing.py` → `dbf.matriculas_produtos`.

## Scheduler: deploy não deixa mais rodada pendurada (2026-11-12)

Todo deploy reinicia o `etl/scheduler.py`, e isso causava dois problemas: (1) a rodada em andamento era morta no meio e a linha do `etl_runs` ficava `running` para sempre (havia linhas órfãs de dias); (2) o ciclo lento (Active Campaign, ~20 min, até 45 em captura pesada) disparava imediatamente a cada boot e era morto pelo deploy seguinte sem nunca terminar — em 05/11/26 os leads chegaram a ficar 5,7 h atrasados.

- **Boot:** `etl_runs.encerrar_orfas()` marca como `error` ("Interrompida: o scheduler reiniciou…") tudo que está `running`. No boot nenhuma rodada deste processo existe, então são de processo morto; se um container antigo ainda estiver terminando, o `finish_run` dele sobrescreve depois (UPDATE por id).
- **Ciclo lento no boot só se precisar:** `etl_runs.minutos_desde_ultimo_ok(("active_campaign",))` — se o último Active ok tem menos de 60 min, o ciclo lento não roda no boot e o cron do minuto :20 cobre; se tem mais (ou o banco está indisponível), roda na hora. O ciclo rápido (Meta/Google/GA4) continua rodando no boot (leva ~2 min). Só o Active decide: as outras fontes lentas acabam em segundos e fariam qualquer rodada recente parecer "em dia".
- Testes: `tests/test_etl_runs_boot.py` (SQLite em memória).

**Performance Diária por Plataforma — colunas zeradas somem (12/11/26).** Na página de Captação (`dashboard.html`, macro `daily_table`), a plataforma sem nenhum lead/conversão e nenhum gasto no período (Facebook, YouTube, GA Search, GA P-Max, GA Display) deixa de aparecer; Dia/Data e Geral ficam sempre. A tabela passou a `width:100%`, então as colunas que sobram dividem a largura toda. A lista de plataformas agora é dirigida por dados dentro da macro (uma linha por plataforma). A mesma tabela em `pre_qualificacao.html` mantém a macro antiga.

**Dia 1 hora a hora: 14h e 23h (12/11/26).** A tabela "Dia 1 — Vendas Hora a Hora" (`/comparativo`, e o "Vendas na 1ª Hora" do debriefing) pulava de 13h para 15h e terminava em 22h. `_DIA1_CHECKPOINTS` (`frontend/db_readers/_vendas_comum.py`) agora tem 16 pontos, de 8h30 a 23h, incluindo 14h e 23h. Só o rótulo "9h" é lido fora da tabela. Baseline de caracterização do `read_dia1_sales` regravado (14 → 16 checkpoints).

### Debriefing: Matrículas contam só alunos novos (12/11/26)
`total_matriculas` (e `prev_total_matriculas`) = `total_vendas` menos as vendas de oferta avulsa (upsell, `oferta:<codigo>`), pois upsell é venda para quem já é aluno. O cartão "Matrículas", o KPI do resumo e a variação vs anterior usam `total_matriculas`; "Total Vendas", receita, ROAS, ticket e saúde seguem com `total_vendas` (upsell incluído). Em `frontend/services/debriefing.py`.

### Debriefing: Vendas por Dia também conta só alunos novos (12/11/26)
`read_hotmart_details().timeline` ganhou `upsell` (vendas de oferta avulsa no dia). Na mescla da timeline do debriefing (`debriefing.py`), `vendas` = vendas − upsell (aluno novo); `faturamento` segue inteiro. O gráfico/tabela de vendas por dia e a quebra por período somam as matrículas (PES-NOV-26: 896), batendo com o cartão "Matrículas". `/hotmart` e demais páginas continuam contando venda.

### Insights: tudo em seções, barra de controles no topo (12/11/26)
`insights.html`: hero, saúde geral, cards por canal e ranking de criativos eram blocos soltos; como o `secoes.js` insere a barra (Recolher/Expandir/Seções/Buscar) antes da primeira `.section`, ela caía no meio da página e esses blocos não recolhiam nem reordenavam. Agora cada bloco é uma `.section` (Saúde Geral, Resumo por Canal, Alertas, Ranking de Criativos, Análise Automática, Oportunidades de Escala, Temperatura, Comercial) e só o hero fica acima da barra. Regra para páginas novas: conteúdo abaixo do cabeçalho vai sempre dentro de `.section`.

### Verba: seções na ordem das etapas (12/11/26)
`verba.html` agora segue o lançamento: Visão geral → Pré-Qualificação (resumo + curva por dia) → Captação (dias da semana, divisão por público por dia, curva, verba diária previsto×realizado) → Remarketing (Lembrete → Matrículas Abertas). Antes a curva de Captação vinha antes da de Pré-Quali e o resumo da Pré-Quali ficava separado da curva dela. `bloco_curva` passou a ser definido no topo (macro precisa existir antes do primeiro uso).

### Debriefing: chave nova no ctx precisa de fallback no template (13/11/26)
Chave nova no contexto do debriefing derruba as páginas que leem `debriefing_snapshot` gerado antes do deploy: lançamentos encerrados (ex.: BV-26) não são re-aquecidos e ficam com o snapshot velho. `total_matriculas`/`prev_total_matriculas` (12/11) causaram 500 em `/debriefing?launch_code=BV-26` por isso. Regra: todo campo novo lido no template usa `| default(<campo antigo>)`, ou o snapshot é refeito antes do deploy.

### ETL GA4: uma propriedade fora do ar não derruba as outras (13/11/26)
**Sintoma:** `etl_runs` do `ga4` em `error` a cada rodada desde 05:18 de 13/11 (timeout de 60 s e 429), `ga4_daily` sem nenhuma linha do dia. **Diagnóstico:** com `returnPropertyQuota`, a cota estava folgada (tokens/hora 39.9k de 40k); o `runReport` da propriedade `503652898` (LP Brabo Concursos) devolvia 502 após 60 s mesmo com a consulta mínima (só `date`) para 10–13/11, enquanto 05/11 e 20/10 respondiam em ~1 s. Depois o mesmo aconteceu com as outras (timeout/429): instabilidade do backend do GA4, não da consulta nem da cota. **Antes:** qualquer falha abortava o script e NENHUMA propriedade era gravada. **Agora (`etl/etl_ga4.py`):** cada propriedade é isolada (try/except); quem falha é registrada em `falhas` e pulada no 2º relatório (não repete as 3 tentativas de 60 s); o `DELETE` da janela vale só para as propriedades que responderam (`_delete_janela`), então a que falhou mantém o dado anterior em vez de ficar zerada; ao final grava o que deu e sai com código 1 listando as propriedades (aparece em `etl_runs`). Teste: `tests/test_ga4_delete_janela.py`.

### Debriefing: vendas pela regra do Painel Lançamento (13/11/26)
`sales.read_vendas_carrinho(code, ate=None)` (só o debriefing usa; `read_vendas` das outras páginas não mudou). **Vendas** = 1ª cobrança (descarta `quantidade_de_cobrancas > 1`) de compras **desde o 1º dia de live** (`carrinho_start_date`, a CPL1 de segunda; corrigido em 16/11/26 — a 1ª versão contava só a partir da abertura e dava 1.261 contra 1.297/1.302 do time) — a abertura: `abertura_oficial_carrinho` + nova coluna `launch_config.abertura_oficial_hora` (texto `HH:MM`; PES-SET-26 e PES-NOV-26 = 07:58). a abertura (quinta) só ancora a comparação hora a hora e o ponto do «ant.». Fora da contagem: e-mail `@aprovasim.com`/`+teste` e **upgrade** (qualquer `oferta:<codigo>` do config, ex. Black `izfne8k1`); a receita desses continua em `receita`/ROAS. **Ticket** = (receita − upgrade) ÷ vendas. Inclui TMB (instante = `data_efetivado`; sem `lancamento_id` cai no projeto) — era o boleto parcelado do PES-SET-26. **"ant."**: `_carrinho_par` (`debriefing_build.py`) corta o lançamento anterior no mesmo tempo decorrido desde a abertura (13/11 08h43 ↔ 18/09 08h43); o ponto é `min(agora, última venda carregada)` para não correr na frente da carga da Hotmart. Com o carrinho encerrado, compara o total fechado. Contexto novo (`carrinho_regra`, `carrinho_ref`, `upgrades_qtd`, `pre_abertura_qtd`) com `default()` no template (regra do snapshot). Matrículas = vendas do carrinho. Validação 13/11: 1.162 vendas às 08h43 (regra do time: 1.163) contra 1.140 do PES-SET-26 no mesmo ponto (+1,9%). Carga da Hotmart (`hotmart_clean_oficial`) é externa a este repo — atraso do boleto parcelado (8829061) e paradas de 12–13/11 seguem abertos com quem mantém a carga; o debriefing mostra aviso enquanto o carrinho está aberto.

## TikTok Ads entra no ETL — `tiktok_ads_daily` (2026-11-13)

Primeira fonte de dado do TikTok. App **Brabo-Analytics** aprovado no TikTok for Business (Marketing API v1.3, perfil de desenvolvedor como anunciante direto da Aprova Sim). O token é de longa duração: sai uma vez da troca do `auth_code` (redirect em `<painel>/tiktok/callback`, rota que **não existe** — o código é lido da barra de endereço) e só para de valer se a autorização for revogada. Conta nova = refazer a autorização marcando-a e atualizar `TIKTOK_ADVERTISER_IDS`.

- **Script:** `etl/etl_tiktok_ads.py --since/--until [--launch-code] [--dry-run]`. Fonte `tiktok_ads` do `run_all.py`, no ciclo **rápido** do scheduler (é gasto). Sem `TIKTOK_ACCESS_TOKEN`/`TIKTOK_ADVERTISER_IDS` no ambiente, avisa no log e sai com 0 — não dispara alerta a cada ciclo num servidor ainda sem as variáveis.
- **Chamada:** `/report/integrated/get/` (`AUCTION_AD`, dimensões `ad_id` + `stat_time_day`), fatiada em janelas de 30 dias (limite da API com quebra diária), paginada em 1.000. O objetivo da campanha vem de `/campaign/get/`. Fuso = o da conta (as 4 são UTC-3). Token vai no header `Access-Token`, nunca na URL. A API responde HTTP 200 com erro em `code` — `api_get` converte em exceção.
- **Tabela:** `tiktok_ads_daily` (analytics), uma linha por anúncio-dia, só com impressão ou gasto (a API devolve linha zerada para anúncio ativo sem entrega). `conversions` = evento de otimização (lead em `LEAD_GENERATION`); `results` = resultado do objetivo (view de 6s em `VIDEO_VIEWS`). Mesma escrita do Meta: DELETE da janela + INSERT na mesma transação e nome de campanha congelado. Classificação: `campanha_historico.preparar(plataforma="tiktok")` → `src/nomenclatura.categorizar_campanha_tiktok` — colchetes como no Meta (`[TK][captação][quente]`) e, sem colchete, substring. Sem o fallback as campanhas antigas, em texto livre ("[CADASTRO ESCREVENTE] Captação Quente [PES-JAN-26]"), caíam todas em "Outros" e sumiam da Captação. O DELETE é restrito às contas lidas: conta tirada do `.env` não perde o histórico.
- **`lancamento_codigo`:** `resolve_launch_code`, igual às outras plataformas. Distribuição com tag `[distribuição]` vira `DISTRIBUICAO-<EXPERT>`; Brabo Editora e a `[VV] Distribuição de Conteúdo Frio - 16.05.2025` (sem a tag) ficam NULL, como no Meta.
- **Carga inicial (13/11/26):** mai/25 → 13/11/26, 2.788 linhas, R$ 91,6 mil. Lançamentos com TikTok: PES-JUN-25 (R$ 3,1 mil), PES-AGO-25 (R$ 11,9 mil), PES-JAN-26 (R$ 7,1 mil); o resto é distribuição (Ivan R$ 45,7 mil, Felipe R$ 4,0 mil, Mateus R$ 3,7 mil) e Brabo Editora.
- **Leitura no painel** (`frontend/db_readers/ads_tiktok.py::read_tiktok` → `TikTokSummary`, chaves iguais às do `MetaSummary`: `por_etapa`, `por_temperatura_captacao/_prequali`, `por_conta`, `captacao_por_ad`, `preq_por_ad`). Entra em `_fetch_all_data` como `d["tiktok"]` (cache `tiktok::<ini>::<fim>`, recomputado pelo aviso do ETL via `LEITORES_POR_FONTE["tiktok_ads"]`). `leads` do TikTok = `conversions`. Onde aparece:
  - `/captacao` e `/pre-qualificacao`: soma no investimento, nos leads, CPM e viu 25/50%; linha TikTok em "% de leads por campanha". ThruView **não** soma (TikTok não tem ThruPlay). Desde 29/12/26 o TikTok também entra em "Performance Diária por Plataforma" (colunas `tk_leads`/`tk_gasto`/`tk_cpl` de `read_daily_breakdown`, mesmo filtro por nome de campanha; o total do dia soma o TikTok, e com ele o "Dia a Dia" do debriefing) e em "Campanhas por Plataforma e Tipo" (bloco TikTok em `read_captacao_por_tipo`). Também em /captacao: linha TikTok em "Distribuição — Captação" (Views = views de 6s; % viram 50% sobre os plays), tabela TikTok em "Retenção e engajamento" (alcance, frequência, hook 2s, hold 6s, tempo médio ponderado pelos plays, 25/50/100% sobre os plays, curtidas, comentários, compartilhamentos, seguidores; campos novos de `_somar`/`_derivadas`), "Destaques de Criativos" do TikTok (`captacao_por_ad`, melhor/pior CPL só com 10+ leads, como no Meta) e, na "Verba Diária — Previsto × Realizado" (`publico_por_dia`, também em /verba), o gasto do TikTok entra pelo público de plataforma `tiktok` do wizard ou, sem ele, num público extra "TikTok" sem previsto (`combinar_previsto_realizado` mantém os públicos que só existem no realizado).
  - "KPIs x anterior" (`kpis_captacao_periodo_comparavel`): TikTok no investimento e nos leads do anterior (`leads_tiktok`).
  - `/verba`: `get_etapa`/`bucket_realizado`/`buckets_previsto_x_realizado` recebem `tiktok=`; bucket do wizard com plataforma `tiktok` passa a ter realizado.
  - Debriefing: investimento total (atual e anterior), fonte TikTok em "Leads por fonte", TikTok nas etapas e na pré-quali (`prequali_invest.tiktok`), top anúncios da pré-quali. `SNAPSHOT_VERSION` 21 → 22 e manifesto regravado.
  - `/comparativo`: `inv_tiktok_*` (janela da Captação) entra em `inv_a/inv_b` e `inv_tiktok_total_*` no total do card "O Paradoxo". Históricos de `core.py` (`read_comparativo_historico`, `read_historico_grande`) somam o TikTok no investimento.
  - `/distribuicao/<perfil>`: TikTok no investimento, card "Views de 6s (TikTok)" + seguidores ganhos, viu 50%/100%, e tabela "Criativos TikTok" (hook = 2s ÷ impressão, hold = 6s ÷ 2s). Cartões de `/lancamentos` (`read_distribuicao_cards`) somam o gasto do TikTok.
- **Fica de fora:** thumbnails/texto dos criativos do TikTok, o vigia do ETL (`vigia_etl.LIMITES_H`) e a atribuição de venda por ADxxx (as UTMs do TikTok ainda não são conferidas). Cor da plataforma: `--tiktok-color` (#FE2C55) e `.plat-tiktok`/`.td-tiktok`.

### Debriefing: "Compradores pelo Dia que Entraram no Grupo" lê leads_grupos_eventos (16/11/26)
**Sintoma:** a seção vinha vazia no PES-NOV-26. **Causa:** `read_compradores_por_dia_grupo` só olhava as tabelas por lançamento (`<COD>_API`/`_VIP`), que não existem desde 22/10/26 — `read_whatsapp_groups` já tinha o fallback para `leads_grupos_eventos`, esta função não. **Correção:** sem tabela, `_primeira_entrada_por_eventos` pega a primeira entrada (`ent_sai = 'Entrou'`, data de Brasília) de cada telefone comprador, com o mesmo `CODIGOS_EVENTOS` (PES-NOV-26 → `[PES-PPE-26]`). PES-SET-26 (tabela antiga) não mudou: 1.425. PES-NOV-26: 1.220 (165 pré-quali, 971 captação, 84 fora das janelas, 76 sem telefone/entrada). 22/10 é a carga inicial da automação — 142 compradores caem nesse dia por isso; o rodapé da seção avisa.

**Atualização 16/11/26 (regra de todos os lançamentos):** vendas contam desde o 1º dia de live; só a comparação hora a hora (Vendas na 1ª Hora) usa a quinta de abertura. PES-NOV-26: 1.297 (1.299 de 1ª cobrança nos 2 produtos − 2 de teste/equipe); o time falava em 1.302 — 5 a mais, sendo 2 deles os de teste/equipe se a fonte deles não os exclui.

**ROAS do «ant.» no mesmo ponto (16/11/26):** o card de ROAS do debriefing comparava o ROAS parcial do lançamento em andamento com o ROAS FECHADO do anterior (PES-NOV-26 2,85x contra 3,40x do PES-SET-26, −16,3%). Com o carrinho aberto, `prev_roas` = receita do anterior até o mesmo ponto ÷ investimento do anterior (o gasto depois do ponto é ~R$ 1 mil de R$ 718 mil); o card rotula «no mesmo ponto». Resultado: 2,85x contra 2,87x (−0,7%). `prev_roas_bruto` segue com o total fechado do anterior.

### Receita: lançamento × upsell nos cards, e /resumo alinhado às matrículas (16/11/26)
Card «Receita Líquida» do debriefing e do `/resumo` mostram a quebra «Lançamento R$ X · Upsell Black R$ Y» (`receita_upsell` = `receita_upgrade` de `read_vendas_carrinho`); o total continua com o upsell, como no ROAS. O `/resumo` contava venda bruta (1.343 no PES-NOV-26, com os 45 upgrades da Black) e ticket R$ 1.545; agora `montar_resumo` usa `read_vendas_carrinho`: **Qtd. de Vendas (matrículas) 1.298**, ticket R$ 1.581 (sem upsell), «Vendas por Dia» sem o upsell (usa `upsell` da timeline do Hotmart) e a barra da Black rotulada «(upsell)». Sem a regra nova (config sem abertura) a página cai no cálculo antigo. Pendente: o gráfico «Modelo de Pagamento» ainda soma os 1.343 (inclui o upsell).

### Aquecimento do debriefing: `perfil_pesquisa` estourava o statement_timeout (16/11/26)
**Alerta (Slack, 09h43):** «Aquecimento do debriefing falhou — PES-NOV-26 · perfil_pesquisa · QueryCanceled». **Causa:** `read_perfil_por_anuncio` cruza ~16,5 mil e-mails da pesquisa com `lead_utm_lancamento` (`email = ANY(:emails)`) e agrega leads por anúncio; sozinha leva ~0,5 s + ~7 s de leitura do sistema novo, mas logo depois de um deploy (09h40) todos os lançamentos ativos aquecem juntos e a consulta passou dos 30 s do pool. O comentário da função falava num timeout maior que não existia mais no código. **Correção:** as duas consultas de `lead_utm_lancamento` rodam numa transação com `SET LOCAL statement_timeout = 120000` (volta ao padrão no fim da transação). Saída idêntica (5 anúncios, 16.503 cruzados). O snapshot anterior foi mantido durante a falha, então a página nunca ficou sem número.

### Debriefing: bloco «Qualidade dos Leads — Score pela Pesquisa» (16/11/26)
**O que é:** tabela de faixas A/B/C com leads, % dos leads, compradores, taxa de compra e % dos compradores. **Modelo:** regressão logística treinada em 18 lançamentos fechados (PES/PI/PBB) com 8 perguntas-padrão da pesquisa (idade, gênero, estado, filhos, com quem mora, escolaridade, situação, nível), gerada por `scripts/lead_score_treino.py --exportar` em `config/lead_score_modelo.json` (só coeficientes, sem dado pessoal). Os dados de treino vêm de `scripts/lead_score_dataset.py`, que também recupera as respostas do Typeform antigo — chaves eram ids de campo sem título — casando o conjunto de respostas de cada campo com o vocabulário das perguntas dos lançamentos que mantêm o título. **Aplicação:** `frontend/services/lead_score.py` (`obter`, cache de 30 min) pontua só quem respondeu a pesquisa do sistema novo; faixa A = metade de cima dos respondentes DO lançamento, B = metade de baixo, C = não respondeu (corte relativo porque o modelo não separa por produto). Carrega como seção lazy (`/debriefing/secao/lead_score`) e entra no snapshot (`f_lead_score`, falha vira `falhas` sem derrubar o resto). Lançamento com Typeform antigo não tem o bloco. **Validação (deixa um lançamento de fora):** AUC médio 0,632 (só «respondeu» = 0,626; entre respondentes 0,609). PES-NOV-26 (carrinho aberto): A 3,08% · B 1,83% · C 0,63% de compra; PES-SET-26 fechado: A 4,77% · B 2,83% · C 1,09%. **Limite:** 79% dos leads não respondem e concentram ~49% dos compradores. **Retreino:** rodar os dois scripts quando houver lançamento novo fechado (documentado no cabeçalho de cada um).

**Score por anúncio (17/11/26):** o bloco «Qualidade dos Leads» ganhou a tabela «Por anúncio» (top 15 por gasto, anúncios com 200+ leads): gasto (Meta + Google, `gasto_por_anuncio`), leads, CPL, respondentes, leads A, **% A entre respondentes** (qualidade sem depender da taxa de resposta), **custo por lead A**, compradores e CPA. O anúncio do lead é o ADxxx do `utm_term`/`utm_content` em `lead_utm_lancamento`; o CPL é gasto ÷ leads com UTM, então anúncio com pouco lead rastreado (Google sem UTM no anúncio — ex.: AD135/AD136 no PES-NOV-26, ~200 leads para R$ 22–27 mil) aparece com CPL alto. Compradores por anúncio vêm do cadastro do lead, não da atribuição por última origem do debriefing — os números podem divergir. O cache de 30 min passou a guardar também a lista de anúncios.

**Preocupações como variável (17/11/26):** o modelo passou a usar também a pergunta de múltipla escolha «Selecione as 3 opções que mais preocupam você…» — cada uma das 11 opções é uma variável 0/1 (`OPCOES_PREOCUP` em `scripts/lead_score_treino.py`, gravada no JSON em `multi.preocup`; coeficientes depois das perguntas de escolha única). O campo é recuperado no Typeform antigo pelo texto das respostas (`_campo_preocup` em `lead_score_dataset.py`, cobertura 100%) e no sistema novo pelo título (`_PAD_PREOCUP` em `lead_score.py`). Treinado em 18 lançamentos: AUC médio entre respondentes 0,626 (era 0,609 sem as preocupações), AUC geral 0,634 (era 0,632). PES-NOV-26: A 3,19% · B 2,07% · C 0,68%; PES-SET-26: A 4,90% · B 2,70% · C 1,09%. Maior efeito no PBB e no PI; quase nulo no PES. Pesos mais fortes: «não tenho dinheiro para investir» −0,34 (menos compra), «estou há muito tempo sem estudar» +0,26. Modelo anterior (sem as preocupações) guardado fora do repositório. O treino precisa de float32 (1,9 milhão de linhas × 71 colunas estoura a memória em float64).

**Score por lead com origem — `/leads/score.csv` (18/11/26):** segundo score, **à parte** do bloco do debriefing, em planilha (CSV com `;` e BOM, uma linha por lead, do maior para o menor). Na `/leads` (topo, «Score dos leads — estamos no caminho certo?») o resumo carrega por fetch (`/leads/score/resumo`, `resumo_painel`): **escada de compra por decil** da nota com origem e por faixa da pesquisa, e um **veredito** conforme as vendas entram — compara a taxa dos decis 8–10 com a dos decis 1–3 (nos 11 lançamentos fechados de 2026 a razão foi de 1,0 a 5,4, mediana ~2): «no caminho» a partir de 1,7×, «abaixo do esperado» de 1,3 a 1,7, «fora do esperado» abaixo de 1,3; com menos de 100 compradores diz que ainda é cedo (e com zero, que ainda não há vendas). Atualiza junto com o cache de 30 min. Abaixo, dois botões: a planilha completa e a variante «decis 8–10 que ainda não compraram» (`?decil_min=8&comprou=nao`). Colunas: e-mail, respondeu, faixa e nota **só pela pesquisa** (o mesmo do bloco), canal, temperatura, etapa, nota e decil **com origem** (10 = melhor) e se comprou. **Por que à parte:** o canal entra no score, então ele serve para priorizar o lead, não para julgar anúncio (o Google ganharia nota só por ser Google, repetindo o que o CPA por anúncio já mostra); o bloco do debriefing continua só com a pesquisa. **Modelo:** `config/lead_score_modelo_origem.json`, gerado por `scripts/lead_score_treino_origem.py --exportar` (regressão logística nos 11 lançamentos fechados de 2026: respostas + 11 preocupações + canal/temperatura/etapa; **pontua também quem não respondeu**). A derivação do UTM (`derivar_origem`: canal google/meta/outro/vazio, `[quente]`/`[frio]` e etapa lidos do nome da campanha) é única e vive em `frontend/services/lead_score.py`, usada no treino e na planilha. **Controle do tipo de linha:** as linhas de `lead_utm_lancamento` criadas por carga concentram os compradores (ver «Histórico de UTM por lançamento»), então o treino leva uma coluna `carga` que vale 0 ao pontuar. **Validação** (um lançamento de fora por vez, AUC dentro de cada tipo de linha): +0,036 com a origem, melhora em 10 de 11; entre quem não respondeu 0,500 → 0,565; no PES-NOV-26 (aberto), quem não respondeu e está na metade de cima da nota compra 0,91% contra 0,52% da metade de baixo (PES-SET-26: 1,80% × 0,88%). A nota ordena, **não é probabilidade calibrada** (só uma fração dos não compradores entra no treino; o intercepto é corrigido). Leva 15–30 s na primeira chamada (até ~300 mil leads no PI) e fica em cache por 30 min. Acesso: mesma faixa da `/leads` (`_DTLD`, tem e-mail). Retreino: `lead_score_dataset.py` → `lead_score_treino_origem.py --exportar`; a temperatura só existe nas campanhas de mai/26 em diante.

**Score por criativo — `/criativos/score` (25/11/26):** coluna «Score» (0–100) no Ranking Geral da `/criativos`, preenchida por fetch (`/criativos/score?launch_code=`, JSON, esqueleto até chegar; em falha de rede mostra «—» com «Não foi possível calcular agora»). **Régua:** nota = `round(50 − 50 · ln(custo_a / mediana) / ln(1,5²))`, limitada a 0–100, onde `custo_a` é o custo por lead A do AD: 50 na mediana, 25 em 1,5× a mediana, 75 em mediana ÷ 1,5; abaixo de 25 vermelho, acima de 75 verde. **Mínimo:** só tem nota o AD com pelo menos 30 leads A (`MIN_LEADS_A`); abaixo disso, ou sem lead A, ou sem gasto, a célula mostra «—» com o motivo no tooltip. **Mediana:** do custo por lead A entre os ADs com 30+ leads A e gasto maior que zero; sem nenhum AD nessa condição (começo da captação) a mediana é nula e todas as notas ficam «—». **Lead A** é a mesma faixa A de `lead_score.calcular_leads` (respondeu a pesquisa, está na base de leads do lançamento e ficou acima da mediana da probabilidade desses respondentes), contado por ADxxx do primeiro UTM que traz código de anúncio (`utm_term`, com `utm_content` de reserva). **Desde 26/11/26 a conta é feita só sobre quem respondeu** (`score_criativos._contagem_leads_a_sem_cache`: modelo da pesquisa + `_respostas_df` + uma consulta em `lead_utm_lancamento` restrita aos e-mails dos respondentes; desde a otimização de 26/11/26 a mesma contagem serve o score por conjunto), sem montar a base inteira de leads: mesmas contagens que a versão anterior (PES-NOV-26: 63 ADs, AD393 = 1.768, AD210 = 604), cache frio de 82 s → 16 s no PES-NOV-26 e 26 s no PI-NOV-26 (44 mil respondentes), e o cache guarda só o dicionário AD → nº de leads A. **Por que a faixa A da pesquisa e não o score com origem:** o score com origem já pontua canal e tipo de campanha, então o Google ganharia nota só por ser Google, repetindo o que o CPA por anúncio já mostra; a faixa A é só a qualidade das respostas e funciona durante a captação, antes de qualquer venda. Lançamento sem respostas pontuáveis da pesquisa (ainda sem respostas, sem modelo, sem leads ou Typeform antigo) devolve `pontuavel: false` e a coluna inteira fica «—» com o motivo, sem erro; lançamento da Black (códigos `AD-XX##`, `uses_legacy_ad_codes`) devolve `pontuavel: false, motivo: codigo_legado`, e erro de leitura de Meta Ads ou Google Ads (`_errors` do `_fetch_all_data`; erro de outra fonte, como TikTok, Hotmart ou e-mail, não afeta o gasto e é ignorado) vira HTTP 500, que a coluna mostra como «Não foi possível calcular agora». Cache de 30 min no lançamento ativo e 6 h no encerrado (chave `score_leads_a_contagem`, compartilhada com o score por conjunto); a rota não chama o score por lead da `/leads` (`obter_leads`), então não toca no cache dela. Acesso: `_MEDIA`, a mesma faixa da `/criativos`; o JSON não traz e-mail.

**Score por conjunto — `/criativos/score-conjuntos` (26/11/26):** a mesma régua do Score por criativo (`score_criativos.notas_por_anuncio`, 30 leads A no mínimo, 50 na mediana) levada a cinco níveis, cada um com a própria mediana: conjunto (Facebook/Meta) / grupo (Google), chave `meta:<adset_id>` / `google:<ad_group_id>`; anúncio dentro do conjunto (par `<conjunto>|ADxxx`, comparado com a mediana de **todos os pares do lançamento**, porque a comparação dentro do mesmo conjunto não teve dado no teste de 26/11/26); público da `/publicos` (`<plataforma>:<publico_id>`, soma dos conjuntos que o **incluem** em `publicos_uso`, cada conjunto uma vez); segmento da `/google-audiences` (`audience_name` cru, soma dos grupos que o usam em `google_ads_audiences_daily`, ligados por campanha + nome do grupo: casou 100% do gasto em 26/11/26); e conjunto Meta por nome (`adset_name` cru, para a `/meta-audiences`, que agrupa por nome). **Serviço:** `frontend/services/score_conjuntos.py` — `_utms_dos_respondentes` (mesmos respondentes e mesmo corte de lead A do Score por criativo, um UTM por e-mail na mesma ordem de `_ad_dos_respondentes`), `_gasto_captacao` (`meta_ads_daily`/`google_ads_daily`, só campanhas com `etapa_da_campanha == "captacao"`; par só nas linhas com `_extract_ad_code(ad_name)`), `_publicos_dos_grupos`, `_segmentos_google`, a conta pura `montar_score`/`somar_unidades`, e o cache `score_conjuntos(code)` de 30 min (chave `score_conjuntos`). O lead é ligado ao conjunto pelo `casador_de_grupos` de `vendas_por_grupo.py` (o mesmo das vendas da `/publicos`: campanha + nome, campanha + número, só o nome). **Só lead A de conjunto de captação entra na conta:** um público usado por conjunto de pré-quali e de captação não ganha os leads A da pré-quali (antes da correção, 181 leads A do PES-NOV-26 vazavam e dois públicos apareciam com 100). `cobertura_leads_a` = leads A ligados a um conjunto de captação ÷ leads A de Meta/Google (97,5% no PES-NOV-26). Medido em 26/11/26 com cache frio: PES-NOV-26 12 s (41 conjuntos com nota), PI-NOV-26 19 s (70). **Rota:** JSON com as mesmas saídas da `/criativos/score` (`pontuavel: false` sem lançamento/pesquisa, `codigo_legado` na Black, 500 em exceção); acesso `_MEDIA`. **Telas:** `frontend/static/js/score.js` (`window.BraboScore`: `pintar`, `buscar`, `preencher`, `preencherNeutro`, textos dos motivos) pinta cada `td[data-score-chave]`; as classes `.cs-*` saíram do `<style>` da `/criativos` para `css/componentes.css`. Seção nova «Score por conjunto/grupo» na `/criativos` (do pior para o melhor, cada conjunto abre com os seus anúncios); coluna Score nos conjuntos e públicos da `/publicos` (conjunto de pré-quali mostra «Pré-quali: a régua é o custo por view (PQ-1)», outra etapa «Fora da captação»), na `/meta-audiences`, na `/google-audiences` e nas tabelas de anúncio de `/meta` e `/google` (estas leem a `/criativos/score`). O script de cada página só existe quando a tabela com células de Score é renderizada. **Carga no banco (26/11/26):** a pesquisa e a `lead_utm_lancamento` são lidas uma vez só por lançamento — `score_criativos.contagem_leads_a` (cache `score_leads_a_contagem`, só contagens: por ADxxx, por conjunto, por par e o total de leads A de Meta/Google) alimenta a coluna do Ranking Geral e o score por conjunto, que antes liam cada um por conta própria ao abrir a `/criativos`; o score por conjunto soma só o gasto, os públicos e os segmentos (+0,6 s). Medido: PES-NOV-26 8,7 s + 0,6 s, PI-NOV-26 22,5 s + 0,6 s, com os mesmos resultados. As duas rotas usam o TTL da atribuição no lançamento encerrado (`ttl_do_lancamento`: 6 h depois de 3 dias do fim, 30 min no ativo). Como o cache devolve o valor antigo e recalcula em segundo plano, o score por conjunto pode usar a contagem de um ciclo antes por até um TTL.

**Score por plataforma (09/12/26):** todas as notas do score de lead A (coluna do Ranking Geral, seção por conjunto, `/publicos`, audiências, `/meta` e `/google`) passaram a comparar cada plataforma só com ela mesma: Facebook (Meta) com Facebook, Google com Google (`score_criativos.notas_por_plataforma`; a plataforma do anúncio é onde ele mais gastou na captação, `plataforma_por_anuncio`; a do conjunto, par e público vem do prefixo da chave; segmento é sempre Google e nome de conjunto, Meta). As medianas no JSON viraram `{"meta": …, "google": …}` e cada item traz `plataforma` e `mediana`. **Por quê:** o lead A do Google compra 2,2–2,4× mais que o da Meta (PI-NOV-26 e PES-NOV-26) e a pesquisa não mede isso; na mediana única o Google, com CPL 3× maior, caía em bloco no vermelho — 24 de 25 grupos no PI-NOV-26, com CPA final igual ao da Meta (R$ 579 × R$ 580). Com a régua por plataforma a ordenação contra o CPA final melhorou no PI (conjunto 9 → 15, anúncio 16 → 23) e ficou igual ou melhor no PES. Custo: a nota não diz mais se o Google inteiro está mais caro que o Facebook — isso fica com o CPA. Corrigir por uma taxa histórica de compra por plataforma não funcionou (a diferença muda por lançamento), e o CPA do anúncio no lançamento anterior também não melhorou a previsão (diário do PI-NOV-26, `9-GERAL`, 09/12/26).

## Página /boas-vindas — compras × automação de boas-vindas no dia de abertura do carrinho (2026-11-16)

**O que é:** no dia de abertura do carrinho de um lançamento da Mentoria Vitalícia (PES, PI, PBB), a página compara quem comprou com quem entrou na automação 319 "Email Boas Vindas EDM" do Active Campaign, a cada 5 min. Mostra quatro números (compraram, entraram, na fila, alunos novos fora da automação), um aviso verde, amarelo ou vermelho, a curva acumulada, a tabela de leituras, a divisão por produto, a lista de e-mails de quem ficou de fora e a lista de **todos os compradores do dia**, com e-mail, hora, produto, situação (fora da automação, a caminho, entrou e a que horas, já era aluno), filtro por situação, busca por e-mail e download em CSV (`/boas-vindas/compradores.csv?launch_code=…&situacao=…`, `;` + BOM pro Excel). A lista foi pedida para quem acompanha os alunos no dia de abertura. **Abertura do e-mail:** cada comprador mostra se abriu algum e-mail de boas-vindas desde o dia da abertura (as campanhas da automação, descobertas sozinhas por `automations/319/campaigns`: 3980 TJ-SP, 4039 INSS, 4041 BB e cópias). Vem da API v1 `campaign_report_open_list`, a única que lista quem abriu uma campanha de uma vez (100 por página, da mais recente pra mais antiga; a leitura para ao passar do dia). Há filtro e CSV `situacao=nao_abriu` (entrou e não abriu). No PES-NOV-26: 701 de 949 abriram (74%). Limite: a abertura é medida por pixel, então o Apple Mail pode marcar como aberto sozinho e quem bloqueia imagem aparece como não aberto. Se a leitura das aberturas falhar, a página segue sem a coluna. É uma página por lançamento, no menu do lançamento (grupo Leads & Audiências, ao lado de Campanhas (E-mails)): `/boas-vindas?launch_code=PES-NOV-26`. Antes da abertura mostra a data em que começa; depois, o retrato daquele dia. Lançamento que não usa a automação (BV-26) fica com o item desabilitado. Dois cursos abrindo no mesmo dia têm cada um o seu cálculo.

**Desde 18/11/26: da abertura ao fim do carrinho.** A Talita procurou na página uma aluna que fez o pedido em 12/11 08:07 no parcelamento Hotmart e só teve a aprovação em 13/11 03:19, e ela não aparecia (a página só olhava o dia de abertura, pela hora da aprovação). No PES-NOV-26 eram 213 pedidos assim. Agora a janela vai de `abertura_oficial_carrinho` até `launch_config.carrinho_end_date` (sem fim cadastrado, vale só o dia de abertura), e entra quem fez o pedido **ou** teve a aprovação dentro dela (`hora_da_compra`); a hora que conta é a da aprovação, porque é quando a tag chega no Active, e a linha mostra também "pedido em" quando ele foi bem antes. Os números do topo, a lista e o CSV passam a ser do carrinho inteiro; entra uma tabela **Por dia do carrinho**; a curva e as leituras de 5 em 5 min mostram **hoje** com o carrinho aberto e o **dia da abertura** depois que ele fecha. O laço calcula todo lançamento com carrinho aberto (`abertas_em`), e a página recarrega sozinha durante o carrinho inteiro. Para não reler a automação toda a cada 5 min (ela é dos três cursos e a janela tem ~2 semanas), as entradas ficam em cache por processo e cada leitura só relê os últimos 40 min antes da anterior (`_ENTRADAS`); no PES-NOV-26 a leitura caiu de ~18 s pra ~7 s. Conta como "na automação" qualquer entrada desde a véspera da abertura, mesmo anterior à compra que ficou no banco: duas compradoras de 13/11 tinham entrado e aberto o e-mail em 12/11. PES-NOV-26 em 18/11 16h: 1.722 compraram, 1.429 na automação, 293 já eram alunos, 0 fora, 262 pediram antes e pagaram depois.

**Origem:** monitor feito ao vivo no carrinho do PES-NOV-26 (12/11/26). Alunos reclamaram de não receber o e-mail, e o monitor achou 61 alunos novos fora da automação. A causa: a integração de fora do Active, que coloca `EDM_LEAD`, `EDM_COMPROU` e `[MENT] [VIT] <curso>` alguns segundos depois das tags da Hotmart (`[MEN] [VIT] <curso>`), pulou a `[MENT]`. Pulou no pico das 08h, de vez em quando com movimento baixo, e sempre em quem já era `EDM_LEAD` de antes. Colocar a `[MENT]` à mão fez os 61 entrarem na hora. A integração em si não foi corrigida aqui.

**Regras (no docstring de `frontend/services/monitor_boas_vindas.py`):**
- o gatilho da automação é `tagadd` de `[MENT] [VIT] TJSP/INSS/BBSA` (e, desde 18/11/26, `[ALUNOS] [RETA FINAL] [11-26]`). Está marcado "roda uma vez", mas na prática o contato entra de novo numa compra nova (visto em 18/11: um contato entrou em 16/09, 14/10 e 18/11). A automação é a mesma para os três cursos, então entradas e fila contam só os compradores do lançamento;
- o e-mail que sai depende de um if/else que testa as tags nesta ordem: TJ-SP (bloco 2472, campanha 3980) → INSS (2493, 4696) → BB (2494, 4041) → BB Método (2584, 4147) → Reta Final (3058, 4758). Quem já tem a tag de outra mentoria cai no primeiro ramo que bate: em 18/11 uma compra de teste da Mentoria INSS, num contato com `[MENT] [VIT] [TJSP]` antiga, recebeu o e-mail do TJ-SP. A página não confere qual e-mail saiu, só se entrou;
- quem tem compra aprovada (Hotmart ou TMB) antes do dia já é aluno e não recebe boas-vindas, e isso está certo. Ter só a tag `EDM_LEAD` não faz de ninguém aluno;
- compra com menos de 15 min (`tolerancia_min`) conta como "a caminho";
- `contactAutomations` da API do Active não vem em ordem cronológica, então sempre se pede `orders[adddate]=DESC`.

**Peças:** `config/monitor_boas_vindas.yaml` (automação, tolerância, intervalo, tag e padrão da TMB por prefixo); `frontend/services/monitor_boas_vindas.py` (leitura do Active por GET e das vendas no banco operacional por SELECT, cálculo, cache de 4,5 min e laço de fundo); `frontend/routes/boas_vindas.py` + `templates/boas_vindas.html`; item "Boas-vindas (carrinho)" em `_build_funis_nav_groups` (some pro papel tráfego, como o resto do grupo); permissão `_DTLD` (lista e-mail de comprador). O dia de abertura vem de `launch_config.abertura_oficial_carrinho` (ou `carrinho_start_date`) e os produtos de `hotmart_produto_ids` (só os ids numéricos).

**Quando roda:** o laço (`agendar()` no startup, `MONITOR_BOAS_VINDAS=false` desliga) confere a data a cada 5 min e só lê o Active e as vendas com o carrinho aberto (da abertura ao fim, desde 18/11/26; antes, só no dia de abertura). Cada leitura faz de 2 a 15 GETs no Active (paginação da automação e e-mails novos, com cache de e-mail por processo) e 2 ou 3 SELECTs pequenos. A página aberta recarrega sozinha a cada 5 min nesse dia. **Limite:** a foto da fila a cada leitura fica em memória, e um redeploy no meio do dia perde os pontos anteriores dela. As curvas de compra e entrada são refeitas pelos horários e não se perdem. Testes: `tests/test_monitor_boas_vindas.py`.

**Índice `idx_lead_utm_lancamento_lanc_contact` (18/11/26).** O aquecimento do debriefing falhava com `QueryCanceled` (statement_timeout de 30 s) em `leads_x_whatsapp`, `cadastrados_lancamentos_anteriores` e `perfil_pesquisa` de lançamentos antigos: `COUNT(DISTINCT contact_id)` em `lead_utm_lancamento` (2,27 milhões de linhas) levava 10,4 s a sós e passava de 30 s com o banco ocupado. Criado `(lancamento_codigo, contact_id)` com `CREATE INDEX CONCURRENTLY` (88 MB, direto no banco; também em `etl/schema.sql`): a contagem do PI-ABR-26 caiu para 2,7 s. O `idx_lead_utm_lancamento_lanc` ficou (é prefixo do novo, 19 MB; pode sair depois).

**Vigia do ETL: "histórico de UTM parado" só com cadastro sem histórico (19/11/26).** O alerta "o Active Campaign carregou às X, mas o histórico de UTM não é gravado desde Y" disparava quando o histórico ficava >3 h atrás do AC. Desde 08/10/26 o histórico é gravado por trigger na `leads`, que só age com contato novo ou UTM trocada — então madrugada ou captação encerrada (PI-NOV-26, 19/11) deixam o histórico parado sem falha: em 19/11 o ETL estava ok, o trigger ativo e todo cadastro novo tinha linha (último lead 00:25, última escrita 01:21). Agora `vigia_etl.avaliar` recebe `leads_sem_historico` (cadastros com UTM de lançamento criados depois da última escrita e sem linha dele, medido em `_ler_estado_banco`): 0 não alerta; >0 alerta e informa quantos; não medido mantém a regra antiga. O texto do alerta passa a trazer a contagem.

**Snapshot do debriefing com o carrinho aberto recalcula as vendas (19/11/26).** Na abertura do PI-NOV-26 (08h) entraram 316 vendas em minutos. O cache de vendas (5 min com o carrinho aberto) é stale-while-revalidate: com a entrada vencida devolve o valor antigo e recalcula em segundo plano, e o snapshot das 08:04 foi montado nessa janela — Receita Líquida R$ 1.726 e ROAS 0,00x com 349 vendas reais (ao vivo: R$ 488 mil, 0,45x). `debriefing_build.refresh_debriefing_snapshot` agora, se `carrinho_aberto(code)`, monta dentro de `force_refresh_start(readers=LEITORES_VENDAS, codes={code})` (o mesmo mecanismo do aquecimento pós-ETL): os leitores de venda daquele lançamento recomputam na hora, o resto segue no cache, e o contexto é desfeito no fim. Navegação normal das páginas continua no cache de 5 min. Teste: `tests/test_snapshot_vendas_frescas.py`.

**/comparativo no mesmo ponto do carrinho (19/11/26).** Com o carrinho do lançamento atual aberto, `read_comparativo` corta o anterior no mesmo tempo decorrido desde a abertura (19/11 08h38 ↔ 13/08 08h38), pela regra do debriefing (1ª cobrança; upgrade fora da contagem): vendas, faturamento, ticket e ROAS dos dois lados passam a ser "no ponto". A regra foi movida para `sales.read_vendas_carrinho_par` (o debriefing chama a mesma). Investimento e leads seguem do lançamento inteiro. Enquanto `comp.ponto_ref` está preenchido, a página mostra um aviso e esconde as linhas Hotmart/TMB do scorecard (o corte não separa as plataformas). Carrinho encerrado: compara o total fechado, como antes. O marcador "ROAS anterior" do medidor do Paradoxo estava ancorado na borda do anel e caía sobre o número (agora parte do centro: `top:50%; left:50%`).

**Resumo Executivo (/lancamentos): total = toda a venda, repartido em 4 origens (19/11/26).** O total da empresa é toda a venda do ano (Hotmart + TMB sem a taxa + conta Brabo Editora). A tabela só o reparte: **Lançamentos** (carrinho), **Perpétuo** (MEQ/Planner nas contas Aprovasim e Editora), **Outros** (antes "Setor de vendas": mentorias/cursos fora do carrinho + o que a Editora vende fora do perpétuo, como Correios e livros) e **Distribuição** (só gasto, sem venda). As linhas somam o total (conferido em 19/11: R$ 34.864.057 + R$ 206.880 + R$ 2.554.257 = R$ 37.625.194 = Hotmart + TMB + Editora). A Distribuição fica no índice 3 de `linhas` (a rota lê `linhas[3]["invest"]`). Legenda das 4 origens sob a tabela.

**Comparação com o ano anterior no /lancamentos (23/11/26).** Etapa 6 do [[PLANO_BACKFILL_2025]]. Três peças, todas só de **lançamentos** (em 2025 o perpétuo e a distribuição não têm a mesma classificação): (1) faixa **"Lançamentos 2026 vs 2025"** logo abaixo do painel da empresa, com faturamento líquido, investimento, ROAS, matrículas e custo por matrícula nos **mesmos meses fechados dos dois anos** (com o ano em andamento, de janeiro até o mês anterior; ano encerrado, o ano todo), somados da mesma série mensal do gráfico (`_faturamento_mensal`: faturamento repartido pelos dias do carrinho, investimento real do mês; o gasto de antes de janeiro fica fora nos dois lados); (2) em cada cartão com par de **produto + mês** (`PI-JAN-26` × `PI-JAN-25`; código de 2 partes como `BV-26` não tem par), a linha "vs PI-JAN-25: +80% faturamento", com a variação só depois que o carrinho do lançamento atual fecha (antes, "PI-NOV-25 fechou em R$ X"); (3) a série do ano anterior **tracejada** no gráfico "Faturamento mês a mês", na mesma escala. "Dados parciais" aparece quando uma fonte comparada (Meta, Google/YouTube, Vendas) não tem nenhum dado de um lançamento já começado, de qualquer dos dois lados; leads não entram. Código: funções puras em `frontend/services/ano_anterior.py` (testes em `tests/test_ano_anterior.py`) e `_comparar_ano_anterior` em `frontend/routes/analytics.py`. **Cache:** o resumo do ano anterior (11 lançamentos, ~30 s frio) fica 12 h em `EMPRESA` / `ano_anterior::<ano>::<códigos>`, e o gráfico usa uma cópia (o ano atual reescala por cima); se algum lançamento com venda voltar zerado (o `_summary` engole o erro), a montagem levanta e nada é guardado. Falha na comparação só esconde as três peças; a página segue. Primeira leitura (23/11/26): jan–out 2026 R$ 30,9 mi × 2025 R$ 18,0 mi (+71,7%), ROAS 3,47x × 2,60x; 6 cartões pareados (PI-JAN, PI-ABR, PES-JAN, PES-MAR, PBB-FEV, PBB-AGO).

**Debriefing — "Vendas por Dia" mostra todos os dias do carrinho (19/11/26).** O gráfico desenhava só os dias com venda de matrícula (o upsell/oferta avulsa sai da conta), então no PI-NOV-26 faltavam 16 e 17/11 e a linha ligava 18/11 direto a 19/11. `services/debriefing.py` agora preenche cada dia de `carrinho_start_date` até hoje (ou o fim do carrinho), com zero nos dias sem venda; as janelas de "Vendas por Período" seguem usando a série bruta.

**Hotmart — `codigo_src`/`codigo_sck` vazios desde set/26, e o repasse da origem nas páginas de matrícula (25/11/26).** Conferido no banco operacional (somente leitura): em `hotmart_oficial` o SCK vinha em 281 vendas em abr/26, 88 em ago, 36 em set e **0 em out e nov/26** (15–16 mil linhas por mês); em `hotmart_clean_oficial` está zerado desde set/26 (abr, jul e ago tinham milhares de linhas, quase todas com o valor literal `(none)`). `canal_usado_para_venda` também parou de vir (NULL em 47 mil das 47 mil linhas desde set). Os valores que existiam eram do Comercial e do atendimento (`ana`, `camila`, `beatriz`, `whatsapp`, `atendimentoia`, `HOTMART_SALES_AGENT`, `agente_ia`) e um ou outro `s=ActiveCampaign|m=email|…`. Consequência: `_canal_venda` (`db_readers/_vendas_comum.py`) classifica **toda** venda Hotmart de out/26 em diante como Orgânico (Comercial/IA só pelo `utm_source` da TMB), e a página `/afiliados` perdeu o SRC/SCK. A carga das duas tabelas é externa a este repo (pipeline do Mateus); a hipótese é que a carga deixou de mapear o `purchase.tracking` (`source`, `source_sck`) — a confirmar com ele. **Páginas de matrícula:** o script de repasse (`brabo_track`, lê `src`/`sck`/`utm_*` da URL, guarda em `sessionStorage` e acrescenta nos links `hotmart.com`/`hotm.art` sem sobrescrever o que já existe) está no ar em todas as 6 de `lp.braboconcursos.com.br` (`matricula-bb`, `-bb-v3`, `-bb-v4`, `matricula-tjsp`, `-tjsp-v2`, `-tjsp-v3`), fora do Delay JS do Perfmatters (sai como `<script>` comum). Teste no Chromium (PC e iPhone) com `?src=teste&sck=TESTE-01`: os links `pay.hotmart.com` saem com `&src=teste&sck=TESTE-01`, e a página seguinte sem parâmetro mantém a origem. **Falta** nas 2 de `lp.mateusandrade.com.br` (`matricula-inss`, `-inss-v3`). Não alcança os links da TMB (`pay.tmb.com.br`, encurtados `tmbe.site`). Todos os botões são link direto `pay.hotmart.com` (sem widget `hotmart-fb`, sem `hotm.art`). Enquanto a carga não trouxer o SCK, o repasse não aparece no painel: só no relatório da própria Hotmart (coluna "Código SCK"). Regras da Hotmart (central de ajuda, lida em 30/11/26): SCK/SRC até **30 caracteres**, **underline `_` proibido** (reservado), pipe `|` permitido; UTMs **não** saem por transação nem no webhook (só no Hotmart Analytics, agregado), por isso a origem por venda tem de ir no `sck`/`src` (ou `xcod`). Encurtador do painel (`encurtador.links`) tinha só 13 links em 30/11/26 (6 de checkout): o time ainda não o usa como padrão.

## Distribuição com Brabo Editora, miniaturas, quebra do perpétuo e ano no menu (2026-11-26)

**Distribuição — um perfil, vários códigos.** `read_distribuicao` devolve `codigo` e `codigos`: o perfil soma o pseudo-lançamento próprio e o de quem tem `backup_de` apontando para ele em `config/instagram_accounts.yaml` (`distribuicao_extra`). `@braboconcursos` é o perfil do Ivan Neto, então a página soma `DISTRIBUICAO-IVAN-NETO` (antes aparecia zerada). **Brabo Editora** entrou em `distribuicao_extra` (username `brabo-editora`, código `DISTRIBUICAO-BRABO-EDITORA`) e aparece no menu pelo `_build_distribuicao_nav_items` (`frontend/core.py`). Backfill em 26/11/26: 717 linhas de `meta_ads_daily` e 438 de `tiktok_ads_daily` com `lancamento_codigo` nulo e campanha `[distribuição]` + "Brabo Editora" passaram para o código novo. O resolver (`etl/launch_resolver.py`) é cacheado (`lru_cache`): reiniciar o processo ao mudar o YAML.

**Miniaturas.** `frontend/templates/_macro_miniatura.html` (`th_thumb`, `celula_thumb`) é usado por `/distribuicao` e `/perpetuo`; a imagem vem de `get_platform_thumbnails(codigo)` (tabela `ad_creatives`, servida em `/api/meta-creative/{code}/{ad}/thumb`) e a coluna some quando não há nenhuma. No perpétuo o código vem de `PERPETUO_VERTICALS[vertical]["codigo"]`; falha de leitura vira coluna vazia, só logada.

**Perpétuo — quebra das vendas.** `perpetuo.classificar_vendas` / `_quebra_vendas` (resultado em `quebra_vendas`) separa as vendas do período em **sem vendedor × comercial** (por AT) e em **preço cheio × com desconto**. É comercial a venda cuja oferta (`codigo_do_preco`) está em `comercial_ofertas` com código AT, ou cuja transação tem atribuição `aprovada` em `comercial_atribuicoes` (a atribuição vence). Não há preço de lista no banco nem cupom nessas vendas: o desconto é uma **oferta de preço menor** do mesmo produto. Preço de referência do produto = maior preço presente em ao menos 10% das vendas com preço (mínimo 3); abaixo de 97% dele é desconto. Cobrança repetida (parcela 2+) conta no canal e fica fora do preço; produto com menos de 5 vendas com preço não tem referência e conta como cheio. A referência é relativa à janela escolhida: numa janela em que só existe a oferta mais barata, nada aparece como desconto. Testes: `tests/test_perpetuo_quebra_vendas.py`.

**Menu.** O seletor de lançamentos de `base.html` põe um rótulo de ano (`bs-launch-picker-group`) dentro do produto quando ele tem lançamentos de mais de um ano (hoje INSS e Banco do Brasil, com PI-JAN-27/PBB-JAN-27). O ano vem dos dois últimos dígitos do código.

## Reabertura de carrinho e vendas da conta Brabo Editora no lançamento (2026-11-30)

**Motivo.** A Black Vitalícia 2026 (BV-26) reabriu o carrinho em 27/11/26 e as vendas da reabertura entram pela conta Hotmart **Brabo Editora** (`hotmart_editora_clean_oficial`, produtos `9017912` "Black Vitalícia 2026" e `9017943` "- BLP"). Até então o lançamento tinha **um** intervalo de carrinho e lia só `hotmart_clean_oficial`.

**Períodos de carrinho.** Migration `src/db/migrations/013_reabertura_carrinho_editora.sql` cria `launch_config.carrinho_periodos` (JSONB) e `hotmart_editora_nomes` (JSONB). `carrinho_periodos` guarda só os períodos **extras**: `[{abertura, hora, fechamento, rotulo, fecha_anterior}]`, onde `fecha_anterior` é o dia em que o período anterior fechou. O primeiro período continua nas colunas de sempre. **`carrinho_end_date` passa a ser o fechamento do último período** (`save_launch_config` sobe esse valor sozinho), então o intervalo entre fechamento e reabertura **conta** nas vendas — a janela é contínua do início do carrinho ao último fechamento — e os leitores que só conhecem início/fim (`read_vendas`, `tmb`, `hotmart`, `afiliados`, `comparativo`, debriefing) não mudaram. Helpers em `frontend/db_readers/launches.py`: `periodos_carrinho(cfg)` (lista ordenada, 1º período fecha em `fecha_anterior` ou na véspera da reabertura) e `carrinho_aberto_em(cfg, dia)`. Quem precisa saber se o carrinho está **de fato** aberto usa os períodos: `fetch.carrinho_aberto` (TTL das vendas de 5 min só dentro de um período), o calendário (`services/calendario.py` mostra "Carrinho aberto" e "Reabertura" separados; `by_css['car']` é o primeiro), o monitor de boas-vindas (cada reabertura vira uma abertura monitorada) e o `etl/budget_alert.py` (aviso curto no fechamento intermediário; o resumo completo sai no último). O wizard (`base.html` + `wizard-lancamento.js`) ganhou o bloco "Reabertura do carrinho"; as colunas novas só vão no POST quando têm conteúdo (ou já tinham), para um salvamento comum não depender da migration.

**Vendas da Editora no lançamento, por nome do produto.** `launch_config.hotmart_editora_nomes` é uma lista de padrões `ILIKE` no campo `produto` (BV-26: `["black vital"]`, que pega "Black Vitalícia 2026" e "- BLP" e **não** a "Mentoria Vitalícia BBSA"). `editora_padroes(cfg)` (`_vendas_comum.py`) normaliza os padrões; `read_vendas`, `read_dia1_sales` e `read_vendas_carrinho` (`sales.py`) somam as linhas da Editora (`produtor_a = PRODUTOR_EDITORA`, mesmos filtros de status, data e e-mail de teste) às da conta principal, com dedupe por `codigo_da_transacao`. Falha na leitura da Editora é logada e o lançamento segue só com a conta principal. Conferência de 30/11/26 com janela até 30/11: 1.282 → 1.326 vendas (+44) e R$ 2,184 mi → R$ 2,260 mi líquidos.

**Monitoramento.** `etl/monitor_frescor_hotmart.py` (job `rodar_frescor_hotmart` no scheduler, 2x por hora) olha a última venda de `hotmart_clean_oficial` e, quando algum lançamento com carrinho aberto usa a conta Editora, de `hotmart_editora_clean_oficial`; alerta no webhook se passar de **3 h** com carrinho aberto ou **25 h** fora dele (1 alerta a cada 3 h por tabela). A carga das duas tabelas é externa (webhook do Mateus). `scripts/conferir_editora.py --desde AAAA-MM-DD` lista, somente leitura, as vendas da Editora que não são de perpétuo nem de nenhum lançamento. Ainda **não** há faixa de frescor no painel.

**Testes:** `tests/test_reabertura_carrinho.py`.

## Fator da TMB por mês no total da empresa (2026-12-01)

O `/empresa` (`frontend/db_readers/empresa.py::_tmb_ano`) agora multiplica o ticket de cada pedido TMB pelo fator do **mês de efetivação**: `src.constants.tmb_fator_liquido(ano, mes)`. Novembro/26 usa 0,992010 (repasse ÷ ticket do contas a receber de 24/11, com antecipação; o financeiro fechou a TMB de novembro em R$ 1.216.737,63, a comissão da antecipação não entra) e os demais meses seguem em `TMB_FATOR_LIQUIDO` (0,951453). Efeito medido em nov/26: ticket R$ 1.224.649,15, de R$ 1.165.196 para R$ 1.214.864 (+R$ 49,7 mil). Só o `/empresa` usa o fator por mês: as páginas de lançamento, `tmb.py` e a comissão do comercial seguem com o fator único. Quando a antecipação acabar, o mês volta ao fator padrão (basta não ter entrada em `TMB_FATOR_LIQUIDO_POR_MES`). Ficam alinhados ao Painel Growth, mas **não** aplicados: regra dos 7 dias corridos para reembolso/disputa/cancelamento e a lista manual de vendas recuperadas (R$ 1.491,36), aguardando o financeiro confirmar o cancelamento da TMB depois de 7 dias.

## Token do GA4 com escopo de edição — `GA4_EDIT_REFRESH_TOKEN` (2026-12-02)

`python etl/get_ga4_token.py --editar` gera um refresh token com `analytics.edit` + `analytics.readonly` (Admin API: eventos-chave, dimensões personalizadas, fluxos de dados) e grava em `GA4_EDIT_REFRESH_TOKEN`. Mesmo padrão do `GTM_EDIT_REFRESH_TOKEN`: token de edição separado, só no `.env` local, para ajuste pontual. O ETL e o painel continuam no `GA4_REFRESH_TOKEN`, só leitura — o token de edição não vai pro Easypanel. O readonly vai junto porque a Data API (relatórios) não aceita o `analytics.edit` sozinho. Gerado em 02/12/26, com acesso às 9 propriedades das contas "Mateus Andrade", "Mateus Andrade 1" e "GA4 - Brabo Concursos"; a Admin API já está ativa no projeto do client OAuth do Google Ads. Editar só funciona onde a conta autorizada é Editor/Administrador na propriedade.

Na mesma verificação, `YOUTUBE_REFRESH_TOKEN` (PBB/Felipe) e `YOUTUBE_REFRESH_TOKEN_PI` (Mateus) voltaram `invalid_grant` com os dois client JSON de `youtube/` — revogados/expirados; refazer com `python etl/get_youtube_token.py` logado no canal de cada um, e atualizar `.env` e Easypanel.

## Compras e ROAS por criativo no /perpetuo (2026-12-03)

As tabelas "Criativos" (Meta e Google) de `/perpetuo` mostram **Compras, Valor e ROAS** como as plataformas os atribuem, porque a venda da Hotmart do perpétuo **não chega com o código do AD**: `codigo_src` e `codigo_sck` vazios ou `(none)` em 100% das vendas (conferido em 02–03/12/26, Aprovasim e Brabo Editora, também na `hotmart_oficial` bruta). Uma tentativa de atribuir pela Hotmart (`?src=ADxxx`) foi feita em 02/12 e retirada: sem `src` ela não achava nada. **Meta:** `meta_ads_daily.purchases` e `purchase_value`, coletados pelo `etl_meta_ads.py` (`actions`/`action_values`, tipo `purchase`, compra do pixel). **Google:** `google_ads_daily.conversions` (já existia) e `conversions_value` (`metrics.conversions_value` nas consultas `GAQL` e `GAQL_PMAX`). Colunas novas em `etl/schema.sql`, nullable e sem default de propósito: NULL = não coletado (linha anterior a 03/12/26), 0 = coletado sem compra; o leitor mostra "—" para NULL. O ETL grava as colunas para todos os lançamentos, mas só o `/perpetuo` as usa. O backfill de novembro foi rodado só para os códigos `PERPETUO-*` (`etl_meta_ads.py --since 2026-11-01 --launch-code PERPETUO-...`).

**Leitura:** é a janela de atribuição da plataforma, não a venda do produto: pode contar compra que veio de e-mail, régua ou CS, e não bate com os cartões do topo (venda da Hotmart, teto). A página avisa isso. No Google o valor depende da ação de conversão da conta estar marcada como compra com valor. Se um dia o `?src=ADxxx` passar a vir no checkout, a venda por AD pela Hotmart pode ser somada (`codigo_src` da `hotmart_clean_oficial`).

## Prefixo PBC — Projeto Bancário (Caixa + BB) é o mesmo produto do PBB (2026-12-15)

O lançamento do BB de janeiro/27 passou a se chamar **PBC-JAN-27** ("Projeto Bancário 2027", Caixa + BB, decisão do Murilo; renomeado em tudo a pedido do Michel em 15/12/26). Era PBB-JAN-27. O PBC é o **mesmo produto** do PBB: mesmo curso, contas de anúncio, usuários com acesso, números de WhatsApp, canal do YouTube, automação de boas-vindas e histórico de anúncios.

- **Uma regra só:** `src/constants.py::PREFIXO_ALIAS = {"PBC": "PBB"}`, com `prefixo_produto(codigo)` ('PBC-JAN-27' → 'PBB') e `prefixos_do_produto('PBB')` → ['PBB', 'PBC']. Todo lugar que decidia pelo prefixo do código passa por ela:
  - acesso por produto (`frontend/auth.py::_filter_launches_for_user`, `routes/media.py::_pode_editar_lps`);
  - receita do ano por produto em /lancamentos (`routes/analytics.py`, `prod_ano_rec`, também gravado na chave do alias para o template);
  - histórico de anúncios "já usados" (`db_readers/ads_meta.py`, uma faixa por prefixo) e janela do sorteio (`db_readers/sorteio.py`);
  - WhatsApp (`db_readers/whatsapp_messages.py`), boas-vindas (`services/monitor_boas_vindas.py`), comercial (`services/comercial/regras.py`, PBC → projeto BB), calendário (classe de cor), YouTube (`etl_youtube_analytics.py`, token do Felipe);
  - `etl/launch_resolver.py`: `extract_prefix` devolve o prefixo do produto e as janelas de `dim_lancamentos` são agrupadas por ele. Campanha com o código antigo (PBB-JAN-27) dentro da janela do PBC-JAN-27 cai no PBC.
- `PRODUCT_BY_PREFIX["PBC"]` é igual ao do PBB: menu, /api e calendário agrupam os dois em "Banco do Brasil".
- **Regex de código de lançamento** passaram a aceitar `PBC`: ETL Meta, Google e Active Campaign (e AC campanhas/ebook/engajamento), públicos, atribuição, vigia do ETL, `scripts/ads/meta.py` e `publicos.py`, download do Drive, lead score e o **trigger de UTM** (`etl/historico_utm_trigger.py::REGEX_CODIGO`). No banco, em 15/12/26, só as funções `fn_lead_utm_ins`/`fn_lead_utm_upd` foram recriadas (`ddl_funcoes`, `CREATE OR REPLACE`, pelo executor do instalador), sem mexer nos triggers; `--verificar` passou. O `--instalar` não serve para reinstalar: ele cria os triggers sem apagar os antigos e para em "trigger já existe" (a transação desfaz tudo).
- Fora: `scripts/ads/padroes.py` (`MARCAS_PRODUTO`, `EXPERT_POR_PREFIXO`) tinha mudança de outra sessão sem commit em 15/12/26 e não foi tocado; falta incluir PBC lá.
- Teste: `tests/test_prefixo_pbc.py`.
- Banco: `dim_lancamentos`, `launch_config` (`lancamento_codigo`, `filtro_lancamento`), `debriefing_snapshot` e `eventos_trafego` renomeados para PBC-JAN-27. brabo-brain: pasta e arquivos `lancamentos/PBC-JAN-27/`.

### 18/12/2026 — Driver PostgreSQL e comparação de mídia

O requirements.txt inclui psycopg 3 com binário para URLs postgresql+psycopg e preserva psycopg2. scripts/efeito_acao.py avisa por plataforma quando uma janela tem menos datas distintas com gasto positivo que o solicitado. O aviso não altera totais nem comprova completude do ETL.

## Comparação por dia da etapa (18/12/2026)

scripts/comparar_etapas.py consulta o calendário operacional e as tabelas diárias do Analytics em transações somente leitura. O Brabo Tools o executa via performance.py medir-efeito-acao --etapa pre-quali ou captacao. Sem etapa permanece scripts/efeito_acao.py.

## Modal do criativo: mesmo código com peças diferentes no Meta e no Google (2026-12-23)

**Sintoma.** Na pré-quali do PI-JAN-27, a miniatura do AD030 do Facebook (Meta) abria um vídeo do YouTube. O código AD030 é "CX M V4" no Meta e "INSS" no Google; `frontend/services/criativo_midia.py` buscava só pelo código e punha o YouTube na frente da imagem do Meta.

**Regra atual.** Linha do Google envia `data-plataforma="google"`, que vira `?plataforma=google` em `/api/creative-media`, e recebe só o vídeo do Google. Nas demais linhas, o YouTube só entra se o nome completo do anúncio for igual ao do Meta, ou se o anúncio não existir no Meta. Tabela nova de anúncios do Google precisa levar esse atributo. Em `/pre-qualificacao` e `/google`, a miniatura da linha do Google vem do próprio vídeo.

**Dependência.** O vídeo do anúncio do Meta toca pelo Drive (`launch_config.drive_folder_url`). Sem a pasta cadastrada, o modal mostra só a imagem estática do Meta.

**Anúncio que só existe no Google (23/12/26).** `drive_thumbnails` só tem Meta e Drive. AD200, AD201 e AD202 da pré-quali do PI-JAN-27 tinham gasto e `video_id` no banco, mas não apareciam fora da `/pre-qualificacao`. `/criativos` ficava vazia enquanto não houvesse anúncio de Captação (o bloco de pré-quali estava dentro de `ov.rows`) e `/google` e `/meta` só mostravam pré-quali na Black; as três condições foram abertas. Onde o bloco aparecia, a miniatura vinha vazia, inclusive no Debriefing. Agora `bloco_criativos` e `thumb_td(ad_code, extra, video_id)` usam a miniatura e o player do `video_id`. Em `/pre-qualificacao` e `/google` o vídeo abre no modal, em vez de link para fora. Testes: `tests/test_miniatura_youtube.py`.

**Pré-quali em `/criativos` sempre separada por plataforma (23/12/26).** A tabela única somava Meta e Google pelo código, juntando gasto e leads de anúncios diferentes com o mesmo ADxxx. Agora há uma tabela do YouTube e outra do Meta, com a venda de cada canal.

**Ranking Geral de `/criativos` e Score por plataforma (23/12/26).** O ranking da Captação saiu de uma tabela única para uma do YouTube/Google e outra do Facebook (Meta), com a venda de cada canal; os cards do topo seguem somando as duas. Código que só existe na UTM (`sem_ad_na_plataforma`) fica na tabela do Google, porque o gasto dele é da campanha do Google. `/criativos/score` passou a devolver `por_plataforma: {"meta": {AD: nota}, "google": {AD: nota}}` no lugar de `anuncios` (`score_criativos.notas_do_ranking`): anúncio que rodou nas duas tem uma nota em cada, com os leads A do próprio canal (`por_canal_ad`). `/meta` e `/google` leem a nota da sua plataforma. "Validados vs Novos" e os destaques da página continuam consolidados por código.

## Taxa de comparecimento dos grupos na Captação (2026-12-28)

O card "Leads que Entraram nos Grupos" virou "Taxa de Comparecimento dos Grupos" (pedido do Murilo): pessoas dentro dos grupos agora ÷ leads cadastrados no Active, com os dois números e o pico num dia no próprio card. O cálculo fica em `comparecimento_grupos` (`frontend/db_readers/whatsapp_groups.py`) e usa `contar_lancamento`, a mesma contagem da página de grupos. Soma normal e VIP sem descontar quem está nos dois. Sem cadastro, ou com mais gente nos grupos que cadastros (PBC-JAN-27 antes da Captação), a taxa aparece como "–". O resumo de "Grupos de WhatsApp" (normal e VIP) mostra os cadastrados e a taxa de cada bloco. A tabela mais abaixo e o debriefing continuam pelo pico.

## Imagem da pré-quali em anúncio da Captação — código ADxxx reaproveitado (2026-12-28)

**Sintoma.** Na Captação do PI-JAN-27, AD174, AD175 e AD182 apareciam com o nome do anúncio da Captação e a imagem do post de pré-quali que usava o mesmo código. Números e etapas estavam certos.

**Causa.** `ad_creatives` tem uma linha por código e lançamento. `upsert_thumbnails` (`etl/etl_meta_ads.py`) atualizava o nome, mas não baixava a imagem de novo quando o código já tinha uma.

**Regra atual.** A pré-quali é reconhecida pelo nome ("ADxxx - PQ - ...") e a peça dela é salva com a chave `ADxxx-PQ`; a da Captação fica em `ADxxx` (`chave_peca`, `src/ad_codes.py`). As tabelas de pré-quali buscam por `miniatura()`, e o modal filtra os arquivos do Drive e o YouTube pela mesma regra (antes misturava as duas peças). Quem procura `ADxxx` e só existe pré-quali recebe a da pré-quali.

**Troca de imagem.** `acao_da_peca` compara o nome salvo com o novo: se a peça mudou e é da Captação, a imagem é substituída; sem imagem nova, o registro fica como estava e a próxima rodada tenta de novo. O endereço leva `?v=` tirado do nome (`url_peca_meta`), porque o navegador guarda a imagem por 7 dias.

**Limite.** Pré-quali sem "PQ" no nome (PBB-JUN-26, parte do PBB-AGO-26 e a Black) continua com uma peça por código, e vale a da Captação.
