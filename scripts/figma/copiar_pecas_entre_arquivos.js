// Copiar peças de um arquivo Figma para outro (o MCP não duplica arquivo). Passo a passo em
// docs/performance/playbooks/FIGMA_PRODUCAO_DE_ARTE.md, seção 14. Usado em 14/12/26 (perpétuo TJ-SP → INSS e BB).
// Cada bloco abaixo é o corpo de UMA chamada use_figma; troque as constantes em MAIÚSCULAS.

// ── 1. ORIGEM: cópia temporária sem texto e com cor no lugar de cada imagem ─────────────────────
const frames = figma.currentPage.children.filter(n => n.type === 'SECTION').flatMap(s => s.children.filter(f => f.type === 'FRAME'));
const cont = figma.createFrame(); cont.name = '_tmp export (apagar)'; cont.fills = []; cont.clipsContent = false;
figma.currentPage.appendChild(cont); cont.x = -60000; cont.y = 0;
const inInstance = (n, root) => { let p = n.parent; while (p && p !== root) { if (p.type === 'INSTANCE') return true; p = p.parent; } return false; };
let x = 0, y = 0, rowH = 0, col = 0, idx = 0; const I = [];
for (const f of frames) {
  const c = f.clone(); cont.appendChild(c);
  if (col === 6) { col = 0; x = 0; y += rowH + 200; rowH = 0; }
  c.x = x; c.y = y; x += c.width + 200; rowH = Math.max(rowH, c.height); col++;
  for (const t of c.findAllWithCriteria({types: ['TEXT']})) if (!inInstance(t, c)) t.remove();
  const isImg = n => 'fills' in n && Array.isArray(n.fills) && n.fills.some(p => p.type === 'IMAGE');
  const on = f.findAll(isImg), cn = c.findAll(isImg);
  cn.forEach((n, k) => {
    idx++; const marca = {r: 253 / 255, g: Math.floor(idx / 256) / 255, b: (idx % 256) / 255};
    n.fills = n.fills.map(p => p.type === 'IMAGE' ? {type: 'SOLID', color: marca} : p);
    const p = on[k].fills.find(p => p.type === 'IMAGE');
    I.push([idx, on[k].name, p.scaleMode, p.imageTransform || null]);   // guardar: o destino reaplica isto
  });
}
let W = 0, H = 0; for (const k of cont.children) { W = Math.max(W, k.x + k.width); H = Math.max(H, k.y + k.height); }
cont.resize(Math.ceil(W), Math.ceil(H));
return {cont: cont.id, largura: cont.width, imagens: I};
// → download_assets(cont, svg) + curl. Depois apagar o contêiner na origem.

// ── 2. (Python) consertar o SVG antes de importar ───────────────────────────────────────────────
// s = re.sub(r'(?:&#\d+;)+', lambda m: bytes(int(x) for x in re.findall(r'&#(\d+);', m.group(0))).decode('utf-8'), s)
// s = s.replace('<rect width="…" height="…" fill="#E5E5E5"/>', '', 1)     # fundo cinza do canvas

// ── 3. DESTINO: SVG importado → frames de verdade ──────────────────────────────────────────────
const LARGURA_REAL = 8240;                                    // largura do contêiner na origem
const root = await figma.getNodeByIdAsync('ID_DO_FRAME_IMPORTADO');
const importados = [];
root.rescale(LARGURA_REAL / root.width);                      // o export foi limitado a 4096 px
for (const cg of [...root.children[0].children]) {            // cada peça = "Clip path group" → [máscara, grupo]
  const mask = cg.children[0], content = cg.children[1], b = mask.absoluteBoundingBox;
  const f = figma.createFrame(); figma.currentPage.appendChild(f);
  f.resize(Math.round(b.width), Math.round(b.height)); f.x = Math.round(b.x); f.y = Math.round(b.y);
  f.fills = []; f.clipsContent = true; f.name = content.name;
  const t = content.absoluteTransform; f.appendChild(content);
  content.relativeTransform = [[t[0][0], t[0][1], t[0][2] - b.x], [t[1][0], t[1][1], t[1][2] - b.y]];
  importados.push(f.id);
  figma.ungroup(content); cg.remove();
}
root.remove();
return importados;

