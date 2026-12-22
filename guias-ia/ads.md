## Performance Manager And Ad Creation

Antes de planejar ou publicar, consulte C:/dev/brabo-brain/metodologias/OPERACAO_ADS.md e o orçamento do lançamento. Use scripts.ads.publicacao para o piloto Meta e scripts.ajustar_verba_lista para verbas. Simule primeiro. Se a base mudar, pare e reconcilie. Não contorne as travas por chamadas avulsas.

Operational ad work lives mainly in:

- `docs/performance/playbooks/MANUAL_OPERACAO_ADS.md`
- `docs/performance/playbooks/CASCATEAMENTO_PUBLICOS_META_ADS.md`
- `docs/performance/lancamentos/[LAUNCH]/MUDANCAS_[LAUNCH].md`
- launch-specific creative folders under `performance-manager/[LAUNCH-CODE]/` (media only — local, gitignored)

Before creating, duplicating, pausing, activating, renaming, or changing ads/campaigns:

- Confirm the exact account, product, launch code, campaign type, and scope.
- Distinguish `captação`, `pré-qualificação`, `quente`, `frio`, `específico`, `principal`, `potencial`, `teste`, `reels`, `old-ads`, and `new-ads`; do not apply a change across these boundaries unless explicitly confirmed.
- Ask for destination URLs; never infer LP URLs.
- Ask whether ad copy changes beyond event dates.
- Confirm whether videos/images are already in the media library or must be uploaded.
- If several healthy source ads are candidates for the same slot, ask which one to use; prefer ads without approval/policy problems.
- For bulk creation, create in one ad set first when risk is meaningful, wait for user review/approval, then duplicate to the remaining ad sets.
- Create new ads paused unless the user explicitly asks to activate them immediately.
- After any mutation via API, verify the affected objects by ID and report counts.
- Every Meta ad created via API must include `tracking_specs=[{"action.type":"offsite_conversion","fb_pixel":"<PIXEL_ID>"}]`, even for engagement campaigns. This is separate from the ad set `promoted_object`.

Meta Ads campaign duplication rules:

- Use shallow copy for campaigns: `/copies` with `deep_copy=false`, `status_option=PAUSED`, and `rename_options={"rename_strategy":"NO_RENAME"}`.
- Do not use `deep_copy=true` for campaign duplication with more than a couple of child objects; the API commonly refuses it.
- For ad sets, prefer recreating from fetched targeting instead of using `/{adset_id}/copies` when positioning validation is likely to fail.
- Preserve `promoted_object` with pixel and `custom_event_type=LEAD`, the account attribution spec, `optimization_goal=OFFSITE_CONVERSIONS`, and `billing_event=IMPRESSIONS`.
- Use new launch `start_time` and `end_time`; do not inherit dates from the old launch.
- If `instagram_positions` includes `explore_home`, include `explore` as well.
- For Reels variants, restrict placements to IG Story, IG Reels, FB Story, and FB Reels unless the user asks otherwise.
- If future scheduling matters, avoid campaign-level budget/CBO. Meta may freeze `start_time` at creation time and later return `success:true` without applying the intended date. Use ad set budgets with explicit `daily_budget`, `bid_strategy=LOWEST_COST_WITHOUT_CAP`, `start_time`, and `end_time`.
- For `OUTCOME_ENGAGEMENT` / `THRUPLAY` ad sets, include `promoted_object={"page_id": ...}`, `destination_type="ON_VIDEO"`, and `targeting.targeting_automation.advantage_audience`.
- `promoted_object` is effectively immutable after ad set creation; if it is wrong or missing, recreate the ad set.
- For new videos without a thumbnail hash, fetch `picture` from the video and use it as `image_url` if needed.

Meta Ads creative rules:

- Put the standard UTM in the creative `url_tags`, not inside `asset_feed_spec`:

```text
utm_source=facebook&utm_medium=paid_social&utm_campaign={{campaign.name}}&utm_content={{adset.name}}&utm_term={{ad.name}}&vk_source=paid_metaads&vk_ad_id={{ad.id}}
```

