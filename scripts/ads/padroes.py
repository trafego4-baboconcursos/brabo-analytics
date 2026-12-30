"""Padrões da casa para criar e operar campanhas — fonte única dos valores fixos.

Explicação de cada item em docs/performance/playbooks/MANUAL_OPERACAO_ADS.md. Mudou um padrão? Muda aqui e
no manual, no mesmo commit.
"""
from __future__ import annotations

# --------------------------------------------------------------------------- Meta (Facebook/Instagram)
GRAPH_VERSAO = "v21.0"

# Contas de anúncio. Mateus e Ivan dividem a CA2-Anunciante na Black; a conta própria do Ivan
# (act_1572917053349409) é dos lançamentos regulares do PES.
META_CONTAS = {
    "ca2_anunciante": "act_1407542209639031",   # Mateus (INSS) + Ivan (TJ-SP) nas Blacks
    "ca2_publicos": "act_1025995894927376",     # pool de públicos (compartilhar com a conta da campanha)
    "felipe_nova": "act_1175937361058463",      # Felipe (BB) — "CA - Felipe Graton (Nova)"
    "felipe_antiga": "act_438212624024216",     # Felipe, anterior (BV-25 e perpétuo)
    "ivan_pes": "act_1572917053349409",         # "CA Ivan Anunciante" — PES regular
}

# Identidade de cada expert no Meta: página que publica, Instagram e pixel da conta.
# A conta Felipe Nova NÃO acessa o pixel 608 (subcode 1815045) — usar o 990.
META_EXPERTS = {
    "mateus": {"page_id": "1960068844278670", "instagram_user_id": "17841402341156659",
               "pixel_id": "608218362997432", "conta": META_CONTAS["ca2_anunciante"]},
    "ivan": {"page_id": "109116185339128", "instagram_user_id": "17841456180884668",   # página Brabo Concursos
             "pixel_id": "608218362997432", "conta": META_CONTAS["ca2_anunciante"]},
    "felipe": {"page_id": "418887747980692", "instagram_user_id": "17841460679248187",
               "pixel_id": "990033038146806", "conta": META_CONTAS["felipe_nova"]},
}

# UTM padrão — vai no campo url_tags do criativo, NUNCA concatenada no link.
UTM_META = ("utm_source=facebook&utm_medium=paid_social&utm_campaign={{campaign.name}}"
            "&utm_content={{adset.name}}&utm_term={{ad.name}}&vk_source=paid_metaads&vk_ad_id={{ad.id}}")

IDADE_MIN, IDADE_MAX = 25, 55

# Regulação regional do Brasil: obrigatória em ad set com geo BR (subcode 3858634 sem ela).
# ID de "Identificação" do anunciante verificado (APROVASIM CURSOS TREINAMENTOS E COACHING LTDA).
REGULACAO_BR = {
    "regional_regulated_categories": ["BRAZIL_REGULATION"],
    "regional_regulation_identities": {"universal_beneficiary": "962929000162121",
                                       "universal_payer": "962929000162121"},
}

# location_types e chave da região conferidos nos ad sets vivos (29/09/26).
GEO_BRASIL = {"countries": ["BR"], "location_types": ["frequently_in", "home", "recent"]}
GEO_SAO_PAULO = {"regions": [{"key": "460"}], "location_types": ["frequently_in", "home", "recent"]}  # TJ-SP (PES)

# Posicionamentos. "Reels" no nome da campanha = só Story + Reels, sem Feed.
POSICOES_REELS = {"publisher_platforms": ["facebook", "instagram"],
                  "facebook_positions": ["story", "facebook_reels"],
                  "instagram_positions": ["story", "reels"]}
POSICOES_FEED = {"publisher_platforms": ["facebook", "instagram"],
                 "facebook_positions": ["feed"], "instagram_positions": ["stream"]}

# Ad set de captação (lead) — o que as campanhas vivas usam.
ADSET_LEAD = {"optimization_goal": "OFFSITE_CONVERSIONS", "billing_event": "IMPRESSIONS",
              "destination_type": "WEBSITE",
              "attribution_spec": [{"event_type": "CLICK_THROUGH", "window_days": 7}]}