// ── 4. DESTINO: restaurar as imagens nos frames devolvidos pelo passo 3 ─────────────────────────
// Para cada índice do passo 1 indique o retângulo de apoio que recebeu a imagem correspondente.
const FRAMES_IMPORTADOS = []; // IDs do passo 3
const IMAGENS = {}; // Exemplo de entrada: 1: {apoio: '12:3', scaleMode: 'FILL'}
// Para CROP, use imageTransform e scaleMode do passo 1.
if (!FRAMES_IMPORTADOS.length || !Object.keys(IMAGENS).length) throw Error('Preencha os IDs e as imagens');
const trocas = [], usadas = new Set();
for (const id of new Set(FRAMES_IMPORTADOS)) {
  const frame = await figma.getNodeByIdAsync(id);
  if (!frame || frame.type !== 'FRAME' || frame.parent !== figma.currentPage) throw Error('Frame inválido');
  for (const n of frame.findAll(n => 'fills' in n && Array.isArray(n.fills))) {
    const fills = [...n.fills];
    let mudou = false;
    for (let i = 0; i < fills.length; i++) {
      const p = fills[i];
      if (p.type !== 'SOLID' || Math.round(p.color.r * 255) !== 253) continue;
      const marca = Math.round(p.color.g * 255) * 256 + Math.round(p.color.b * 255);
      const item = IMAGENS[marca];
      if (!item) continue;
      if (usadas.has(marca)) throw Error('Marca ambígua: ' + marca);
      const apoio = await figma.getNodeByIdAsync(item.apoio);
      const hash = apoio && Array.isArray(apoio.fills) && apoio.fills.find(f => f.type === 'IMAGE')?.imageHash;
      if (!hash || (item.scaleMode === 'CROP' && !item.imageTransform)) throw Error('Imagem inválida: ' + marca);
      fills[i] = {type: 'IMAGE', imageHash: hash, scaleMode: item.scaleMode || 'FILL'};
      if (item.imageTransform) fills[i].imageTransform = item.imageTransform;
      usadas.add(marca);
      mudou = true;
    }
    if (mudou) trocas.push([n, fills]);
  }
}
if (usadas.size !== Object.keys(IMAGENS).length) throw Error('Faltam marcas. Confira o SVG.');
for (const [n, fills] of trocas) n.fills = fills;
return usadas.size;

// ── 5. DESTINO: fundo de auto layout que encolheu sem os textos ───────────────────────────────────
// rec = [nome, x, y, w, h, fills, strokes, espessura, raio] lido da origem (auto layouts que contêm texto)
function refazerFundo(frame, rec) {
  const [nome, x, y, w, h, fills, strokes, sw, raio] = rec;
  let g = frame.findAll(n => n.name.replace(/_\d+$/, '') === nome)[0]; if (!g) return;
  const r = figma.createRectangle(); r.name = 'Fundo · ' + nome; r.resize(w, h); r.cornerRadius = raio;
  r.fills = fills; r.strokes = strokes; if (sw) { r.strokeWeight = sw; r.strokeAlign = 'INSIDE'; }
  if (g.type === 'GROUP') {                                   // criar ANTES de apagar: grupo vazio some sozinho
    g.insertChild(0, r); r.x = x; r.y = y;
    for (const c of [...g.children]) if (c !== r && c.type === 'VECTOR' && c.name === 'Vector') c.remove();
  } else { g.parent.insertChild(g.parent.children.indexOf(g), r); r.x = x; r.y = y; g.remove(); }
}
// e remover a máscara encolhida: "Clip path group" cujo 2º filho é um desses contêineres → apagar o 1º filho e ungroup.
