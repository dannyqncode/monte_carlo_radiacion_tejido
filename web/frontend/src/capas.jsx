import { COLOR_TEJIDO, MAX_CAPAS, MAX_ESPESOR, NOMBRE_TEJIDO, crearCapa, totalCapas } from './capasDatos'

export function BarraCapas({ capas }) {
  const total = capas.reduce((s, [, e]) => s + e, 0)
  const presentes = [...new Set(capas.map(([m]) => m))]
  return (
    <div className="barra-capas">
      <div className="barra-capas-tramos">
        {capas.map(([material, espesor], i) => (
          <span key={i} style={{ flexGrow: espesor, background: COLOR_TEJIDO[material] }}
            title={`Capa ${i + 1}: ${NOMBRE_TEJIDO[material] ?? material}, ${espesor} cm`} />
        ))}
      </div>
      <div className="barra-capas-escala"><span>0 cm</span><span>{Number(total.toFixed(4))} cm</span></div>
      <div className="barra-capas-leyenda">
        {presentes.map((m) => (
          <span key={m}><i className="punto-color" style={{ background: COLOR_TEJIDO[m] }} />{NOMBRE_TEJIDO[m] ?? m}</span>
        ))}
      </div>
    </div>
  )
}

export function ConstructorCapas({ materiales, partes, parte, setParte, capas, setCapas, lado, setLado }) {
  const opciones = materiales.length ? materiales : Object.keys(NOMBRE_TEJIDO)
  const total = totalCapas(capas)

  const editar = (nuevas) => { setParte(''); setCapas(nuevas) }
  const cambiar = (id, campos) => editar(capas.map((c) => (c.id === id ? { ...c, ...campos } : c)))
  const mover = (i, d) => {
    const nuevas = [...capas]
    ;[nuevas[i], nuevas[i + d]] = [nuevas[i + d], nuevas[i]]
    editar(nuevas)
  }

  function elegirParte(clave) {
    setParte(clave)
    if (!clave) return
    setLado(partes[clave].lado_cm)
    setCapas(partes[clave].capas.map((c) => crearCapa(c.material, c.espesor_cm, c.etiqueta)))
  }

  return (
    <fieldset className="constructor-capas">
      <legend>Phantom por capas</legend>

      <div className="constructor-opciones">
        <label>
          Parte anatómica
          <select value={parte} onChange={(e) => elegirParte(e.target.value)}>
            <option value="">Personalizado</option>
            {Object.entries(partes).map(([clave, p]) => <option key={clave} value={clave}>{p.nombre}</option>)}
          </select>
        </label>
        <label>
          Lado de la sección (cm)
          <input type="number" min="2" max="100" step="0.1" value={lado} required
            onChange={(e) => { setParte(''); setLado(e.target.value) }} />
        </label>
      </div>

      <div className="capas-lista">
        {capas.map((c, i) => (
          <div className="capa-fila" key={c.id}>
            <span className="capa-numero" style={{ background: COLOR_TEJIDO[c.material] }}>{i + 1}</span>
            <label>
              {c.etiqueta || `Capa ${i + 1}`}
              <select value={c.material} onChange={(e) => cambiar(c.id, { material: e.target.value, etiqueta: '' })}>
                {opciones.map((m) => <option key={m} value={m}>{NOMBRE_TEJIDO[m] ?? m}</option>)}
              </select>
            </label>
            <label>
              Espesor (cm)
              <input type="number" min="0.01" max={MAX_ESPESOR} step="0.01" value={c.espesor} required
                onChange={(e) => cambiar(c.id, { espesor: e.target.value })} />
            </label>
            <div className="capa-acciones">
              <button type="button" aria-label={`Subir capa ${i + 1}`} disabled={i === 0} onClick={() => mover(i, -1)}>↑</button>
              <button type="button" aria-label={`Bajar capa ${i + 1}`} disabled={i === capas.length - 1} onClick={() => mover(i, 1)}>↓</button>
              <button type="button" aria-label={`Quitar capa ${i + 1}`} disabled={capas.length === 1}
                onClick={() => editar(capas.filter((x) => x.id !== c.id))}>✕</button>
            </div>
          </div>
        ))}
      </div>

      <button type="button" className="boton-secundario" disabled={capas.length >= MAX_CAPAS}
        onClick={() => editar([...capas, crearCapa(capas.at(-1).material, 1)])}>
        + Agregar capa
      </button>

      <BarraCapas capas={capas.map((c) => [c.material, Number(c.espesor) || 0])} />

      <p className={total > MAX_ESPESOR ? 'error' : 'form-note'}>
        {capas.length} {capas.length === 1 ? 'capa' : 'capas'} · espesor total {total} cm
        {total > MAX_ESPESOR && ` (el máximo es ${MAX_ESPESOR} cm)`} · el haz entra por la capa 1
      </p>
    </fieldset>
  )
}