- For Feed + Story video creatives, use `asset_feed_spec` with `call_to_action_types` as a plural array of strings, `ad_formats: AUTOMATIC_FORMAT`, and `asset_customization_rules` with Story priority before the catch-all/feed rule.
- For one-video Reels creatives, `object_story_spec.video_data` is usually enough.
- For Feed + Story image creatives, use the same DCO pattern as video, using `images` and `image_label`.
- For carousel creatives, use `object_story_spec.link_data.child_attachments`, one image per attachment, same link and CTA unless the user specifies otherwise.
- Warn the user that Meta may create an extra carousel highlight card that needs manual review/removal.
- Use resumable upload for large videos via `upload_phase=start/transfer/finish` on `/act_{account}/advideos`.
- Do not assume video files can be renamed in Meta's Media Library via API; ad names can be correct even if the raw media title is not.
- Some older creatives contain deprecated fields such as `degrees_of_freedom_spec`; if `/copies` fails because of this, recreate the ad manually from clean creative fields.
- Do not put CTA data in `asset_feed_spec.call_to_actions` for Feed + Story video; this creates but fails at ad publish. Use `call_to_action_types` as shown above.

Meta Ads audience cascade rules for capture campaigns:

- Groups `00` to `06` represent a cascade from colder/broader audiences to more qualified audiences.
- Group `00 - Cadastrados Antigos` targets accumulated old registrants and excludes people registered in the current launch.
- Groups `01` to `06` should exclude buyers, current-launch registrants, and audiences that are further down the current funnel.
- When duplicating to a new launch, replace every old `[SITE] Cadastrados/Caiu Pág. Captura [OLD-LAUNCH]` exclusion with the current-launch version, checking all old launch references, not only the immediately previous one.
- Add the previous launch's registrant list to group `00` targeting and as an exclusion in groups `01` to `06`.
- Video-view audiences for the new launch may not exist until new videos have run; keep previous-launch video audiences temporarily and record the follow-up.
- Confirm scope before touching pre-qualification audiences, because they are conceptually different from capture audiences even inside an `específico` campaign.
- Rename ad sets that still mention the old launch.

Segment `específico` rules:

- `Específico` uses only the `principal` variant by default; do not create Reels, Potencial, or Imagem variants unless the user explicitly changes this rule.
- `Específico` should run in the product owner's dedicated/new ad account after pixel and audiences are shared through Business Manager.
- For pre-qualification, prioritize new ads in warm audiences before replicating to the rest.
- In PES-SET-26 and similar structure, `específico` may be conceptually part of Pré-Qualificação even if older naming/templates resemble Captação. Confirm classification before reporting totals.

After ads are approved or published:

- Complement video-view audiences only when the new video is associated with a Page post.
- If Meta returns error `1713216` about missing Page or New Page Experience association, ask the user to add it manually in Ads Manager.
- For very old audiences, `GET /{audience_id}?fields=rule` may return server errors; do not keep retrying blindly.

Google Ads and policy care:

- For PBB/Banco do Brasil campaigns, be careful with financial-services policy classification. The product is an education/course product for a public exam, not a financial service.
- If ads are limited by Financial Services Verification, use Policy Manager first; if no contest button is available, open Google Ads support and explain that "Banco do Brasil" refers to the public exam, not banking products.
- Copy dates should refer to the live classes/event dates, not necessarily campaign start/end dates.
- Start times for campaigns/ad sets should be explicit; do not rely on old/default dates when launches move.

## Advertising Accounts And Budget Work

Current launch ad accounts tracked by ETL:

- Meta Ads: `act_1407542209639031`, `act_438212624024216`, `act_1175937361058463`.
- Google Ads MCC: `9335944411`.
- Google Ads customer IDs: `6482320788`, `1450466453`.

Known account ownership:

- Felipe Graton / PBB uses `act_438212624024216`, `act_1175937361058463`, and Google customer `1450466453`.
- Ivan Neto / PES and Mateus Andrade / PI historically shared `act_1407542209639031` and Google customer `6482320788`.
- PES is migrating to Ivan's dedicated Meta account `act_1572917053349409`; confirm pixel/audience sharing and `.env`/ETL coverage before assuming dashboard ingestion.
- Perpétuo uses separate accounts and should not be mixed with launch-funnel data.

Budget diligence rules:

- Budget work is high stakes. Before reporting spend totals, projections, or applying cuts/increases, search by launch tag across all relevant accounts and include active and paused campaigns.
- Never trust a fixed list of campaign IDs for current totals; campaigns can be created manually outside the list.
- Confirm the current date before any "até hoje" calculation.
- Ask the user before treating a spend/budget number as final if it will drive allocation decisions.
- When ETL data is stale, say so and either refresh ETL or explicitly use live platform API data.
- For recent/current conversions, spend, delivery, approval status, or tracking checks, consult Meta Ads / Google Ads directly first. Use the database/dashboard only as secondary support or historical context.
