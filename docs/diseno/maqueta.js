// Renderizador común de las tres maquetas. Las tres muestran los mismos
// datos (muestra.js, generado por el pipeline real) con la misma estructura;
// cambian estilo y disposición. Así se comparan direcciones, no contenidos.

const VARS = {
  pl_orbper: { label: "Período", unit: "d", up: "largo", down: "corto", log: true },
  pl_rade: { label: "Radio", unit: "R⊕", up: "grande", down: "chico", log: true },
  pl_bmasse: { label: "Masa", unit: "M⊕", up: "alta", down: "baja", log: true },
  pl_dens: { label: "Densidad", unit: "g/cm³", up: "alta", down: "baja", log: true },
  pl_eqt: { label: "Temperatura", unit: "K", up: "alta", down: "baja", log: false },
}
const QUALITY = {
  ok: { label: "medido", tone: "ok" },
  "valor calculado": { label: "masa o radio calculado", tone: "warn" },
  "sin error reportado": { label: "sin error reportado", tone: "warn" },
  sospechoso: { label: "dato dudoso", tone: "bad" },
}
const nf = (d) => new Intl.NumberFormat("es-AR", { maximumFractionDigits: d, minimumFractionDigits: d })
const fmt = (v, d = 1) => (v == null ? "—" : nf(d).format(v))
const el = (tag, cls, html) => {
  const e = document.createElement(tag)
  if (cls) e.className = cls
  if (html != null) e.innerHTML = html
  return e
}

function drivers(r, n = 2) {
  return Object.keys(VARS)
    .map((v) => ({ v, z: r["z_" + v] }))
    .sort((a, b) => Math.abs(b.z) - Math.abs(a.z))
    .slice(0, n)
}
function driverText(d) {
  const meta = VARS[d.v]
  return `<span class="drv"><b>${meta.label}</b> <span class="arrow">${d.z > 0 ? "↑" : "↓"}</span>${fmt(Math.abs(d.z), 1)}σ</span>`
}
function qualityBadge(r) {
  const q = QUALITY[r.quality_status]
  return `<span class="badge q-${q.tone}" title="${r.quality_flag || ""}">${q.label}</span>`
}