# Ad set de aquecimento (ThruPlay) — promoted_object={"page_id": ...} é obrigatório e imutável.
ADSET_THRUPLAY = {"optimization_goal": "THRUPLAY", "billing_event": "IMPRESSIONS", "destination_type": "ON_VIDEO"}

# Mínimo de verba diária por campanha CBO observado (abaixo disso o Meta recusa, subcode 1885650).
META_CBO_MINIMO = 24.00

# --------------------------------------------------------------------------- Google Ads
GOOGLE_API_VERSAO = "v23"  # v22 desligada pelo Google em out/26
# Anúncio (VIDEO_RESPONSIVE_AD) dentro de campanha VIDEO só aceita mutação a partir da v24 (GADS-1).
# Testado com validateOnly em 21/12/26: v23 devolve MUTATE_NOT_ALLOWED, v26 passa.
GOOGLE_API_VERSAO_ANUNCIO_VIDEO = "v26"
GOOGLE_MCC = "9335944411"          # login-customer-id e login_account da Data Manager
GOOGLE_CONTAS = {
    "lancamentos": "6482320788",   # Mateus (INSS) + Ivan (TJ-SP) — tag AW-828953349
    "felipe": "1450466453",        # Felipe (BB) — tag AW-1001175831
}
GOOGLE_AW = {"6482320788": "AW-828953349", "1450466453": "AW-1001175831"}

# Metas de conversão usadas na Base Forte / Black (nível da campanha, sobrepõem as da conta).
GOOGLE_CONVERSAO_LEAD = {"6482320788": "[TYP PES-26]", "1450466453": "[TYP-PBB-26] [LEADS]"}

GEO_GOOGLE_BRASIL = "geoTargetConstants/2076"
GEO_GOOGLE_SAO_PAULO = "geoTargetConstants/20106"
IDIOMAS_GOOGLE = ["languageConstants/1000", "languageConstants/1003", "languageConstants/1014"]  # en, es, pt

# Piso de verba diária do Demand Gen com Target CPA (abaixo disso o Google recusa).
DEMAND_GEN_TCPA_MINIMO = 25.40
DEMAND_GEN_LEMBRETE_MINIMO = 50.00  # piso da diária do lembrete (maximizar cliques); abaixo disso é erro de digitação

# Duração padrão das listas de site (regra de URL). 0 = a pessoa sai da lista na hora (erro real, BV-26).
LISTA_SITE_DURACAO = 540

# Parâmetros personalizados que o tracking_url_template usa — precisam existir nos 3 níveis.
GOOGLE_PARAMETROS = {"campanha": "campaignname", "grupo": "adgroupname", "anuncio": "adname"}

# --------------------------------------------------------------------------- Públicos (regra SEG-4)
# Lista de TODOS os alunos de cada produto: todo conjunto (Meta) e todo grupo (Google) exclui, nenhum inclui.
# Confirmadas e renomeadas pelo usuário em 30/10/26 ("[Lista] Alunos <produto> [<PREFIXO>-26]"), Meta e Google.
ALUNOS_POR_PRODUTO = {
    "PES": {"meta": "120216438983140754", "google": {"6482320788": "8954769606"}},   # [Lista] Alunos Escrevente [PES-26]
    "PI": {"meta": "120217644164250754", "google": {"6482320788": "8126156550"}},    # [Lista] Alunos INSS [PI-26] (Meta e Google)
    "PBB": {"meta": "120245088195310549", "google": {"1450466453": "8938333218"}},   # [Lista] Alunos BB [PBB-26] (Meta e Google)
}
# Marcas no nome de um público que dizem de qual produto ele é (público de outro produto na inclusão = erro).
MARCAS_PRODUTO = {"PES": ("TJ", "ESCREVENTE", "PES-"), "PI": ("INSS", "PI-"), "PBB": ("BB", "PBB-", "PBC-", "BANCO DO BRASIL")}
# Abaixo disto a lista não entrega (Google recusa/ignora; no Meta o público "pequeno demais").
PUBLICO_MINIMO = 500

