-- ════════════════════════════════════════════════════════════════════════════
-- Schema ETL — Brabo Analytics
-- Execute no Supabase > SQL Editor
-- As tabelas de Hotmart e TMB já existem no Supabase; este script cria
-- apenas as tabelas novas para as demais fontes.
-- ════════════════════════════════════════════════════════════════════════════


-- ── LEADS (Active Campaign) ───────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS leads (
    id           TEXT PRIMARY KEY,          -- ID do contato no Active Campaign
    email        TEXT NOT NULL,
    created_at   TIMESTAMPTZ,
    utm_source   TEXT,
    utm_medium   TEXT,
    utm_campaign TEXT,
    utm_content  TEXT,                      -- chave de atribuição (ex: "AD110 - ...")
    utm_term     TEXT,
    gclid        TEXT,                      -- Google click ID (campo AC id 24)
    fbclid       TEXT,                      -- Meta click ID (campo AC id 25)
    ttclid       TEXT,                      -- TikTok click ID (campo AC id 26)
    vk_source    TEXT,                      -- plataforma da UTM padrão (campo AC id 9)
    vk_ad_id     TEXT,                      -- ID real do anúncio na plataforma (campo AC id 10)
    nome         TEXT,
    sobrenome    TEXT,
    phone        TEXT,                      -- só dígitos, últimos 11 (DDD+número)
    updated_at   TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_leads_email       ON leads (email);
-- idx_leads_utm_content removido em 11/11/26: 2 usos (filtros por utm_content são regex, não usam btree).
CREATE INDEX IF NOT EXISTS idx_leads_created_at  ON leads (created_at);


-- ── HISTÓRICO DE LANÇAMENTOS POR CONTATO ─────────────────────────────────
-- `leads` guarda só o cadastro MAIS RECENTE: o upsert sobrescreve
-- lancamento_codigo quando o mesmo contato se cadastra de novo, então a
-- pergunta "esse lead já participou de lançamentos anteriores?" não tinha
-- resposta no banco. O Active Campaign tem esse histórico nas tags de
-- lançamento ("[PRODUTO] [LANÇAMENTO] [CÓDIGO]"), que são cumulativas e vão
-- até abr/2024 — esta tabela é a materialização delas (uma linha por
-- contato × lançamento), alimentada pelo etl_active_campaign.
CREATE TABLE IF NOT EXISTS lead_lancamentos (
    contact_id        TEXT NOT NULL,        -- leads.id (ID do contato no AC)
    lancamento_codigo TEXT NOT NULL,        -- ex: PI-AGO-26
    tagged_at         TIMESTAMPTZ,          -- quando a tag foi aplicada (contactTags.cdate)
    PRIMARY KEY (contact_id, lancamento_codigo)
);

CREATE INDEX IF NOT EXISTS idx_lead_lanc_codigo ON lead_lancamentos (lancamento_codigo);


-- ── THUMBNAILS DE CRIATIVOS — direto da API (Meta/Google) ────────────────
-- Substitui a dependência do Google Drive, que expira/quebra o link.
CREATE TABLE IF NOT EXISTS ad_creatives (
    id                 BIGSERIAL PRIMARY KEY,
    platform           TEXT NOT NULL,          -- 'meta' | 'google'
    ad_code            TEXT NOT NULL,          -- ex: AD255
    ad_name            TEXT,
    lancamento_codigo  TEXT,
    thumbnail_url       TEXT,                   -- imagem pequena (preview em lista)
    image_url          TEXT,                   -- imagem grande (modal)
    -- bytes persistidos no ETL: as URLs do CDN do Facebook são assinadas e
    -- expiram — servir do banco elimina a expiração (mesma lição do Drive)
    thumb_data         BYTEA,
    thumb_content_type TEXT,
    image_data         BYTEA,
    image_content_type TEXT,
    updated_at         TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE (platform, ad_code, lancamento_codigo)
);

CREATE INDEX IF NOT EXISTS idx_ad_creatives_lancamento ON ad_creatives (lancamento_codigo);


-- ── THUMBNAILS DE CRIATIVOS — cópia permanente das imagens do Drive ─────────
-- Guarda os bytes da imagem (não só a URL), pra sobreviver a arquivos movidos/
-- apagados no Drive de campanha. Populada sob demanda por get_drive_thumbnails.
CREATE TABLE IF NOT EXISTS creative_thumbnails (
    lancamento_codigo TEXT NOT NULL,
    ad_code            TEXT NOT NULL,
    content_type       TEXT NOT NULL,
    image_data         BYTEA NOT NULL,
    drive_file_id       TEXT,
    updated_at          TIMESTAMPTZ DEFAULT NOW(),
    PRIMARY KEY (lancamento_codigo, ad_code)
);


-- ── LEGENDAS DOS CRIATIVOS — transcricao com minutagem por ADxxx ───────────
-- Fonte: analises/[LANCAMENTO]/Legendas/*.txt, ingerido por etl/etl_legendas.py.
-- Um arquivo por anuncio, dividido em blocos "--- Fonte: ARQUIVO.MP4 ---".
--
-- ATENCAO (achado 17/09/26, PES-SET-26): a maioria dos blocos e transcricao do
-- MATERIAL BRUTO de camera, nao do corte final publicado. Em AD269 os 3 blocos
-- abrem todos em [00:00] com falas diferentes (um por ator); AD247 tem 299s de
-- filmagem crua com takes descartados para um anuncio de ~60s. Por isso
-- hook_confiavel existe: so e TRUE quando fonte_tipo='corte_final'. Toda
-- analise temporal (gancho de 3s, quartil, segundo do CTA) DEVE filtrar por
-- hook_confiavel, senao mede texto que nunca foi ao ar.
CREATE TABLE IF NOT EXISTS ad_transcricoes (
    id                BIGSERIAL PRIMARY KEY,
    lancamento_codigo TEXT NOT NULL,
    ad_code           TEXT NOT NULL,          -- AD269
    ad_name           TEXT,                   -- nome do .txt, sem extensao
    fonte             TEXT NOT NULL,          -- 'C0068.MP4' | '__unico__'
    fonte_ordem       SMALLINT NOT NULL,      -- ordem do bloco dentro do arquivo
    fonte_tipo        TEXT NOT NULL,          -- 'corte_final' | 'bruto' | 'sem_fala'
    is_canonica       BOOLEAN DEFAULT FALSE,  -- o bloco que representa o anuncio
    hook_confiavel    BOOLEAN DEFAULT FALSE,  -- ver comentario acima
    duracao_seg       INTEGER,                -- ultimo timestamp do bloco
    n_linhas          INTEGER,
    n_palavras        INTEGER,
    texto_completo    TEXT,                   -- busca full-text
    roteiro_hash      TEXT,                   -- sha1(texto normalizado) → agrupa AD269=AD292
    arquivo_origem    TEXT,                   -- caminho do .txt
    updated_at        TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE (lancamento_codigo, ad_code, fonte)
);

CREATE INDEX IF NOT EXISTS idx_transc_lanc    ON ad_transcricoes (lancamento_codigo, ad_code);
CREATE INDEX IF NOT EXISTS idx_transc_roteiro ON ad_transcricoes (roteiro_hash);
CREATE INDEX IF NOT EXISTS idx_transc_fts     ON ad_transcricoes
    USING GIN (to_tsvector('portuguese', texto_completo));


-- ── LEGENDAS — a minutagem, uma linha por fala ─────────────────────────────
-- Tabela separada de proposito: a pergunta da analise e temporal ("o que e dito
-- nos 3 primeiros segundos", "o que e dito quando 50% desiste"), entao vira
-- WHERE t_ini_seg < 3 em vez de parsing de string a cada consulta.
-- quartil e a ponte com views_25/50/75/100 do Meta/Google.
CREATE TABLE IF NOT EXISTS ad_transcricao_linhas (
    id             BIGSERIAL PRIMARY KEY,
    transcricao_id BIGINT NOT NULL REFERENCES ad_transcricoes(id) ON DELETE CASCADE,
    ordem          INTEGER NOT NULL,
    t_ini_seg      INTEGER NOT NULL,   -- [00:02] → 2
    t_fim_seg      INTEGER,            -- t_ini da linha seguinte (derivado)
    quartil        SMALLINT,           -- 1..4 — em qual quarto do video a fala cai
    falante        TEXT,               -- 'A'/'B' quando o "- " marca dialogo
    texto          TEXT NOT NULL,
    n_palavras     INTEGER,
    UNIQUE (transcricao_id, ordem)
);

CREATE INDEX IF NOT EXISTS idx_transc_linhas_t ON ad_transcricao_linhas (transcricao_id, t_ini_seg);


-- ── LEGENDAS — classificacao do copy (EAV) ─────────────────────────────────
-- EAV e nao colunas fixas porque a taxonomia muda toda semana ("citou a banca?",
-- "falou de idade?"): coluna fixa = migracao por pergunta, e um anuncio pode ter
-- dois valores na mesma dimensao (trata preco E tempo).
-- origem='humano' NUNCA e sobrescrito pelo ETL.
CREATE TABLE IF NOT EXISTS ad_copy_atributos (
    id                BIGSERIAL PRIMARY KEY,
    lancamento_codigo TEXT NOT NULL,
    ad_code           TEXT NOT NULL,
    dimensao          TEXT NOT NULL,   -- gancho_tipo | promessa | objecao | prova | cta_tipo | formato | cenario | segmento
    valor             TEXT NOT NULL,
    origem            TEXT NOT NULL,   -- 'auto' | 'llm' | 'humano'
    confianca         NUMERIC(3,2),    -- 0..1 quando origem='llm'
    updated_at        TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE (lancamento_codigo, ad_code, dimensao, valor)
);

CREATE INDEX IF NOT EXISTS idx_copy_attr ON ad_copy_atributos (lancamento_codigo, dimensao, valor);


-- ── COPY ESCRITO DO ANUNCIO — texto, nao fala ──────────────────────────────
-- Populada por etl/etl_copy_meta.py a partir da Marketing API. Complementa
-- ad_transcricoes: la fica o que e FALADO (com minutagem), aqui o que esta
-- ESCRITO no anuncio (texto principal, titulo, descricao, CTA).
--
-- Por que tabela separada: copy escrito nao tem timeline, entao nao cabe em
-- ad_transcricao_linhas (t_ini_seg e NOT NULL). E tem varios campos por
-- anuncio, e varios cards por carrossel — dai uma linha por (campo, ordem)
-- em vez de coluna fixa. Serve pro Google tambem, que tem N headlines e N
-- descriptions por anuncio.
--
-- Fecha o buraco achado em 17/09/26: dos R$ 679k do PES-SET-26, R$ 106k
-- rodaram em carrossel/imagem, que nunca teriam transcricao de fala porque
-- nao ha fala — o copy deles e este texto.
CREATE TABLE IF NOT EXISTS ad_copy_textos (
    id                BIGSERIAL PRIMARY KEY,
    lancamento_codigo TEXT NOT NULL,
    ad_code           TEXT NOT NULL,
    platform          TEXT NOT NULL,          -- 'meta' | 'google'
    ad_id             TEXT,
    formato           TEXT,                   -- video | carrossel | imagem
    campo             TEXT NOT NULL,          -- message | title | description | cta | link
    ordem             SMALLINT NOT NULL DEFAULT 0,  -- card do carrossel (0 = nivel do anuncio)
    texto             TEXT NOT NULL,
    n_palavras        INTEGER,
    updated_at        TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE (lancamento_codigo, ad_code, platform, campo, ordem)
);

CREATE INDEX IF NOT EXISTS idx_copy_textos_lanc ON ad_copy_textos (lancamento_codigo, ad_code);
CREATE INDEX IF NOT EXISTS idx_copy_textos_fts  ON ad_copy_textos
    USING GIN (to_tsvector('portuguese', texto));


-- ── META ADS — performance diária por anúncio ────────────────────────────
CREATE TABLE IF NOT EXISTS meta_ads_daily (
    id               BIGSERIAL PRIMARY KEY,
    date             DATE    NOT NULL,
    ad_id            TEXT    NOT NULL,         -- ID numérico do Facebook
    ad_name          TEXT,                     -- "AD110 - Banco do Brasil 2 - ..."
    adset_id         TEXT,
    adset_name       TEXT,
    campaign_id      TEXT,
    campaign_name    TEXT,
    impressions      INTEGER      DEFAULT 0,
    clicks           INTEGER      DEFAULT 0,   -- cliques no link (geral)
    spend            NUMERIC(12,2) DEFAULT 0,  -- em BRL
    leads            INTEGER      DEFAULT 0,   -- ação lead rastreada pelo pixel
    link_clicks      INTEGER      DEFAULT 0,
    outbound_clicks  INTEGER      DEFAULT 0,   -- cliques reais de saída para o site
    video_views_3s   INTEGER      DEFAULT 0,   -- views de 3 segundos
    video_views_25   INTEGER      DEFAULT 0,   -- views até 25% do vídeo
    video_views_50   INTEGER      DEFAULT 0,   -- views até 50% do vídeo
    video_views_75   INTEGER      DEFAULT 0,   -- views até 75% do vídeo
    video_views_100  INTEGER      DEFAULT 0,   -- views até 100% do vídeo
    video_thruplays  INTEGER      DEFAULT 0,   -- ThruPlays (15s+)
    lancamento_codigo TEXT,
    -- Classificação gravada pelo ETL (etl/campanha_historico.py) a partir do
    -- nome CONGELADO da campanha. Antes era calculada na leitura sobre o nome
    -- vigente: campanha reaproveitada e renomeada trocando de etapa
    -- reclassificava todo o histórico em silêncio.
    etapa            TEXT,
    temperatura      TEXT,
    bucket           TEXT,
    segmento         TEXT,
    account_id       TEXT,
    updated_at       TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE (ad_id, date, lancamento_codigo)
);

CREATE INDEX IF NOT EXISTS idx_meta_date   ON meta_ads_daily (date);
CREATE INDEX IF NOT EXISTS idx_meta_campaign_id ON meta_ads_daily (campaign_id);
-- idx_meta_ad_id removido em 11/11/26: 0 usos; a chave única (ad_id, date, lancamento_codigo) já cobre.


-- ── GOOGLE ADS — performance diária por anúncio ──────────────────────────
CREATE TABLE IF NOT EXISTS google_ads_daily (
    id              BIGSERIAL PRIMARY KEY,
    date            DATE    NOT NULL,
    ad_id           TEXT    NOT NULL,         -- ID numérico do Google Ads
    ad_name         TEXT,                     -- "AD092 - Dois personagens casa do Thales - ..."
    ad_group_id     TEXT,
    ad_group_name   TEXT,
    campaign_id     TEXT,
    campaign_name   TEXT,
    impressions     INTEGER      DEFAULT 0,
    clicks          INTEGER      DEFAULT 0,
    cost            NUMERIC(12,2) DEFAULT 0,  -- em BRL (já convertido de micros)
    conversions     NUMERIC(10,2) DEFAULT 0,
    video_views     INTEGER      DEFAULT 0,   -- visualizações de vídeo
    video_views_25  INTEGER      DEFAULT 0,   -- views estimadas de 25%
    video_views_50  INTEGER      DEFAULT 0,   -- views estimadas de 50%
    video_views_75  INTEGER      DEFAULT 0,   -- views estimadas de 75%
    video_views_100 INTEGER      DEFAULT 0,   -- views estimadas de 100%
    video_id        VARCHAR,                  -- YouTube video ID do criativo (quando identificável)
    avg_cpv         NUMERIC(10,4) DEFAULT 0,  -- custo médio por view (metrics.average_cpv da API)
    lancamento_codigo TEXT,
    -- Ver comentário equivalente em meta_ads_daily.
    etapa           TEXT,
    temperatura     TEXT,
    segmento        TEXT,
    updated_at      TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE (ad_id, date, lancamento_codigo)
);

CREATE INDEX IF NOT EXISTS idx_google_date   ON google_ads_daily (date);
CREATE INDEX IF NOT EXISTS idx_google_campaign_id ON google_ads_daily (campaign_id);
-- idx_google_ad_id removido em 11/11/26: 0 usos; a chave única (ad_id, date, lancamento_codigo) já cobre.


-- ── TIKTOK ADS — performance diária por anúncio (etl/etl_tiktok_ads.py, desde 13/11/26) ──
-- Marketing API v1.3, /report/integrated/get/ com dimensões ad_id + stat_time_day, no fuso
-- da conta (UTC-3). Só anúncio-dia com impressão ou gasto. Classificação pelas regras do Meta.
CREATE TABLE IF NOT EXISTS tiktok_ads_daily (
    id                BIGSERIAL PRIMARY KEY,
    date              DATE    NOT NULL,
    ad_id             TEXT    NOT NULL,
    ad_name           TEXT,
    adgroup_id        TEXT,
    adgroup_name      TEXT,
    campaign_id       TEXT,
    campaign_name     TEXT,
    objective_type    TEXT,                     -- LEAD_GENERATION, VIDEO_VIEWS, PRODUCT_SALES...
    account_id        TEXT,                     -- advertiser_id (cada expert tem a sua conta)
    impressions       INTEGER       DEFAULT 0,
    clicks            INTEGER       DEFAULT 0,
    spend             NUMERIC(12,2) DEFAULT 0,  -- BRL
    reach             INTEGER       DEFAULT 0,
    conversions       INTEGER       DEFAULT 0,  -- evento de otimização (lead em LEAD_GENERATION)
    results           INTEGER       DEFAULT 0,  -- "resultado" do objetivo (view de 6s em VIDEO_VIEWS)
    video_plays       INTEGER       DEFAULT 0,
    video_views_2s    INTEGER       DEFAULT 0,
    video_views_6s    INTEGER       DEFAULT 0,
    video_views_25    INTEGER       DEFAULT 0,
    video_views_50    INTEGER       DEFAULT 0,
    video_views_75    INTEGER       DEFAULT 0,
    video_views_100   INTEGER       DEFAULT 0,
    video_avg_time_watched NUMERIC(8,2) DEFAULT 0,  -- segundos por play
    likes             INTEGER       DEFAULT 0,
    comments          INTEGER       DEFAULT 0,
    shares            INTEGER       DEFAULT 0,
    follows           INTEGER       DEFAULT 0,
    profile_visits    INTEGER       DEFAULT 0,
    lancamento_codigo TEXT,
    etapa             TEXT,
    temperatura       TEXT,
    bucket            TEXT,
    segmento          TEXT,
    updated_at        TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE (ad_id, date, lancamento_codigo)
);

CREATE INDEX IF NOT EXISTS idx_tiktok_date ON tiktok_ads_daily (date);
CREATE INDEX IF NOT EXISTS idx_tiktok_lanc ON tiktok_ads_daily (lancamento_codigo, date);


-- ── TYPEFORM — respostas da pesquisa ─────────────────────────────────────
CREATE TABLE IF NOT EXISTS typeform_respostas (
    response_id  TEXT PRIMARY KEY,
    form_id      TEXT,
    submitted_at TIMESTAMPTZ,
    email        TEXT,
    answers      JSONB,                     -- respostas completas em JSON
    updated_at   TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_tf_email ON typeform_respostas (email);
CREATE INDEX IF NOT EXISTS idx_tf_date  ON typeform_respostas (submitted_at);

-- ── TYPEFORM — respostas com os VALORES já extraídos ─────────────────────
-- `typeform_respostas_valores` é derivada das três tabelas acima, deduplicada
-- por response_id, com o `answers` cru trocado pelos valores que o frontend de
-- fato usa. O answers carrega metadado do Typeform (id, tipo e ref de cada
-- resposta) que `_reconstruct_tabular_df` descarta: 4.844 bytes por linha contra
-- 951 só dos valores. Uma leitura do PI-AGO-26 caiu de 464 MB para 48 MB, e a
-- consulta parou de estourar o statement_timeout de 30s.
--
-- Não é criada aqui porque o CREATE TABLE AS leva ~25 min: mora em
-- etl/materializar_typeform.sql e roda por `python scripts/materializar_typeform.py`.
-- Só precisa ser recriada se typeform_respostas receber dado novo.

-- Índices de expressão casando com o filtro real do frontend
-- (`upper(coalesce(form_id, ''))`, ver frontend/db_readers/typeform.py::_tf_source).
-- Um índice em form_id puro não é usado por esse predicado: as três tabelas
-- caíam em Seq Scan (~990 mil linhas, 32 mil buffers por chamada), o que fazia
-- a leitura do PI-AGO-26 estourar o statement_timeout de 30s de vez em quando.
-- Com estes índices a mesma consulta lê 1,9 mil buffers.
CREATE INDEX IF NOT EXISTS idx_typeform_respostas_fid_upper
    ON typeform_respostas ((upper(coalesce(form_id, ''))));
-- As duas tabelas de backup foram criadas à mão (dump das contas Typeform antes
-- do cancelamento), não existem num banco novo — daí o guard.
DO $$
DECLARE t TEXT;
BEGIN
    FOREACH t IN ARRAY ARRAY['typeform_respostas_backup', 'typeform_respostas_backup_2'] LOOP
        IF to_regclass(t) IS NOT NULL THEN
            EXECUTE format(
                'CREATE INDEX IF NOT EXISTS idx_%s_fid_upper ON %I ((upper(coalesce(form_id, ''''))))',
                t, t
            );
        END IF;
    END LOOP;
END $$;


-- ── WHATSAPP BUSINESS — volume de mensagens diário por número ────────────
-- Não tem custo em R$ (contas faturadas via Unichat como parceiro — o Meta
-- esconde o campo de custo pra WABAs faturadas por parceiro). O que a API
-- expõe sem bloqueio é o volume enviado/entregue por dia, por WABA.
-- waba_id/account_name/phone_number vêm de config/whatsapp_accounts.yaml.
CREATE TABLE IF NOT EXISTS whatsapp_messages_daily (
    id            BIGSERIAL PRIMARY KEY,
    date          DATE NOT NULL,
    waba_id       TEXT NOT NULL,
    account_name  TEXT,
    phone_number  TEXT,
    sent          INTEGER DEFAULT 0,
    delivered     INTEGER DEFAULT 0,
    updated_at    TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE (date, waba_id)
);

CREATE INDEX IF NOT EXISTS idx_wa_msg_date    ON whatsapp_messages_daily (date);
CREATE INDEX IF NOT EXISTS idx_wa_msg_waba_id ON whatsapp_messages_daily (waba_id);

-- Custo (pricing_analytics, cobrança por mensagem) — cost_usd vem direto do
-- Meta; ptax_venda é a cotação do Bacen NO DIA do faturamento (não a de hoje),
-- cost_brl = cost_usd * ptax_venda já calculado na carga pra não recalcular toda hora.
ALTER TABLE whatsapp_messages_daily ADD COLUMN IF NOT EXISTS cost_usd    NUMERIC(12,4);
ALTER TABLE whatsapp_messages_daily ADD COLUMN IF NOT EXISTS ptax_venda  NUMERIC(10,4);
ALTER TABLE whatsapp_messages_daily ADD COLUMN IF NOT EXISTS cost_brl    NUMERIC(12,2);

-- cost_brl_iof = cost_brl com o IOF de compra internacional no cartão de
-- crédito já embutido (3,5%, Decreto 12.499/2025 — a cobrança do WhatsApp cai
-- direto na fatura do cartão da Aprova Sim, não é remessa via Unichat). É o
-- valor "real" que entra no Investimento Total do painel.
ALTER TABLE whatsapp_messages_daily ADD COLUMN IF NOT EXISTS cost_brl_iof NUMERIC(12,2);

-- Quebra por categoria de cobrança (pricing_analytics com dimensão
-- PRICING_CATEGORY) — SERVICE (janela de 24h aberta pelo lead, sempre
-- grátis), UTILITY, MARKETING, AUTHENTICATION, etc. Validado em 2026-09-01
-- batendo exato com o WhatsApp Manager oficial (Preços das mensagens).
CREATE TABLE IF NOT EXISTS whatsapp_pricing_category_daily (
    id            BIGSERIAL PRIMARY KEY,
    date          DATE NOT NULL,
    waba_id       TEXT NOT NULL,
    category      TEXT NOT NULL,           -- SERVICE | UTILITY | MARKETING | AUTHENTICATION | ...
    volume        INTEGER DEFAULT 0,
    cost_usd      NUMERIC(12,4),
    ptax_venda    NUMERIC(10,4),
    cost_brl      NUMERIC(12,2),
    cost_brl_iof  NUMERIC(12,2),           -- com IOF de 3,5% (compra internacional no cartão)
    updated_at    TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE (date, waba_id, category)
);

CREATE INDEX IF NOT EXISTS idx_wa_cat_date    ON whatsapp_pricing_category_daily (date);
CREATE INDEX IF NOT EXISTS idx_wa_cat_waba_id ON whatsapp_pricing_category_daily (waba_id);


-- ── WHATSAPP GRUPOS (via Sheets) — espelho fiel da planilha, sem cálculo
-- próprio ──────────────────────────────────────────────────────────────
-- O sendflow-analytics-poller calcula tudo (dedup por telefone, exclusão de
-- admin, entradas/saídas diárias) e escreve na planilha do Google Sheets.
-- etl/etl_sheets_contagem.py só LÊ essas células/colunas (config em
-- config/sheets_contagem.yaml) e grava aqui — nunca escreve no Sheets. O
-- Brabo Analytics não fala com a SendFlow nem com o Sheets na hora de
-- renderizar a página, só consulta estas duas tabelas.
CREATE TABLE IF NOT EXISTS whatsapp_sheets_resumo (
    id                  BIGSERIAL PRIMARY KEY,
    launch_code         TEXT NOT NULL,
    bloco               TEXT NOT NULL,  -- 'normal' | 'vip'
    total_grupos_cheios INTEGER,
    total_leads         INTEGER,        -- bruto (linha do export-leads, igual o Sheets)
    total_limpo         INTEGER,
    updated_at          TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE (launch_code, bloco)
);

-- Histórico diário — colunas A:D (Data2/Entradas/Saídas/Relação) e I:J
-- (Data/Leads no dia) da aba, mescladas por data. "Relação" não é gravada
-- aqui (é entradas − saídas, calculada na hora de exibir).
CREATE TABLE IF NOT EXISTS whatsapp_sheets_diario (
    id             BIGSERIAL PRIMARY KEY,
    date           DATE NOT NULL,
    launch_code    TEXT NOT NULL,
    bloco          TEXT NOT NULL,  -- 'normal' | 'vip'
    entradas       INTEGER,
    saidas         INTEGER,
    leads_no_dia   INTEGER,
    updated_at     TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE (date, launch_code, bloco)
);

CREATE INDEX IF NOT EXISTS idx_wa_sheets_diario_launch ON whatsapp_sheets_diario (launch_code, bloco);


-- ── INSTAGRAM — snapshot diário de perfil + posts (Graph API, contas próprias) ──
-- Contas configuradas em config/instagram_accounts.yaml. followers_count é uma
-- foto diária (a API não dá histórico retroativo de seguidores com o escopo
-- atual) — o gráfico de crescimento passa a existir a partir do dia que essa
-- tabela começou a ser alimentada.
CREATE TABLE IF NOT EXISTS instagram_profile_daily (
    id                   BIGSERIAL PRIMARY KEY,
    date                 DATE NOT NULL,
    ig_id                TEXT NOT NULL,
    username             TEXT,
    name                 TEXT,
    followers_count      INTEGER,
    media_count          INTEGER,
    biography            TEXT,
    profile_picture_url  TEXT,
    updated_at           TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE (date, ig_id)
);

CREATE INDEX IF NOT EXISTS idx_ig_profile_date  ON instagram_profile_daily (date);
CREATE INDEX IF NOT EXISTS idx_ig_profile_ig_id ON instagram_profile_daily (ig_id);

-- Posts recentes — like_count/comments_count são atualizados a cada rodada do
-- ETL (não são fotos históricas, refletem o valor mais recente lido).
-- reach/saved/shares/total_interactions exigem escopo instagram_manage_insights
-- (habilitado em 2026-08-27) — ficam NULL em posts sincronizados antes disso
-- até a próxima rodada do ETL atualizar.
CREATE TABLE IF NOT EXISTS instagram_media (
    media_id           TEXT PRIMARY KEY,
    ig_id              TEXT NOT NULL,
    media_type         TEXT,
    caption            TEXT,
    permalink          TEXT,
    thumbnail_url      TEXT,
    posted_at          TIMESTAMPTZ,
    like_count         INTEGER DEFAULT 0,
    comments_count     INTEGER DEFAULT 0,
    reach              INTEGER,
    saved              INTEGER,
    shares             INTEGER,
    total_interactions INTEGER,
    views              INTEGER,               -- vezes que o post foi reproduzido/exibido
    new_followers_from_post INTEGER,           -- metric "follows" — seguidores ganhos a partir desse post
    updated_at         TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_ig_media_ig_id    ON instagram_media (ig_id);
CREATE INDEX IF NOT EXISTS idx_ig_media_posted   ON instagram_media (posted_at);

-- Insights de conta por dia (alcance, profile views, contas engajadas, interações).
-- Escopo instagram_manage_insights. metric_type=time_series.
CREATE TABLE IF NOT EXISTS instagram_account_insights_daily (
    id                 BIGSERIAL PRIMARY KEY,
    date               DATE NOT NULL,
    ig_id              TEXT NOT NULL,
    reach              INTEGER,
    profile_views      INTEGER,
    accounts_engaged   INTEGER,
    total_interactions INTEGER,
    views_total        INTEGER,               -- so total do periodo padrao da API, sem historico diario
    updated_at         TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE (date, ig_id)
);

CREATE INDEX IF NOT EXISTS idx_ig_acct_insights_date  ON instagram_account_insights_daily (date);
CREATE INDEX IF NOT EXISTS idx_ig_acct_insights_ig_id ON instagram_account_insights_daily (ig_id);

-- Ganho líquido de seguidores por dia (metric follower_count, period=day).
-- A API só permite consultar os últimos 30 dias (rolling) — por isso é
-- importante já ir acumulando aqui pra não perder o que sai da janela.
CREATE TABLE IF NOT EXISTS instagram_follower_growth_daily (
    id             BIGSERIAL PRIMARY KEY,
    date           DATE NOT NULL,
    ig_id          TEXT NOT NULL,
    new_followers  INTEGER,
    updated_at     TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE (date, ig_id)
);

CREATE INDEX IF NOT EXISTS idx_ig_follower_growth_date  ON instagram_follower_growth_daily (date);
CREATE INDEX IF NOT EXISTS idx_ig_follower_growth_ig_id ON instagram_follower_growth_daily (ig_id);


-- ── FUNÇÕES DUMMY PARA TRIGGERS DE VENDAS ──────────────────────────────────
CREATE OR REPLACE FUNCTION processar_comissao_tmb()
RETURNS TRIGGER AS $$
BEGIN
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE OR REPLACE FUNCTION processar_comissao_hotmart()
RETURNS TRIGGER AS $$
BEGIN
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;


-- ── TABELAS OFICIAIS DE VENDAS ──────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS tmb_clean_oficial (
  pedido TEXT NOT NULL,
  produto TEXT NULL,
  oferta TEXT NULL,
  status TEXT NULL,
  data_efetivado TIMESTAMP WITHOUT TIME ZONE NULL,
  valor_liquido NUMERIC NULL,
  forma_pagamento TEXT NULL,
  nome_cliente TEXT NULL,
  email_cliente TEXT NULL,
  cpf_cliente TEXT NULL,
  telefone TEXT NULL,
  cidade TEXT NULL,
  estado TEXT NULL,
  utm_source TEXT NULL,
  utm_medium TEXT NULL,
  utm_campaign TEXT NULL,
  CONSTRAINT tmb_clean_oficial_pkey PRIMARY KEY (pedido)
) TABLESPACE pg_default;

-- Trigger TMB
DROP TRIGGER IF EXISTS trg_processar_tmb ON tmb_clean_oficial;
CREATE TRIGGER trg_processar_tmb
AFTER INSERT OR UPDATE ON tmb_clean_oficial
FOR EACH ROW EXECUTE FUNCTION processar_comissao_tmb();


CREATE TABLE IF NOT EXISTS hotmart_clean_oficial (
  codigo_da_transacao TEXT NOT NULL,
  status_da_transacao TEXT NULL,
  data_da_transacao TEXT NULL,
  confirmacao_do_pagamento TEXT NULL,
  produtor_a TEXT NULL,
  codigo_do_produto TEXT NULL,
  produto TEXT NULL,
  codigo_do_preco TEXT NULL,
  nome_deste_preco TEXT NULL,
  taxa_de_conversao_moeda_de_compra TEXT NULL,
  moeda_de_compra TEXT NULL,
  valor_de_compra_com_impostos TEXT NULL,
  impostos_locais_de_compra_taxa_de_parcelamento TEXT NULL,
  valor_de_compra_sem_impostos TEXT NULL,
  taxa_de_conversao_moeda_de_recebimento TEXT NULL,
  moeda_de_recebimento TEXT NULL,
  faturamento_bruto_sem_impostos TEXT NULL,
  faturamento_liquido TEXT NULL,
  venda_feita_como TEXT NULL,
  faturamento_liquido_do_a_produtor_a TEXT NULL,
  comissao_do_a_afiliado_a TEXT NULL,
  faturamento_do_a_coprodutor_a TEXT NULL,
  moeda_das_taxas TEXT NULL,
  taxa_de_processamento TEXT NULL,
  taxa_de_streaming TEXT NULL,
  outras_taxas TEXT NULL,
  nome_do_a_afiliado_a TEXT NULL,
  canal_usado_para_venda TEXT NULL,
  codigo_src TEXT NULL,
  codigo_sck TEXT NULL,
  metodo_de_pagamento TEXT NULL,
  tipo_de_cobranca TEXT NULL,
  quantidade_total_de_parcelas TEXT NULL,
  quantidade_de_cobrancas TEXT NULL,
  data_de_vencimento_vouchers TEXT NULL,
  codigo_de_cupom TEXT NULL,
  periodo_gratuito_trial TEXT NULL,
  quantidade_de_itens TEXT NULL,
  comprador_a TEXT NULL,
  email_do_a_comprador_a TEXT NULL,
  pais TEXT NULL,
  telefone TEXT NULL,
  documento TEXT NULL,
  codigo_postal TEXT NULL,
  cidade TEXT NULL,
  estado_provincia TEXT NULL,
  endereco TEXT NULL,
  bairro TEXT NULL,
  numero TEXT NULL,
  complemento TEXT NULL,
  instagram TEXT NULL,
  codigo_do_assinante TEXT NULL,
  tax_solutions TEXT NULL,
  tax_collected TEXT NULL,
  tax_jurisdiction TEXT NULL,
  ferramenta_de_venda TEXT NULL,
  transacao_do_produto_principal TEXT NULL,
  tipo_da_antecipacao_de_assinatura TEXT NULL,
  motivo_de_recusa_de_cartao TEXT NULL,
  imposto_sobre_servico_hotmart TEXT NULL,
  impostos_locais TEXT NULL,
  taxa_de_parcelamento TEXT NULL,
  valor_do_frete_bruto TEXT NULL,
  CONSTRAINT hotmart_clean_oficial_pkey PRIMARY KEY (codigo_da_transacao)
) TABLESPACE pg_default;

-- Trigger Hotmart
DROP TRIGGER IF EXISTS tr_processar_comissao_hotmart ON hotmart_clean_oficial;
CREATE TRIGGER tr_processar_comissao_hotmart
AFTER INSERT OR UPDATE OR DELETE ON hotmart_clean_oficial
FOR EACH ROW EXECUTE FUNCTION processar_comissao_hotmart();

-- Índices de performance para view_atribuicao (ROAS/vendas por criativo):
-- sem eles, toda leitura de Dashboard/Criativos/Vendas com cache frio fazia
-- table scan completo nas duas tabelas de vendas, que só crescem a cada
-- lançamento. Índices de expressão casam exatamente com lower(trim(email))
-- usado no JOIN/GROUP BY da view; não altera nenhum dado, só acelera leitura.
CREATE INDEX IF NOT EXISTS idx_hotmart_status ON hotmart_clean_oficial (status_da_transacao);
CREATE INDEX IF NOT EXISTS idx_hotmart_email  ON hotmart_clean_oficial (lower(trim(email_do_a_comprador_a)));
CREATE INDEX IF NOT EXISTS idx_tmb_status     ON tmb_clean_oficial (status);
CREATE INDEX IF NOT EXISTS idx_tmb_email      ON tmb_clean_oficial (lower(trim(email_cliente)));


-- ── DIMENSÃO LANÇAMENTOS ────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS dim_lancamentos (
    codigo       TEXT PRIMARY KEY,
    nome         TEXT NOT NULL,
    projeto      TEXT,
    data_inicio  DATE NOT NULL,
    data_fim     DATE NOT NULL,
    updated_at   TIMESTAMPTZ DEFAULT NOW()
);


-- ── COLUNAS E ÍNDICES OPERACIONAIS ──────────────────────────────────────────
ALTER TABLE meta_ads_daily ADD COLUMN IF NOT EXISTS lancamento_codigo TEXT;
-- landing_page_view do Meta: cliques no link que chegaram a disparar o PageView do pixel na LP.
ALTER TABLE meta_ads_daily ADD COLUMN IF NOT EXISTS landing_page_views INTEGER DEFAULT 0;

-- 23/10/26 — alcance, retenção e engajamento por anúncio/dia (pedido: "% que viu 50%" = viu 50% ÷ alcance).
-- SEM DEFAULT de propósito: linha antiga fica NULL (= não coletado), diferente de 0 (= coletado e zero).
-- Os leitores calculam % só sobre as linhas com alcance. `reach` é "pessoas únicas" do dia; somar dias/anúncios
-- conta a mesma pessoa mais de uma vez (a planilha de controle da pré-quali soma igual).
ALTER TABLE meta_ads_daily ADD COLUMN IF NOT EXISTS reach INTEGER;
ALTER TABLE meta_ads_daily ADD COLUMN IF NOT EXISTS video_avg_time_watched NUMERIC(8,2);  -- segundos, média do dia
ALTER TABLE meta_ads_daily ADD COLUMN IF NOT EXISTS video_views_30s INTEGER;
ALTER TABLE meta_ads_daily ADD COLUMN IF NOT EXISTS post_engagement INTEGER;
ALTER TABLE meta_ads_daily ADD COLUMN IF NOT EXISTS post_reactions INTEGER;
ALTER TABLE meta_ads_daily ADD COLUMN IF NOT EXISTS post_comments INTEGER;
ALTER TABLE meta_ads_daily ADD COLUMN IF NOT EXISTS post_shares INTEGER;
ALTER TABLE meta_ads_daily ADD COLUMN IF NOT EXISTS post_saves INTEGER;
-- LP de cada anúncio (link do criativo, normalizado sem query). Gravada pelo etl_meta_ads a cada
-- rodada; junta com meta_ads_daily.landing_page_views na seção "Carregamento da página" de /meta.
-- Último resultado da auditoria de cada LP (scripts/ads/auditar_lps.py --gravar). `dados` guarda o que
-- foi lido (form, tag, obrigado, GTM, pixels, PageSpeed, CrUX, boas práticas); `alertas`, a lista
-- de problemas. Lida pela página /landing-pages.
CREATE TABLE IF NOT EXISTS lp_auditoria (
    lancamento_codigo TEXT NOT NULL,
    url               TEXT NOT NULL,
    auditado_em       TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    ok                BOOLEAN NOT NULL,
    alertas           JSONB NOT NULL DEFAULT '[]',
    dados             JSONB NOT NULL DEFAULT '{}',
    PRIMARY KEY (lancamento_codigo, url)
);
CREATE TABLE IF NOT EXISTS ad_landing_pages (
    platform          TEXT NOT NULL,
    ad_id             TEXT NOT NULL,
    url               TEXT NOT NULL,
    lancamento_codigo TEXT,
    updated_at        TIMESTAMPTZ DEFAULT NOW(),
    PRIMARY KEY (platform, ad_id)
);
ALTER TABLE google_ads_daily ADD COLUMN IF NOT EXISTS lancamento_codigo TEXT;
ALTER TABLE leads ADD COLUMN IF NOT EXISTS lancamento_codigo TEXT;

-- idx_meta_lancamento / idx_google_lancamento removidos em 11/11/26: cobertos por idx_*_lancamento_date.
CREATE INDEX IF NOT EXISTS idx_leads_lancamento ON leads(lancamento_codigo);
-- leads: limpeza automática mais frequente (padrão 0,2 = só após ~825 mil linhas alteradas). 11/11/26.
ALTER TABLE leads SET (autovacuum_vacuum_scale_factor = 0.02, autovacuum_analyze_scale_factor = 0.02);

-- 09/11/26 — alinhado ao banco de produção (docs/historico/REVISAO_TABELAS_ADS_2026-11-09.md).
-- Conta de anúncio de origem do Google (GOOGLE_ADS_CUSTOMER_ID, só dígitos) — par do
-- meta_ads_daily.account_id. TEXT porque é identificador, não número.
ALTER TABLE google_ads_daily ADD COLUMN IF NOT EXISTS customer_id TEXT;
-- Os índices mais usados das duas tabelas (lançamento+data: leitura de período; lançamento+conta:
-- filtro por responsável). Existiam no banco mas não aqui — um banco recriado ficaria sem eles.
-- Em banco já em uso, preferir CONCURRENTLY (etl/indexes_performance.sql) para não travar escrita.
CREATE INDEX IF NOT EXISTS idx_meta_lancamento_date   ON meta_ads_daily   (lancamento_codigo, date);
CREATE INDEX IF NOT EXISTS idx_google_lancamento_date ON google_ads_daily (lancamento_codigo, date);
CREATE INDEX IF NOT EXISTS idx_meta_conta   ON meta_ads_daily   (lancamento_codigo, account_id);
CREATE INDEX IF NOT EXISTS idx_google_conta ON google_ads_daily (lancamento_codigo, customer_id);

ALTER TABLE meta_ads_daily DROP CONSTRAINT IF EXISTS meta_ads_daily_ad_id_date_key;
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'meta_ads_daily_ad_id_date_lancamento_key'
    ) THEN
        ALTER TABLE meta_ads_daily
        ADD CONSTRAINT meta_ads_daily_ad_id_date_lancamento_key
        UNIQUE (ad_id, date, lancamento_codigo);
    END IF;
END $$;

ALTER TABLE google_ads_daily DROP CONSTRAINT IF EXISTS google_ads_daily_ad_id_date_key;
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'google_ads_daily_ad_id_date_lancamento_key'
    ) THEN
        ALTER TABLE google_ads_daily
        ADD CONSTRAINT google_ads_daily_ad_id_date_lancamento_key
        UNIQUE (ad_id, date, lancamento_codigo);
    END IF;
END $$;


-- ════════════════════════════════════════════════════════════════════════════
-- DROPS DE VIEWS ANTIGAS (evita conflito ao alterar a assinatura de colunas)
-- ════════════════════════════════════════════════════════════════════════════
DROP VIEW IF EXISTS view_atribuicao CASCADE;
DROP VIEW IF EXISTS view_investimento_total_por_ad CASCADE;
DROP VIEW IF EXISTS view_meta_performance_criativos CASCADE;
DROP VIEW IF EXISTS view_google_performance_criativos CASCADE;
DROP VIEW IF EXISTS view_meta_spend_por_ad CASCADE;
DROP VIEW IF EXISTS view_google_spend_por_ad CASCADE;


-- ════════════════════════════════════════════════════════════════════════════
-- VIEWS DE SPEND — fontes de mídia agregadas por código de anúncio (ADXXX)
-- ════════════════════════════════════════════════════════════════════════════

CREATE OR REPLACE VIEW view_meta_spend_por_ad AS
SELECT
    upper(regexp_replace(ad_name, '^(AD\d+).*', '\1'))  AS ad_code,
    ad_name,
    lancamento_codigo,
    SUM(spend)       AS investimento,
    SUM(impressions) AS impressoes,
    SUM(clicks)      AS cliques,
    SUM(leads)       AS leads_pixel
FROM meta_ads_daily
GROUP BY ad_name, lancamento_codigo;


CREATE OR REPLACE VIEW view_google_spend_por_ad AS
SELECT
    upper(regexp_replace(ad_name, '^(AD\d+).*', '\1'))  AS ad_code,
    ad_name,
    lancamento_codigo,
    SUM(cost)        AS investimento,
    SUM(impressions) AS impressoes,
    SUM(clicks)      AS cliques,
    SUM(conversions) AS conversoes
FROM google_ads_daily
GROUP BY ad_name, lancamento_codigo;


CREATE OR REPLACE VIEW view_meta_performance_criativos AS
SELECT
    upper(regexp_replace(ad_name, '^(AD\d+).*', '\1'))  AS ad_code,
    ad_name,
    lancamento_codigo,
    SUM(spend)                                          AS investimento,
    SUM(impressions)                                    AS impressoes,
    SUM(clicks)                                         AS cliques_todos,
    SUM(outbound_clicks)                                AS cliques_site,
    SUM(leads)                                          AS leads_pixel,
    SUM(video_views_3s)                                 AS views_3s,
    SUM(video_thruplays)                                AS thruplays,
    SUM(video_views_25)                                 AS views_25,
    SUM(video_views_50)                                 AS views_50,
    SUM(video_views_75)                                 AS views_75,
    SUM(video_views_100)                                AS views_100,
    -- Métricas de Performance de Vídeo
    CASE WHEN SUM(video_views_3s) > 0 
         THEN SUM(spend) / SUM(video_views_3s) 
         ELSE 0 END                                     AS cpv_3s,
    CASE WHEN SUM(impressions) > 0 
         THEN CAST(SUM(video_views_3s) AS NUMERIC) / SUM(impressions) 
         ELSE 0 END                                     AS hook_rate, -- Taxa de Gancho (3s/Imp)
    CASE WHEN SUM(video_views_3s) > 0 
         THEN CAST(SUM(video_thruplays) AS NUMERIC) / SUM(video_views_3s) 
         ELSE 0 END                                     AS hold_rate -- Taxa de Retenção (Thruplay/3s)
FROM meta_ads_daily
GROUP BY ad_name, lancamento_codigo;


CREATE OR REPLACE VIEW view_google_performance_criativos AS
SELECT
    upper(regexp_replace(ad_name, '^(AD\d+).*', '\1'))  AS ad_code,
    ad_name,
    lancamento_codigo,
    SUM(cost)                                           AS investimento,
    SUM(impressions)                                    AS impressoes,
    SUM(clicks)                                         AS cliques,
    SUM(conversions)                                    AS conversoes_pixel,
    SUM(video_views)                                    AS video_views,
    SUM(video_views_25)                                 AS views_25,
    SUM(video_views_50)                                 AS views_50,
    SUM(video_views_75)                                 AS views_75,
    SUM(video_views_100)                                AS views_100,
    -- Métricas de Performance de Vídeo
    CASE WHEN SUM(video_views) > 0 
         THEN SUM(cost) / SUM(video_views) 
         ELSE 0 END                                     AS cpv,
    CASE WHEN SUM(impressions) > 0 
         THEN CAST(SUM(video_views) AS NUMERIC) / SUM(impressions) 
         ELSE 0 END                                     AS hook_rate, -- Taxa de Gancho
    CASE WHEN SUM(video_views) > 0 
         THEN CAST(SUM(video_views_100) AS NUMERIC) / SUM(video_views) 
         ELSE 0 END                                     AS completion_rate -- Taxa de Conclusão (100%/Views)
FROM google_ads_daily
GROUP BY ad_name, lancamento_codigo;


CREATE OR REPLACE VIEW view_investimento_total_por_ad AS
SELECT
    COALESCE(m.ad_code, g.ad_code) AS ad_code,
    COALESCE(m.lancamento_codigo, g.lancamento_codigo) AS lancamento_codigo,
    COALESCE(m.investimento, 0)    AS investimento_meta,
    COALESCE(g.investimento, 0)    AS investimento_google,
    COALESCE(m.investimento, 0) + COALESCE(g.investimento, 0) AS investimento_total
FROM view_meta_spend_por_ad    m
FULL OUTER JOIN view_google_spend_por_ad g USING (ad_code, lancamento_codigo);

-- ── COPY × PERFORMANCE — so o lado de midia ────────────────────────────────
-- Junta a transcricao canonica de cada ADxxx com gasto e metricas de video.
-- VENDAS NAO ENTRAM AQUI DE PROPOSITO: moram no banco operacional
-- (hotmart_clean_oficial/tmb_clean_oficial) e view_atribuicao subestima
-- gravemente (43 vs 2502 no PI-AGO-26). A pagina junta vendas em Python, via
-- frontend/services/criativos.py::_creative_overview, como o resto do sistema.
CREATE OR REPLACE VIEW view_copy_performance AS
SELECT t.lancamento_codigo,
       t.ad_code,
       t.ad_name,
       t.roteiro_hash,
       t.fonte_tipo,
       t.hook_confiavel,
       t.duracao_seg,
       t.n_palavras,
       COALESCE(i.investimento_meta, 0)    AS investimento_meta,
       COALESCE(i.investimento_google, 0)  AS investimento_google,
       COALESCE(i.investimento_total, 0)   AS investimento_total,
       m.impressoes      AS meta_impressoes,
       m.views_3s        AS meta_views_3s,
       m.thruplays       AS meta_thruplays,
       m.views_25        AS meta_views_25,
       m.views_50        AS meta_views_50,
       m.views_75        AS meta_views_75,
       m.views_100       AS meta_views_100,
       m.hook_rate       AS meta_hook_rate,
       m.hold_rate       AS meta_hold_rate,
       m.leads_pixel     AS meta_leads_pixel,
       g.impressoes      AS google_impressoes,
       g.video_views     AS google_views,
       g.views_100       AS google_views_100,
       g.hook_rate       AS google_hook_rate,
       g.completion_rate AS google_completion_rate
FROM   ad_transcricoes t
LEFT   JOIN view_investimento_total_por_ad    i USING (ad_code, lancamento_codigo)
LEFT   JOIN view_meta_performance_criativos   m USING (ad_code, lancamento_codigo)
LEFT   JOIN view_google_performance_criativos g USING (ad_code, lancamento_codigo)
WHERE  t.is_canonica;


-- ════════════════════════════════════════════════════════════════════════════
-- VIEW PRINCIPAL DE ATRIBUIÇÃO (LEAD → VENDA → ROAS)
-- ════════════════════════════════════════════════════════════════════════════

CREATE OR REPLACE VIEW view_atribuicao AS
WITH

-- Extrai código ADXXX do campo de anúncio (utm_term nas UTMs novas, utm_content nas antigas)
leads_por_ad AS (
    SELECT
        upper(regexp_replace(
            COALESCE(NULLIF(l.utm_term, ''), NULLIF(l.utm_content, '')),
            '^(AD\d+).*', '\1'
        )) AS ad_code,
        COALESCE(NULLIF(l.utm_term, ''), NULLIF(l.utm_content, '')) AS utm_ad_name,
        l.email,
        l.created_at,
        l.lancamento_codigo,
        dl.projeto
    FROM leads l
    LEFT JOIN dim_lancamentos dl ON dl.codigo = l.lancamento_codigo
    WHERE (l.utm_content IS NOT NULL AND l.utm_content <> '')
       OR (l.utm_term    IS NOT NULL AND l.utm_term    <> '')
),

-- Vendas Hotmart por lead e projeto
vendas_hotmart AS (
    SELECT
        lower(trim(email_do_a_comprador_a))  AS email,
        CASE 
            WHEN produto ILIKE '%inss%' THEN 'INSS'
            WHEN (produto ILIKE '%tj%' OR produto ILIKE '%tjsp%') THEN 'TJ'
            WHEN (produto ILIKE '%bb%' OR produto ILIKE '%banco do brasil%' OR produto ILIKE '%bbsa%') THEN 'BB'
            ELSE 'OUTRO'
        END AS projeto_venda,
        SUM(CAST(NULLIF(faturamento_liquido, '') AS NUMERIC)) AS faturamento,
        COUNT(*)            AS transacoes
    FROM hotmart_clean_oficial
    WHERE status_da_transacao IN ('Completa', 'Aprovada', 'Paga', 'Completo', 'Aprovado', 'Pago', 'approved', 'complete', 'Completo')
    GROUP BY 1, 2
),

-- Vendas TMB por lead e projeto
vendas_tmb AS (
    SELECT
        lower(trim(email_cliente))  AS email,
        CASE 
            WHEN produto ILIKE '%inss%' THEN 'INSS'
            WHEN (produto ILIKE '%tj%' OR produto ILIKE '%tjsp%') THEN 'TJ'
            WHEN (produto ILIKE '%bb%' OR produto ILIKE '%banco do brasil%' OR produto ILIKE '%bbsa%') THEN 'BB'
            ELSE 'OUTRO'
        END AS projeto_venda,
        SUM(valor_liquido)          AS faturamento,
        COUNT(*)            AS transacoes
    FROM tmb_clean_oficial
    WHERE status IN ('Vigente', 'Efetivado', 'Pago', 'Em dia', 'Integralizado', 'Aprovado', 'Concluido', 'Active')
    GROUP BY 1, 2
)

SELECT
    l.ad_code,
    l.utm_ad_name                                                           AS ad_name,
    l.lancamento_codigo,
    COUNT(DISTINCT l.email)                                                 AS leads,
    COUNT(DISTINCT CASE WHEN (h.email IS NOT NULL OR t.email IS NOT NULL)
                        THEN l.email END)                                   AS vendas,
    COALESCE(SUM(h.faturamento), 0) + COALESCE(SUM(t.faturamento), 0)      AS faturamento_total,
    sp.investimento_total,
    CASE
        WHEN sp.investimento_total > 0
        THEN (COALESCE(SUM(h.faturamento), 0) + COALESCE(SUM(t.faturamento), 0))
             / sp.investimento_total
        ELSE NULL
    END                                                                     AS roas,
    CASE
        WHEN COUNT(DISTINCT CASE WHEN (h.email IS NOT NULL OR t.email IS NOT NULL)
                                 THEN l.email END) > 0
        THEN sp.investimento_total
             / NULLIF(COUNT(DISTINCT CASE WHEN (h.email IS NOT NULL OR t.email IS NOT NULL)
                                          THEN l.email END), 0)
        ELSE NULL
    END                                                                     AS cpa
FROM leads_por_ad l
LEFT JOIN vendas_hotmart h  ON h.email = lower(trim(l.email)) AND h.projeto_venda = l.projeto
LEFT JOIN vendas_tmb     t  ON t.email = lower(trim(l.email)) AND t.projeto_venda = l.projeto
LEFT JOIN view_investimento_total_por_ad sp ON sp.ad_code = l.ad_code AND sp.lancamento_codigo = l.lancamento_codigo
GROUP BY l.ad_code, l.utm_ad_name, l.lancamento_codigo, sp.investimento_total;

-- ════════════════════════════════════════════════════════════════════════════
-- ATRIBUIÇÃO POR PÚBLICO (LEAD → VENDA por conjunto de anúncios)
-- Na UTM padrão nova (utm_term = ADxxx), o utm_content carrega o NOME DO
-- CONJUNTO/PÚBLICO (grupos 00-06 do cascateamento). Esta view só considera
-- leads dessa era (utm_term preenchido) — em lançamentos antigos o
-- utm_content carregava o nome do anúncio e não representa público.
-- ════════════════════════════════════════════════════════════════════════════

CREATE OR REPLACE VIEW view_atribuicao_publicos AS
WITH

leads_por_publico AS (
    SELECT
        NULLIF(l.utm_content, '') AS publico,
        CASE
            WHEN l.utm_source ILIKE '%google%' OR l.utm_source ILIKE '%youtube%' THEN 'google'
            WHEN l.utm_source ILIKE '%facebook%' OR l.utm_source ILIKE '%meta%'
                 OR l.utm_source ILIKE '%ig%' OR l.utm_source ILIKE '%instagram%' THEN 'meta'
            ELSE 'outro'
        END AS fonte,
        l.email,
        l.lancamento_codigo,
        dl.projeto
    FROM leads l
    LEFT JOIN dim_lancamentos dl ON dl.codigo = l.lancamento_codigo
    WHERE l.utm_term    IS NOT NULL AND l.utm_term    <> ''
      AND l.utm_content IS NOT NULL AND l.utm_content <> ''
),

vendas_hotmart AS (
    SELECT
        lower(trim(email_do_a_comprador_a))  AS email,
        CASE
            WHEN produto ILIKE '%inss%' THEN 'INSS'
            WHEN (produto ILIKE '%tj%' OR produto ILIKE '%tjsp%') THEN 'TJ'
            WHEN (produto ILIKE '%bb%' OR produto ILIKE '%banco do brasil%' OR produto ILIKE '%bbsa%') THEN 'BB'
            ELSE 'OUTRO'
        END AS projeto_venda,
        SUM(CAST(NULLIF(faturamento_liquido, '') AS NUMERIC)) AS faturamento,
        COUNT(*)            AS transacoes
    FROM hotmart_clean_oficial
    WHERE status_da_transacao IN ('Completa', 'Aprovada', 'Paga', 'Completo', 'Aprovado', 'Pago', 'approved', 'complete', 'Completo')
    GROUP BY 1, 2
),

vendas_tmb AS (
    SELECT
        lower(trim(email_cliente))  AS email,
        CASE
            WHEN produto ILIKE '%inss%' THEN 'INSS'
            WHEN (produto ILIKE '%tj%' OR produto ILIKE '%tjsp%') THEN 'TJ'
            WHEN (produto ILIKE '%bb%' OR produto ILIKE '%banco do brasil%' OR produto ILIKE '%bbsa%') THEN 'BB'
            ELSE 'OUTRO'
        END AS projeto_venda,
        SUM(valor_liquido)          AS faturamento,
        COUNT(*)            AS transacoes
    FROM tmb_clean_oficial
    WHERE status IN ('Vigente', 'Efetivado', 'Pago', 'Em dia', 'Integralizado', 'Aprovado', 'Concluido', 'Active')
    GROUP BY 1, 2
)

SELECT
    l.publico,
    l.fonte,
    l.lancamento_codigo,
    COUNT(DISTINCT l.email)                                                 AS leads,
    COUNT(DISTINCT CASE WHEN (h.email IS NOT NULL OR t.email IS NOT NULL)
                        THEN l.email END)                                   AS vendas,
    COALESCE(SUM(h.faturamento), 0) + COALESCE(SUM(t.faturamento), 0)      AS faturamento_total
FROM leads_por_publico l
LEFT JOIN vendas_hotmart h  ON h.email = lower(trim(l.email)) AND h.projeto_venda = l.projeto
LEFT JOIN vendas_tmb     t  ON t.email = lower(trim(l.email)) AND t.projeto_venda = l.projeto
GROUP BY l.publico, l.fonte, l.lancamento_codigo;

-- Versão materializada (o frontend lê desta; refresh horário via etl/refresh_views.py)
-- CREATE MATERIALIZED VIEW mv_atribuicao_publicos AS SELECT * FROM view_atribuicao_publicos;
-- CREATE UNIQUE INDEX idx_mv_atrib_pub ON mv_atribuicao_publicos (lancamento_codigo, fonte, publico);


-- -- TABELA DE PÚBLICOS GOOGLE ADS -------------------------------------------

CREATE TABLE IF NOT EXISTS google_ads_audiences_daily (
    id              BIGSERIAL PRIMARY KEY,
    date            DATE    NOT NULL,
    audience_name   TEXT    NOT NULL,
    ad_group_name   TEXT,
    campaign_name   TEXT,
    impressions     INTEGER      DEFAULT 0,
    clicks          INTEGER      DEFAULT 0,
    cost            NUMERIC(12,2) DEFAULT 0,
    conversions     NUMERIC(10,2) DEFAULT 0,
    lancamento_codigo TEXT,
    customer_id     TEXT,
    updated_at      TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE (audience_name, campaign_name, date, lancamento_codigo)
);

ALTER TABLE google_ads_audiences_daily ADD COLUMN IF NOT EXISTS ad_group_name TEXT;

CREATE INDEX IF NOT EXISTS idx_ga_aud_date ON google_ads_audiences_daily (date);
CREATE INDEX IF NOT EXISTS idx_ga_aud_lancamento ON google_ads_audiences_daily (lancamento_codigo);

-- -- TABELAS DE DEMOGRAFIA (GOOGLE E META) -----------------------------------

CREATE TABLE IF NOT EXISTS google_ads_demographics_daily (
    id              BIGSERIAL PRIMARY KEY,
    date            DATE    NOT NULL,
    demographic_type TEXT    NOT NULL,
    demographic_value TEXT   NOT NULL,
    campaign_name   TEXT,
    impressions     INTEGER      DEFAULT 0,
    clicks          INTEGER      DEFAULT 0,
    cost            NUMERIC(12,2) DEFAULT 0,
    conversions     NUMERIC(10,2) DEFAULT 0,
    lancamento_codigo TEXT,
    -- Conta de anúncio de origem (GOOGLE_ADS_CUSTOMER_ID, só dígitos). TEXT pelo
    -- mesmo motivo de google_ads_daily.customer_id: é identificador, não número.
    customer_id     TEXT,
    updated_at      TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE (demographic_type, demographic_value, campaign_name, date, lancamento_codigo)
);

CREATE INDEX IF NOT EXISTS idx_ga_demo_date ON google_ads_demographics_daily (date);
CREATE INDEX IF NOT EXISTS idx_ga_demo_lancamento ON google_ads_demographics_daily (lancamento_codigo);

CREATE TABLE IF NOT EXISTS meta_ads_demographics_daily (
    id              BIGSERIAL PRIMARY KEY,
    date            DATE    NOT NULL,
    age             TEXT,
    gender          TEXT,
    campaign_name   TEXT,
    impressions     INTEGER      DEFAULT 0,
    clicks          INTEGER      DEFAULT 0,
    cost            NUMERIC(12,2) DEFAULT 0,
    leads           INTEGER      DEFAULT 0,
    lancamento_codigo TEXT,
    updated_at      TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE (age, gender, campaign_name, date, lancamento_codigo)
);

CREATE INDEX IF NOT EXISTS idx_ma_demo_date ON meta_ads_demographics_daily (date);
CREATE INDEX IF NOT EXISTS idx_ma_demo_lancamento ON meta_ads_demographics_daily (lancamento_codigo);

-- ── META ADS — performance por região (estado) ────────────────────────────
-- A API de Insights do Meta só devolve breakdown de estado ("region"), não
-- de cidade — por isso não existe coluna de cidade aqui.
CREATE TABLE IF NOT EXISTS meta_ads_region_daily (
    id              BIGSERIAL PRIMARY KEY,
    date            DATE    NOT NULL,
    region          TEXT    NOT NULL,
    campaign_name   TEXT,
    impressions     INTEGER      DEFAULT 0,
    clicks          INTEGER      DEFAULT 0,
    cost            NUMERIC(12,2) DEFAULT 0,
    leads           INTEGER      DEFAULT 0,
    lancamento_codigo TEXT,
    updated_at      TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE (region, campaign_name, date, lancamento_codigo)
);

CREATE INDEX IF NOT EXISTS idx_ma_region_date ON meta_ads_region_daily (date);
CREATE INDEX IF NOT EXISTS idx_ma_region_lancamento ON meta_ads_region_daily (lancamento_codigo);

-- ── ETL Run History ────────────────────────────────────────────────────────────
-- ─────────────────────────────────────────────────────────────────────────────
-- YouTube Analytics por aula
-- ─────────────────────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS youtube_aulas_stats (
    id               BIGSERIAL    PRIMARY KEY,
    launch_code      TEXT         NOT NULL,
    video_id         TEXT         NOT NULL,
    aula_num         INTEGER,
    titulo           TEXT,
    published_at     TIMESTAMPTZ,
    duration_sec     INTEGER      DEFAULT 0,
    views_total      BIGINT       DEFAULT 0,
    views_live       BIGINT       DEFAULT 0,
    views_replay     BIGINT       DEFAULT 0,
    likes            INTEGER      DEFAULT 0,
    comments         INTEGER      DEFAULT 0,
    watch_time_min   FLOAT        DEFAULT 0,
    avg_view_dur_sec FLOAT        DEFAULT 0,
    avg_view_pct     FLOAT        DEFAULT 0,
    peak_concurrent  INTEGER      DEFAULT 0,
    fetched_at       TIMESTAMPTZ  DEFAULT NOW(),
    UNIQUE(launch_code, video_id)
);

CREATE INDEX IF NOT EXISTS idx_yt_aulas_launch ON youtube_aulas_stats (launch_code, aula_num);

-- Campos que so existem no relatorio pos-transmissao do YouTube Studio (nao
-- vem da API): quantos ficaram ate o fim, chat e reacoes ao vivo. `fonte`
-- distingue o que veio da API do que foi ingerido de CSV exportado a mao.
ALTER TABLE youtube_aulas_stats ADD COLUMN IF NOT EXISTS viewers_fim  INTEGER DEFAULT 0;
ALTER TABLE youtube_aulas_stats ADD COLUMN IF NOT EXISTS chat_msgs    BIGINT  DEFAULT 0;
ALTER TABLE youtube_aulas_stats ADD COLUMN IF NOT EXISTS reacoes      BIGINT  DEFAULT 0;
ALTER TABLE youtube_aulas_stats ADD COLUMN IF NOT EXISTS fonte        TEXT    DEFAULT 'api';

-- ─────────────────────────────────────────────────────────────────────────────
-- Curva minuto a minuto da transmissao ao vivo. Uma linha por (lancamento,
-- aula, posicao em segundos). simultaneos/media_simult: etl_youtube_analytics.py
-- (Analytics API, livestreamPosition) ou o "liveViewership_*.csv" do Studio
-- (etl_youtube_csv.py). chat_msgs: youtube_live_chat.py, capturado durante a
-- live, ou o CSV. reacoes: so o CSV.
-- ─────────────────────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS youtube_live_curva (
    launch_code   TEXT    NOT NULL,
    aula_num      INTEGER NOT NULL,
    posicao_seg   INTEGER NOT NULL,
    simultaneos   INTEGER DEFAULT 0,
    media_simult  INTEGER DEFAULT 0,
    chat_msgs     INTEGER DEFAULT 0,
    envolvimentos INTEGER DEFAULT 0,
    reacoes       INTEGER DEFAULT 0,
    PRIMARY KEY (launch_code, aula_num, posicao_seg)
);

CREATE INDEX IF NOT EXISTS idx_yt_curva_launch ON youtube_live_curva (launch_code, aula_num, posicao_seg);

-- Relatorio "Conteudo" do Studio: recorte por periodo (impressoes de miniatura,
-- CTR, views e watch time DAQUELE intervalo — nao o total do video).
-- visualizacoes_video vem do relatorio de RETENCAO, que mede o video (replay
-- incluido) e nao a transmissao: na Aula 3 do PI-AGO-26 ele da menos views que
-- o pico simultaneo ao vivo. Nao e "quantas pessoas assistiram a aula".
ALTER TABLE youtube_aulas_stats ADD COLUMN IF NOT EXISTS visualizacoes_video BIGINT DEFAULT 0;
ALTER TABLE youtube_aulas_stats ADD COLUMN IF NOT EXISTS retencao_ini        DATE;
ALTER TABLE youtube_aulas_stats ADD COLUMN IF NOT EXISTS retencao_fim        DATE;
ALTER TABLE youtube_aulas_stats ADD COLUMN IF NOT EXISTS impressoes          BIGINT DEFAULT 0;
ALTER TABLE youtube_aulas_stats ADD COLUMN IF NOT EXISTS ctr_thumb           DOUBLE PRECISION DEFAULT 0;
ALTER TABLE youtube_aulas_stats ADD COLUMN IF NOT EXISTS periodo_ini         DATE;
ALTER TABLE youtube_aulas_stats ADD COLUMN IF NOT EXISTS periodo_fim         DATE;
ALTER TABLE youtube_aulas_stats ADD COLUMN IF NOT EXISTS views_periodo       BIGINT DEFAULT 0;
ALTER TABLE youtube_aulas_stats ADD COLUMN IF NOT EXISTS watch_periodo_h     DOUBLE PRECISION DEFAULT 0;

-- ─────────────────────────────────────────────────────────────────────────────
-- Retencao do video por posicao (0-100% do video), do export "Retencao de
-- publico" do Studio. `segmento` guarda o corte: todos, organicos, inscrito,
-- nao_inscrito, novo, recorrente, casual, frequente, anuncio_pulavel,
-- anuncio_discovery. Populada por etl_youtube_csv.py.
-- ─────────────────────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS youtube_video_retencao (
    launch_code   TEXT    NOT NULL,
    aula_num      INTEGER NOT NULL,
    segmento      TEXT    NOT NULL,
    posicao_pct   INTEGER NOT NULL,
    retencao_pct  DOUBLE PRECISION DEFAULT 0,
    vs_outros_pct DOUBLE PRECISION,
    PRIMARY KEY (launch_code, aula_num, segmento, posicao_pct)
);

CREATE INDEX IF NOT EXISTS idx_yt_ret_launch ON youtube_video_retencao (launch_code, aula_num, segmento);

-- Quantos comecaram/pararam de assistir em cada posicao do video ("Atividade
-- detalhada"). A posicao 0 de `comecaram` e o total de espectadores do video.
CREATE TABLE IF NOT EXISTS youtube_video_atividade (
    launch_code     TEXT    NOT NULL,
    aula_num        INTEGER NOT NULL,
    posicao_pct     INTEGER NOT NULL,
    comecaram       BIGINT DEFAULT 0,
    pararam         BIGINT DEFAULT 0,
    vezes_assistido BIGINT DEFAULT 0,
    PRIMARY KEY (launch_code, aula_num, posicao_pct)
);

CREATE TABLE IF NOT EXISTS etl_runs (
    id              BIGSERIAL PRIMARY KEY,
    source          TEXT        NOT NULL,
    started_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    finished_at     TIMESTAMPTZ,
    status          TEXT        NOT NULL DEFAULT 'running',
    rows_upserted   INTEGER,
    error_message   TEXT,
    CONSTRAINT etl_runs_status_check CHECK (status IN ('running', 'ok', 'error'))
);

CREATE INDEX IF NOT EXISTS idx_etl_runs_source ON etl_runs (source, finished_at DESC);

-- ─────────────────────────────────────────────────────────────────────────────
-- GA4 (Google Analytics Data API) — sessoes/usuarios por dia x propriedade x
-- fonte/midia/campanha x utm_term (ADxxx) x landing page. Populada por etl_ga4.py.
-- ─────────────────────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS ga4_daily (
  date DATE NOT NULL,
  property_id TEXT NOT NULL,
  property_name TEXT,
  hostname TEXT,
  source TEXT,
  medium TEXT,
  campaign TEXT,
  utm_term TEXT,
  landing_page TEXT,
  lancamento_codigo TEXT,
  sessions BIGINT DEFAULT 0,
  users BIGINT DEFAULT 0,
  engaged_sessions BIGINT DEFAULT 0,
  key_events DOUBLE PRECISION DEFAULT 0,
  avg_session_duration DOUBLE PRECISION DEFAULT 0,
  updated_at TIMESTAMPTZ DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_ga4_daily_date ON ga4_daily(date);
CREATE INDEX IF NOT EXISTS idx_ga4_daily_launch ON ga4_daily(lancamento_codigo);
CREATE INDEX IF NOT EXISTS idx_ga4_daily_property ON ga4_daily(property_id);

-- ─────────────────────────────────────────────────────────────────────────────
-- Snapshot pré-calculado do /debriefing (frontend/db_readers/debriefing_snapshot.py)
-- Gravado pelo aquecimento do dashboard (boot + após cada rodada do ETL);
-- a página lê uma linha e renderiza, sem recomputar tudo no cache frio.
-- ─────────────────────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS debriefing_snapshot (
    lancamento_codigo TEXT PRIMARY KEY,
    payload           JSONB NOT NULL,
    computed_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
    duration_ms       INTEGER
);

-- ── Eventos de tráfego ────────────────────────────────────────────────────────
-- Índice legível por máquina do que foi FEITO (o diário em markdown continua
-- sendo a narrativa legível por gente). Existe pra permitir cruzar ação com
-- métrica: o diário tem a data e o escopo, meta_ads_daily/google_ads_daily têm
-- o resultado. Sem isso o cruzamento depende de parsear título de markdown.
--
-- `escopo` cobre os três mundos com o mesmo vocabulário de lancamento_codigo:
-- lancamento (PES-SET-26), perpetuo (PERPETUO-PMQ-TJSP), distribuicao
-- (DISTRIBUICAO-IVAN-NETO).
CREATE TABLE IF NOT EXISTS eventos_trafego (
    id           BIGSERIAL PRIMARY KEY,
    chave        TEXT NOT NULL UNIQUE,   -- codigo + hash do titulo: reimportar nao duplica
    data         DATE NOT NULL,
    escopo       TEXT NOT NULL,          -- lancamento | perpetuo | distribuicao
    codigo       TEXT NOT NULL,          -- mesmo vocabulario de lancamento_codigo
    produto      TEXT,                   -- PBB | PES | PI | PERPETUO
    expert       TEXT,                   -- Felipe Graton | Ivan Neto | Mateus Andrade
    plataforma   TEXT,                   -- meta | google | ambas | outro
    tipo         TEXT,                   -- orcamento | cpa | publico | criativo |
                                         -- estrutura | pausa | ativacao | analise | outro
    titulo       TEXT NOT NULL,
    campanhas    TEXT[],                 -- nomes/padroes afetados, quando identificaveis
    regra        TEXT,                   -- ID da regra aplicada (ORC-2, META-3...)
    resultado    TEXT,                   -- texto escrito por GENTE: o que aconteceu por causa da acao
    contexto_metrica TEXT,               -- medido por scripts/eventos.py --medir: variacao das
                                         -- metricas na janela. E contexto, NAO prova de causa.
    fonte        TEXT,                   -- caminho do .md de origem
    criado_em    TIMESTAMPTZ DEFAULT NOW(),
    atualizado_em TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_eventos_codigo_data ON eventos_trafego (codigo, data);
CREATE INDEX IF NOT EXISTS idx_eventos_data        ON eventos_trafego (data);
CREATE INDEX IF NOT EXISTS idx_eventos_escopo      ON eventos_trafego (escopo, data);


-- ── PRINTS DAS LANDING PAGES — captura própria, substitui o thum.io ────────
-- Guarda os bytes do print da LP (página inteira, renderizada em viewport
-- desktop). Antes a miniatura vinha do thum.io, serviço público: sem controle
-- de quando renderiza, versão responsiva por padrão e uma ida à rede a cada
-- carregamento. Populada por scripts/capturar_lps.py, servida por
-- /api/lp-screenshot/{landing_page}.
-- landing_page é chave sozinha porque o path sempre carrega o código do
-- lançamento (ex: /projeto-escrevente-pes-set-26-v7), então não colide entre
-- lançamentos nem entre produtos.
CREATE TABLE IF NOT EXISTS lp_screenshots (
    landing_page      TEXT PRIMARY KEY,
    url               TEXT NOT NULL,
    lancamento_codigo TEXT,
    content_type      TEXT NOT NULL DEFAULT 'image/jpeg',
    image_data        BYTEA NOT NULL,
    largura           INT,
    altura            INT,
    bytes             INT,
    capturado_em      TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_lp_screenshots_lancamento ON lp_screenshots (lancamento_codigo);

-- ─────────────────────────────────────────────────────────────────────────────
-- atribuicao_congelada — trava da atribuição por lançamento
--
-- `leads` tem UMA linha por contato, com um `lancamento_codigo` só. Quando a
-- pessoa se cadastra num lançamento novo, a linha é reescrita e o lançamento
-- antigo perde aquele comprador junto com a UTM que o trouxe. Em 07/10/26 todo
-- lançamento fechado já tinha perdido de 32% a 41% dos compradores rastreados
-- (ver seção 13 de docs/sistema/METODOLOGIA_EXTRACAO_DADOS.md).
--
-- Esta tabela guarda a MELHOR UTM já observada por (lançamento, comprador). A
-- gravação é monotônica: só sobrescreve com score maior, então uma linha
-- congelada nunca piora. Alimentada por scripts/congelar_atribuicao.py e lida
-- por frontend/services/attribution.py, que a usa para preencher o que a
-- `leads` já perdeu.
-- ─────────────────────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS atribuicao_congelada (
    lancamento_codigo text        NOT NULL,
    email             text        NOT NULL,
    score             integer     NOT NULL DEFAULT 0,
    utm_source        text        NOT NULL DEFAULT '',
    utm_medium        text        NOT NULL DEFAULT '',
    utm_campaign      text        NOT NULL DEFAULT '',
    utm_content       text        NOT NULL DEFAULT '',
    utm_term          text        NOT NULL DEFAULT '',
    congelado_em      timestamptz NOT NULL DEFAULT now(),
    atualizado_em     timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (lancamento_codigo, email)
);

-- ─────────────────────────────────────────────────────────────────────────────
-- lead_utm_lancamento — histórico de UTM por (contato, lançamento[, trilha])
--
-- `leads` espelha o AC: uma linha por contato, sobrescrita quando a pessoa
-- entra num lançamento novo. Aqui fica uma linha por (contato, lançamento):
-- mesmo lançamento -> a última UTM vence; lançamento novo -> linha nova.
-- Na Black a trilha entra na chave. Gravada por etl/historico_utm.py, chamado
-- de dentro de etl_active_campaign.upsert() ANTES de sobrescrever a `leads`.
-- ─────────────────────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS lead_utm_lancamento (
    contact_id        text        NOT NULL,
    lancamento_codigo text        NOT NULL,
    trilha            text        NOT NULL DEFAULT '',
    email             text        NOT NULL DEFAULT '',
    utm_source        text        NOT NULL DEFAULT '',
    utm_medium        text        NOT NULL DEFAULT '',
    utm_campaign      text        NOT NULL DEFAULT '',
    utm_content       text        NOT NULL DEFAULT '',
    utm_term          text        NOT NULL DEFAULT '',
    gclid             text,
    fbclid            text,
    ttclid            text,
    vk_source         text,
    vk_ad_id          text,
    -- Quando ESTE sistema viu a combinação pela primeira e pela última vez.
    -- Não é a data do cadastro no AC (o AC não guarda isso por lançamento).
    primeiro_visto_em timestamptz NOT NULL DEFAULT now(),
    ultimo_visto_em   timestamptz NOT NULL DEFAULT now(),
    -- etl_ac = capturado na passada horária, seed_leads = semeado da `leads`
    -- em 07/10/26, export_ac / backup = remontado de arquivo da época.
    origem            text        NOT NULL DEFAULT 'etl_ac',
    PRIMARY KEY (contact_id, lancamento_codigo, trilha)
);

CREATE INDEX IF NOT EXISTS idx_lead_utm_lancamento_lanc  ON lead_utm_lancamento (lancamento_codigo);
-- 18/11/26: cobre COUNT(DISTINCT contact_id) por lançamento sem ir à tabela (10 s -> ~2 s; estourava o statement_timeout no aquecimento)
CREATE INDEX IF NOT EXISTS idx_lead_utm_lancamento_lanc_contact ON lead_utm_lancamento (lancamento_codigo, contact_id);

CREATE INDEX IF NOT EXISTS idx_lead_utm_lancamento_email ON lead_utm_lancamento (email);

-- ─────────────────────────────────────────────────────────────────────────────
-- lead_utm_historico — UTMs SUBSTITUÍDAS (o estado atual fica em lead_utm_lancamento)
--
-- Alimentada por um TRIGGER na `leads` (etl/historico_utm_trigger.py), instalado por
-- scripts/instalar_trigger_utm.py — não por código de ETL. Só entra UTM que nomeia um
-- lançamento. O trigger e as funções não estão neste arquivo: ver o módulo.
-- ─────────────────────────────────────────────────────────────────────────────
ALTER TABLE lead_utm_lancamento ADD COLUMN IF NOT EXISTS utm_desde timestamptz;

CREATE TABLE IF NOT EXISTS lead_utm_historico (
        contact_id        text        NOT NULL,
        lancamento_codigo text        NOT NULL,
        trilha            text        NOT NULL DEFAULT '',
        utm_hash          text        NOT NULL,
        email             text        NOT NULL DEFAULT '',
        utm_source        text        NOT NULL DEFAULT '',
        utm_medium        text        NOT NULL DEFAULT '',
        utm_campaign      text        NOT NULL DEFAULT '',
        utm_content       text        NOT NULL DEFAULT '',
        utm_term          text        NOT NULL DEFAULT '',
        gclid text,
        fbclid text,
        ttclid text,
        vk_source text,
        vk_ad_id text,
        visto_desde       timestamptz,
        substituida_em    timestamptz,
        origem            text        NOT NULL DEFAULT 'trigger',
        PRIMARY KEY (contact_id, lancamento_codigo, trilha, utm_hash)
    );

CREATE INDEX IF NOT EXISTS idx_lead_utm_historico_lanc  ON lead_utm_historico (lancamento_codigo);

CREATE INDEX IF NOT EXISTS idx_lead_utm_historico_email ON lead_utm_historico (email);

-- ─────────────────────────────────────────────────────────────────────────────
-- Públicos rodando (etl/etl_publicos.py → página /publicos)
--   publicos_snapshot       o público como a plataforma o vê agora (substituído a cada coleta)
--   publicos_uso            quem usa o quê: lançamento → campanha → conjunto/grupo → público (inclui/exclui)
--   publicos_tamanho_diario um tamanho por público por dia (a lista cresce ou está parada?)
-- O ETL cria as três sozinho (CREATE IF NOT EXISTS), este bloco é a referência.
-- ─────────────────────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS publicos_snapshot (
    plataforma        TEXT        NOT NULL,            -- 'meta' | 'google'
    conta             TEXT        NOT NULL DEFAULT '', -- Google: customer id; Meta: '' (o ID do público é único no Facebook)
    publico_id        TEXT        NOT NULL,
    nome              TEXT,
    tipo              TEXT,                            -- Meta: subtype (CUSTOM/WEBSITE/ENGAGEMENT/LOOKALIKE/...); Google: type (CRM_BASED/RULE_BASED/...)
    conta_dona        TEXT,                            -- Meta: account_id que é dona do público (pode ser outra, compartilhado)
    tamanho_inferior  BIGINT,                          -- Meta: approximate_count_lower_bound (NULL = desconhecido)
    tamanho_superior  BIGINT,                          -- Meta: approximate_count_upper_bound
    tamanho_display   BIGINT,                          -- Google: size_for_display
    tamanho_busca     BIGINT,                          -- Google: size_for_search
    tamanho_efetivo   BIGINT,                          -- número único p/ alerta (Meta: inferior; Google: maior dos dois)
    status            TEXT,                            -- Meta: delivery_status.code; Google: membership_status
    status_detalhe    TEXT,                            -- Meta: operation_status; Google: elegibilidade display/search
    elegivel          BOOLEAN,                         -- Google: eligible_for_display OU search
    retencao_dias     INTEGER,                         -- Meta: retention_days; Google: membership_life_span
    match_rate        NUMERIC(6,2),                    -- Google: match_rate_percentage de lista de cliente
    atualizado_em     TIMESTAMPTZ,                     -- Meta: time_content_updated
    coletado_em       TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (plataforma, conta, publico_id)
);

CREATE TABLE IF NOT EXISTS publicos_uso (
    lancamento_codigo TEXT        NOT NULL,
    plataforma        TEXT        NOT NULL,
    conta             TEXT        NOT NULL,            -- conta da campanha
    campanha_id       TEXT        NOT NULL,
    campanha_nome     TEXT,
    campanha_status   TEXT,
    grupo_id          TEXT        NOT NULL,            -- Meta: adset_id; Google: ad_group_id
    grupo_nome        TEXT,
    grupo_status      TEXT,
    publico_id        TEXT        NOT NULL,
    publico_nome      TEXT,
    publico_tipo      TEXT,                            -- LISTA/SITE/ENGAJAMENTO/SEMELHANTE/INTERESSE/SEGMENTO/OUTRO
    papel             TEXT        NOT NULL,            -- 'inclui' | 'exclui'
    coletado_em       TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (lancamento_codigo, plataforma, grupo_id, publico_id, papel)
);
CREATE INDEX IF NOT EXISTS idx_publicos_uso_publico ON publicos_uso (plataforma, publico_id);

CREATE TABLE IF NOT EXISTS publicos_tamanho_diario (
    plataforma  TEXT   NOT NULL,
    conta       TEXT   NOT NULL DEFAULT '',
    publico_id  TEXT   NOT NULL,
    data        DATE   NOT NULL,
    tamanho     BIGINT,
    PRIMARY KEY (plataforma, conta, publico_id, data)
);

-- 03/12/26 — compras e valor de compra que cada plataforma atribui ao anúncio (usados no /perpetuo, onde a venda da
-- Hotmart não chega com o código do AD). SEM DEFAULT: linha antiga fica NULL (= não coletado), diferente de 0.
ALTER TABLE meta_ads_daily ADD COLUMN IF NOT EXISTS purchases INTEGER;
ALTER TABLE meta_ads_daily ADD COLUMN IF NOT EXISTS purchase_value NUMERIC(14,2);
ALTER TABLE google_ads_daily ADD COLUMN IF NOT EXISTS conversions_value NUMERIC(14,2);
