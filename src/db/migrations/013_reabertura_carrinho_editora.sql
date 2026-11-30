-- Migration 013: reabertura de carrinho e vendas da conta Hotmart Brabo Editora no lancamento.
-- carrinho_periodos: periodos extras de carrinho [{abertura, hora, fechamento, rotulo, fecha_anterior}].
-- hotmart_editora_nomes: padroes ILIKE no nome do produto da conta Editora que pertencem ao lancamento.
ALTER TABLE launch_config
    ADD COLUMN IF NOT EXISTS carrinho_periodos      JSONB,
    ADD COLUMN IF NOT EXISTS hotmart_editora_nomes  JSONB;