# Lista de cadastrados do lançamento atual, tirada da tabela `leads` (SEG-4: o público de site sozinho pega só uma fração).
# `scripts/ads/listas_cadastrados.py` cria e atualiza; o scheduler roda `--ativos` todo dia até `ate`.
# `google_criada`: o Google descarta a ingestão feita no mesmo dia da criação (VER-5), então o job pula esse dia.
LISTAS_CADASTRADOS = {
    "PES-NOV-26": {"meta": "120254358690640754", "google": ("6482320788", "9496550999"),
                   "google_criada": "2026-10-30", "ate": "2026-11-09"},
    "PI-NOV-26": {"meta": "120254358786580754", "google": ("6482320788", "9497751048"),
                  "google_criada": "2026-10-30", "ate": "2026-11-16"},
    "PI-JAN-27": {"meta": "120255054787460754", "google": ("6482320788", "9520681842"),
                  "google_criada": "2026-12-10", "ate": "2027-01-11"},
}

# Listas de vídeo da distribuição (Facebook/Meta). A lista só conta os vídeos que estão na regra: todo anúncio
# novo de vídeo precisa entrar nela (scripts/ads/listas_video.py; manual 4.1.6). `nome`: trechos do nome da
# campanha [distribuição] que identificam o expert; `publicos`: as listas que recebem os vídeos dele.
LISTAS_VIDEO_DISTRIBUICAO = {
    "felipe": {"contas": [META_CONTAS["felipe_nova"], META_CONTAS["felipe_antiga"]], "nome": ("felipe graton",),
               "publicos": ["120251656961770549",    # Viu 50% - Distribuição Felipe Graton - 60D (criada 30/11/26)
                            "120251656962730549",    # Viu 75% - ... - 60D
                            "120251656962910549",    # Viu 50% - ... - 180D
                            "120251656965290549"]},  # Viu 25% - ... - 180D
    "ivan": {"contas": [META_CONTAS["ca2_anunciante"]], "nome": ("ivan neto", "brabo concursos"),
             "publicos": ["120213623874960754",      # Viu 50% - Distribuição Brabo Concursos - 60D
                          "120213623851430754",      # Viu 75% - ... - 60D
                          "120213623814560754",      # Viu 50% - ... - 180D (compartilhada com a conta do Felipe)
                          "120213623703340754"]},    # Viu 25% - ... - 180D
    "mateus": {"contas": [META_CONTAS["ca2_anunciante"]], "nome": ("mateus andrade",),
               "publicos": ["120212880905670754",    # Viu 50% - Distribuição Mateus Andrade - 60D
                            "120212880821550754",    # Viu 75% - ... - 60D
                            "120212766554500754",    # Viu 50% - ... - 180D
                            "120212766470010754"]},  # Viu 25% - ... - 180D
}

# --------------------------------------------------------------------------- Nomes
EXPERTS = ("mateus", "ivan", "felipe")
# Lançamento normal não leva tag de expert no nome (só as Blacks): o expert sai do prefixo do código.
EXPERT_POR_PREFIXO = {"PI": "mateus", "PES": "ivan", "PBB": "felipe"}

# --------------------------------------------------------------------------- Landing pages
# A LISTA OFICIAL de LPs por lançamento fica no banco operacional (tabela lp_oficiais), editável na página
# /landing-pages. Aqui só os limites da auditoria (scripts/ads/auditar_lps.py).

# Container GTM esperado por domínio de LP.
GTM_POR_DOMINIO = {"lp.braboconcursos.com.br": "GTM-KHKZXK7L",   # PBB, PES, Black
                   "lp.mateusandrade.com.br": "GTM-MTMB99T3"}    # INSS (PI)

# Limites de alerta, celular: o corte "ruim" do Google, de src/landing_pages.FAIXAS_CWV (fonte única,
# a página /landing-pages usa as mesmas faixas para colorir).
from src.landing_pages import FAIXAS_CWV, NOTA_RUIM  # noqa: E402
LP_NOTA_MINIMA = NOTA_RUIM
LP_LCP_MAXIMO_S = FAIXAS_CWV["lcp"][1]
LP_CLS_MAXIMO = FAIXAS_CWV["cls"][1]
LP_TBT_MAXIMO_MS = FAIXAS_CWV["tbt_ms"][1]

# Lead por página aberta (Meta) abaixo disto, com volume, = suspeita de Lead não contado. Caso real: a -v3a
# da BV-26 mandava para /obg-black-vitalicia-25-v3a, fora do gatilho do GTM — 2,7% contra 22–44% das outras.
LP_LEAD_POR_PAGINA_MIN = 5.0
LP_MIN_PAGINAS_PARA_TAXA = 200