function render(root, data) {
  const recNames = new Set(data.recommendations.map((r) => r.pl_name))
  const pop = data.population
  const complete = pop.pl_name.length

  // ── marca
  const brand = el("header", "brand")
  brand.innerHTML = `
    <div class="wordmark"><span class="mark" aria-hidden="true"></span>Odd Worlds</div>
    <p class="tagline">Exoplanetas raros, observables y que nadie pidió mirar todavía</p>
    <p class="stamp">NASA Exoplanet Archive · snapshot ${pop.catalog.downloaded_utc.slice(0, 10)} · ${fmt(complete, 0)} planetas con datos completos</p>`
  root.append(brand)

  // ── pregunta
  const ask = el("section", "ask")
  ask.innerHTML = `
    <form onsubmit="return false"><label class="sr" for="q">Pregunta</label>
      <input id="q" value="${data.question}"><button>Analizar</button></form>
    <div class="examples"><span>Probá</span>
      <button>gigantes calientes raros</button><button>los más raros entre los descubiertos por velocidad radial</button><button>¿qué es la densidad de un planeta?</button></div>`
  root.append(ask)

  // ── lo que entendió
  const und = el("section", "understood")
  und.innerHTML = `
    <span class="k">Entendí</span>
    <span class="chip">Radio ≤ ${fmt(1.6, 1)} R⊕</span>
    <span class="k">Analicé</span>
    <span class="num">${fmt(data.subset_size, 0)}</span> <span class="muted">de ${fmt(complete, 0)} planetas</span>
    <span class="k">Apartados</span>
    <span class="num">${data.suspects.length}</span> <span class="muted">por dato dudoso</span>`
  root.append(und)

  // ── lectura (texto de ejemplo: en la app lo redacta el informe)
  const top = data.results.slice(0, 3)
  const calc = data.results.filter((r) => r.quality_status === "valor calculado").length
  const reading = el("section", "reading")
  reading.innerHTML = `
    <p class="lede">Entre los ${fmt(data.subset_size, 0)} planetas de hasta ${fmt(1.6, 1)} radios terrestres, la rareza está sobre todo en la relación entre masa y radio. ${top
      .map((r) => `<b>${r.pl_name}</b> (${drivers(r, 1).map((d) => VARS[d.v].label.toLowerCase() + " muy " + (d.z > 0 ? VARS[d.v].up : VARS[d.v].down)).join("")})`)
      .join(", ")} encabezan la lista.</p>
    <p>${calc} de los 20 tienen la masa o el radio calculados por el archivo con una relación masa-radio: su rareza puede ser de la fórmula y no del planeta. Los ${data.suspects.length} más raros con datos dudosos quedaron aparte.</p>
    <p class="note">Texto de ejemplo armado con los datos de la muestra; en la app lo redacta el informe.</p>`
  root.append(reading)

  // ── para observar
  const recs = el("section", "recs")
  recs.append(el("h2", null, "Para observar"))
  recs.append(el("p", "sub", "Raros, sin dato dudoso, con TSM y sin observaciones del JWST aprobadas. Ordenados por TSM (Kempton+2018)."))
  const ol = el("ol")
  data.recommendations.forEach((r) => {
    const li = el("li")
    li.innerHTML = `<span class="name">${r.pl_name}</span><span class="tsm"><span class="k">TSM</span> ${fmt(r.pl_tsm, 1)}</span><span class="pct">percentil ${fmt(r.tsm_percentile, 0)}</span>${qualityBadge({ ...r, quality_flag: "" })}`
    li.onclick = () => select(r.pl_name)
    ol.append(li)
  })
  recs.append(ol)
  root.append(recs)

  // ── tabla
  const res = el("section", "results")
  res.append(el("h2", null, "Los 20 más raros"))
  res.append(el("p", "sub", "Rareza medida dentro de la pregunta. σ: cuántas dispersiones se aleja de la mediana."))
  const table = el("table")
  table.innerHTML = `<thead><tr><th>#</th><th>Planeta</th><th class="r">Rareza</th><th>En qué es raro</th><th>Dato</th><th class="r">TSM</th><th>JWST</th></tr></thead>`
  const tb = el("tbody")
  data.results.forEach((r, i) => {
    const tr = el("tr")
    tr.dataset.name = r.pl_name
    if (recNames.has(r.pl_name)) tr.classList.add("is-rec")
    const ds = r.anomaly_type === "combinación" ? `<span class="drv"><b>combinación</b></span>` : drivers(r).map(driverText).join("")
    tr.innerHTML = `<td class="idx">${i + 1}</td>
      <td class="name">${r.pl_name}${recNames.has(r.pl_name) ? '<span class="rec-dot" title="recomendado">●</span>' : ""}<span class="host">${r.discoverymethod} · ${r.disc_year}</span></td>
      <td class="r"><span class="score"><span class="bar" style="--v:${r.anomaly_score}"></span>${fmt(r.anomaly_score, 2)}</span></td>
      <td>${ds}</td><td>${qualityBadge(r)}</td>
      <td class="r">${fmt(r.pl_tsm, 1)}</td>
      <td>${r.jwst_obs > 0 ? `<span class="jwst">${r.jwst_obs} aprob.</span>` : '<span class="muted">—</span>'}</td>`
    tr.onclick = () => select(r.pl_name)
    tb.append(tr)
  })
  table.append(tb)
  res.append(table)
  res.append(el("p", "export", '<button>Exportar CSV</button>'))
  root.append(res)

  // ── ficha
  const ficha = el("aside", "ficha")
  root.append(ficha)

  // ── apartados
  const sus = el("section", "suspects")
  sus.innerHTML = `<details><summary>${data.suspects.length} apartados por dato dudoso <span class="muted">— los más raros, pero probablemente por un error de medición</span></summary>
    <ul>${data.suspects.map((s) => `<li><span class="name">${s.pl_name}</span><span class="why">${s.quality_flag}</span></li>`).join("")}</ul></details>`
  root.append(sus)

  function select(name) {
    const r = data.results.find((x) => x.pl_name === name) ?? data.results[0]
    tb.querySelectorAll("tr").forEach((tr) => tr.classList.toggle("is-sel", tr.dataset.name === r.pl_name))
    const [a, b] = drivers(r)
    ficha.innerHTML = `
      <p class="eyebrow">Ficha</p>
      <h3>${r.pl_name}</h3>
      <p class="meta">${r.hostname} · ${r.discoverymethod} · ${r.disc_year}</p>
      <div class="flags">${qualityBadge(r)}${r.jwst_obs > 0 ? `<span class="badge q-info">JWST: ${r.jwst_obs} aprobadas</span>` : '<span class="badge q-none">sin observaciones JWST</span>'}</div>
      ${r.quality_flag ? `<p class="qnote">${r.quality_flag}</p>` : ""}
      <h4>En qué es raro</h4>
      <div class="zbars">${Object.keys(VARS)
        .map((v) => {
          const z = r["z_" + v]
          const w = Math.min(Math.abs(z), 8) / 8 * 50
          return `<div class="zrow"><span class="zl">${VARS[v].label}</span><span class="ztrack"><span class="zmid"></span><span class="zbar ${z > 0 ? "pos" : "neg"}" style="${z > 0 ? "left:50%" : `left:${50 - w}%`};width:${w}%"></span></span><span class="zv">${z > 0 ? "+" : "−"}${fmt(Math.abs(z), 1)}σ</span></div>`
        })
        .join("")}<div class="zaxis"><span>↓ menor que lo típico</span><span>mayor ↑</span></div></div>
      <h4>Dónde cae: ${VARS[a.v].label.toLowerCase()} y ${VARS[b.v].label.toLowerCase()}</h4>
      <div class="plot"></div>
      <dl class="vals">${Object.keys(VARS)
        .map((v) => `<dt>${VARS[v].label}</dt><dd>${fmt(r[v], r[v] < 10 ? 2 : 0)} <small>${VARS[v].unit}</small></dd>`)
        .join("")}<dt>TSM</dt><dd>${fmt(r.pl_tsm, 1)}</dd></dl>`
    scatter(ficha.querySelector(".plot"), a.v, b.v, r)
  }

  function scatter(host, xv, yv, r) {
    const W = 360, H = 260, m = { l: 44, r: 12, t: 10, b: 34 }
    const xs = pop.columns[xv], ys = pop.columns[yv]
    const tx = VARS[xv].log ? Math.log10 : (v) => v
    const ty = VARS[yv].log ? Math.log10 : (v) => v
    const ext = (a, t) => { let lo = Infinity, hi = -Infinity; for (const x of a) { if (!(x > 0)) continue; const v = t(x); if (v < lo) lo = v; if (v > hi) hi = v } return [lo, hi] }
    const [x0, x1] = ext(xs, tx), [y0, y1] = ext(ys, ty)
    const sx = (v) => m.l + ((tx(v) - x0) / (x1 - x0)) * (W - m.l - m.r)
    const sy = (v) => H - m.b - ((ty(v) - y0) / (y1 - y0)) * (H - m.t - m.b)
    const inQ = pop.columns.pl_rade.map((v) => v <= 1.6)
    let dots = ""
    for (let i = 0; i < xs.length; i++) {
      if (!(xs[i] > 0 && ys[i] > 0)) continue
      dots += `<circle class="${inQ[i] ? "p-q" : "p-all"}" cx="${sx(xs[i]).toFixed(1)}" cy="${sy(ys[i]).toFixed(1)}" r="${inQ[i] ? 1.8 : 1.4}"/>`
    }
    const ticks = (lo, hi, log) => {
      const out = []
      if (log) for (let e = Math.ceil(lo); e <= Math.floor(hi); e++) out.push({ t: e, label: 10 ** e >= 1 ? fmt(10 ** e, 0) : String(10 ** e) })
      else { const step = (hi - lo) / 4; for (let k = 0; k <= 4; k++) out.push({ t: lo + k * step, label: fmt(lo + k * step, 0) }) }
      return out
    }
    const xt = ticks(x0, x1, VARS[xv].log).map((t) => `<g><line class="grid" x1="${m.l + ((t.t - x0) / (x1 - x0)) * (W - m.l - m.r)}" x2="${m.l + ((t.t - x0) / (x1 - x0)) * (W - m.l - m.r)}" y1="${m.t}" y2="${H - m.b}"/><text class="tick" x="${m.l + ((t.t - x0) / (x1 - x0)) * (W - m.l - m.r)}" y="${H - m.b + 14}" text-anchor="middle">${t.label}</text></g>`).join("")
    const yt = ticks(y0, y1, VARS[yv].log).map((t) => `<g><line class="grid" x1="${m.l}" x2="${W - m.r}" y1="${H - m.b - ((t.t - y0) / (y1 - y0)) * (H - m.t - m.b)}" y2="${H - m.b - ((t.t - y0) / (y1 - y0)) * (H - m.t - m.b)}"/><text class="tick" x="${m.l - 6}" y="${H - m.b - ((t.t - y0) / (y1 - y0)) * (H - m.t - m.b) + 3}" text-anchor="end">${t.label}</text></g>`).join("")
    const px = sx(r[xv]), py = sy(r[yv])
    host.innerHTML = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${r.pl_name} frente a la población">
      ${xt}${yt}${dots}
      <circle class="p-sel" cx="${px}" cy="${py}" r="5"/>
      <text class="lbl" x="${px + (px > W - 120 ? -9 : 9)}" y="${py - 8}" text-anchor="${px > W - 120 ? "end" : "start"}">${r.pl_name}</text>
      <text class="axis" x="${(W + m.l) / 2}" y="${H - 4}" text-anchor="middle">${VARS[xv].label} (${VARS[xv].unit})</text>
      <text class="axis" x="12" y="${(H - m.b) / 2}" text-anchor="middle" transform="rotate(-90 12 ${(H - m.b) / 2})">${VARS[yv].label} (${VARS[yv].unit})</text>
    </svg>
    <p class="legend"><span class="sw sw-q"></span>la pregunta (radio ≤ ${fmt(1.6, 1)}) <span class="sw sw-all"></span>resto del catálogo</p>`
  }

  select(data.results[0].pl_name)
}

render(document.getElementById("app"), window.MUESTRA)
