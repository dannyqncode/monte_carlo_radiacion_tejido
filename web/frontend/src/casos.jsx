// Casos anatómicos ya calculados con los scripts de partes/: muslo (capas) y TC de cráneo (vóxeles).
import { useEffect, useState } from 'react'
import Plot from './grafica'
import { CONFIG, eje, layoutBase } from './estiloGraficas'
import { NOMBRE_TEJIDO, bandasCapas } from './capasDatos'

const COLOR_ORGANO = { cristalino: '#4d9fff', retina: '#ff6b5b', humor_vitreo: '#a7b4c2', cerebro: '#e2a229' }
const miles = (n) => n.toLocaleString('es')

function cociente(a, sa, b, sb) {
  const r = a / b
  return [r, r * Math.hypot(sa / a, sb / b)]
}

function Pestanas({ opciones, valor, cambiar }) {
  return (
    <div className="pestanas" role="tablist">
      {opciones.map(([clave, texto]) => (
        <button key={clave} type="button" role="tab" aria-selected={valor === clave}
          className={valor === clave ? 'activa' : ''} onClick={() => cambiar(clave)}>
          {texto}
        </button>
      ))}
    </div>
  )
}

const TITULO_GIF = { 'animacion_3d.gif': 'Vista 3D', 'animacion.gif': 'Vista 2D', 'animacion_ojo.gif': 'Detalle del ojo' }

function Animaciones({ parte, d, api }) {
  const base = `${api}/figuras/anatomia/${parte}/animacion`
  const gifs = Object.keys(TITULO_GIF).filter((g) => d.gifs.includes(g))
  return (
    <>
      {gifs.length > 0 && <h4>Fotones en movimiento (60 keV)</h4>}
      <div className="animaciones-caso">
        {gifs.map((g) => (
          <figure className="figura-caso" key={g}>
            <img src={`${base}/${g}`} alt={`Animación de fotones: ${TITULO_GIF[g]}`} loading="lazy" />
            <figcaption>{TITULO_GIF[g]}</figcaption>
          </figure>
        ))}
      </div>
      {gifs.length > 0 && (
        <p className="result-note">
          Azul: Compton. Verde: Rayleigh. Rojo: fotoeléctrico. La velocidad es solo visual.
        </p>
      )}
      {d.visor && (
        <a className="boton-secundario enlace-visor" href={`${base}/visor_3d.html`} target="_blank" rel="noreferrer">
          Abrir el visor 3D interactivo ↗
        </a>
      )}
    </>
  )
}

// --- Muslo -----------------------------------------------------------------------

function CasoMuslo({ d, api }) {
  const [energia, setEnergia] = useState(60)
  const c = d.casos[String(energia)]
  const capas = d.capas
  const posterior = 5
  const [r, sr] = cociente(c.con.dosis_capa[posterior], c.con.error_capa[posterior],
    c.sin.dosis_capa[posterior], c.sin.error_capa[posterior])
  const escalon = (perfil) => [...perfil, perfil[perfil.length - 1]]
  const curvaCociente = d.energias.map((e) => {
    const k = d.casos[String(e)]
    return cociente(k.con.dosis_capa[posterior], k.con.error_capa[posterior], k.sin.dosis_capa[posterior], k.sin.error_capa[posterior])
  })

  return (
    <div className="result-content">
      <p>
        Siete capas de tejido ICRU-44 (grasa, cuádriceps, fémur con cavidad medular, músculo posterior, grasa) en un
        bloque de {d.lado_cm} × {d.lado_cm} cm. Se compara con el mismo muslo sin fémur (hueso sustituido por músculo).
        Es la misma geometría del selector «Muslo» de la sección 01, pero aquí los parámetros son fijos.
        Cada caso: {miles(d.historias)} historias en 10 lotes independientes.
      </p>
      <label className="selector-corto">
        Energía del haz
        <select value={energia} onChange={(e) => setEnergia(Number(e.target.value))}>
          {d.energias.map((e) => <option key={e} value={e}>{e} keV</option>)}
        </select>
      </label>

      <div className="result-grid">
        <div className="metric">
          <span>Energía depositada por fotón (con fémur)</span>
          <strong>{c.con.edep_kev.toFixed(2)} ± {c.con.edep_error_kev.toFixed(2)} keV</strong>
        </div>
        <div className="metric">
          <span>Fracción del haz depositada</span>
          <strong>{(100 * c.con.edep_kev / energia).toFixed(1)} %</strong>
        </div>
        <div className="metric">
          <span>Dosis en el músculo posterior respecto al caso sin fémur</span>
          <strong>{(100 * r).toFixed(1)} ± {(100 * sr).toFixed(1)} %</strong>
        </div>
      </div>

      <div className="dos-columnas">
        <Plot
          data={[
            { x: d.bordes_cm, y: escalon(c.con.perfil), type: 'scatter', mode: 'lines', line: { shape: 'hv', color: '#e8edf5', width: 2 }, name: 'Con fémur' },
            { x: d.bordes_cm, y: escalon(c.sin.perfil), type: 'scatter', mode: 'lines', line: { shape: 'hv', color: '#8aa0b8', width: 2, dash: 'dash' }, name: 'Sin fémur (músculo)' }
          ]}
          layout={layoutBase(`Dosis en profundidad a ${energia} keV`, {
            height: 380,
            xaxis: eje('Profundidad z (cm)'), yaxis: eje('D(z) (Gy por fotón)', { type: 'log', exponentformat: 'e' }),
            shapes: bandasCapas(capas),
            legend: { orientation: 'h', x: 0.5, xanchor: 'center', y: -0.3 }, margin: { l: 75, r: 25, t: 60, b: 95 }
          })}
          config={CONFIG}
        />
        <Plot
          data={[{
            x: d.energias, y: curvaCociente.map(([x]) => 100 * x),
            error_y: { type: 'data', array: curvaCociente.map(([, s]) => 100 * s), visible: true, color: '#55e0c2' },
            type: 'scatter', mode: 'lines+markers', line: { color: '#29c9e8', width: 2 }, marker: { size: 8 },
            hovertemplate: '%{x} keV: %{y:.1f} %<extra></extra>'
          }]}
          layout={layoutBase('Dosis tras el fémur', {
            height: 380,
            xaxis: eje('Energía del haz (keV)'), yaxis: eje('% de la dosis sin fémur', { range: [0, 100] }),
            margin: { l: 75, r: 25, t: 60, b: 95 }
          })}
          config={CONFIG}
        />
      </div>

      <h4>Dosis por capa a {energia} keV</h4>
      <div className="tabla-contenedor">
        <table className="tabla-comparacion">
          <thead>
            <tr><th>Capa</th><th>Espesor (cm)</th><th>Con fémur (Gy/fotón)</th><th>Sin fémur (Gy/fotón)</th></tr>
          </thead>
          <tbody>
            {d.nombres.map((nombre, i) => (
              <tr key={nombre}>
                <td>{nombre}</td>
                <td>{capas[i][1]}</td>
                <td>{c.con.dosis_capa[i].toExponential(3)} ± {c.con.error_capa[i].toExponential(1)}</td>
                <td>{c.sin.dosis_capa[i].toExponential(3)} ± {c.sin.error_capa[i].toExponential(1)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <Animaciones parte="muslo" d={d.animacion} api={api} />

      <h4>Origen de la geometría</h4>
      <p>
        Diámetro: circunferencia media de 51.7 cm en hombres ≥ 20 años (McDowell et al., 2009), suponiendo sección
        circular. Grasa y músculo anterior: 9.9 ± 4.7 y 28.6 ± 7.1 mm por resonancia (Mechelli et al., 2019). Fémur:
        lectura aproximada de figuras de Pueyo et al. (2003). La grasa posterior se supone igual a la anterior y el
        músculo posterior se obtiene por diferencia.
      </p>
      <p className="approximation">
        Caso ilustrativo, no clínico: capas planas en lugar de un fémur cilíndrico, fuentes de poblaciones distintas,
        sin piel, cavidad medular como adiposo, haz monoenergético y deposición local de la energía.
      </p>
    </div>
  )
}

// --- Cráneo -----------------------------------------------------------------------

const ESCENARIOS = [
  ['energia', 'Energía'],
  ['posicion', 'Altura del corte'],
  ['direccion', 'Dirección del haz'],
  ['inclinacion', 'Inclinación del gantry']
]
const DIRECCIONES = [['frente', 'De frente'], ['atras', 'Desde atrás'], ['giro', 'Girando 360°']]

function trazasOrganos(d, grupo, claves, x, organos, porCm = false, barras = false) {
  return organos.map((o) => {
    const f = (k) => (porCm ? grupo[k].barrido_cm : 1)
    return {
      x, y: claves.map((k) => grupo[k].dosis[o][0] * f(k)),
      error_y: { type: 'data', array: claves.map((k) => grupo[k].dosis[o][1] * f(k)), visible: true },
      type: barras ? 'bar' : 'scatter', mode: barras ? undefined : 'lines+markers', name: d.organos[o],
      marker: { color: COLOR_ORGANO[o], size: 7 }, line: { color: COLOR_ORGANO[o], width: 2 },
      hovertemplate: `${d.organos[o]}: %{y:.3e}<extra></extra>`
    }
  })
}

function GraficaCraneo({ d, escenario }) {
  const todos = Object.keys(d.organos)
  const log = { type: 'log', exponentformat: 'e' }
  const leyenda = { legend: { orientation: 'h', x: 0.5, xanchor: 'center', y: -0.25 }, margin: { l: 80, r: 25, t: 60, b: 95 } }

  if (escenario === 'energia') {
    const claves = Object.keys(d.energia).sort((a, b) => a - b)
    return <Plot data={trazasOrganos(d, d.energia, claves, claves.map(Number), todos)} config={CONFIG}
      layout={layoutBase('Barrido completo de la cabeza, tubo girando', {
        height: 420, xaxis: eje('Energía de los fotones (keV)'), yaxis: eje('Dosis por fotón emitido (Gy)', log), ...leyenda
      })} />
  }
  if (escenario === 'posicion') {
    const claves = Object.keys(d.posicion).sort((a, b) => a - b)
    const { z_cm: z, radio_cm: r, cristalino_semieje_z_cm: c } = d.ojo
    const franja = (a, b, op) => ({ type: 'rect', xref: 'x', yref: 'paper', x0: a, x1: b, y0: 0, y1: 1, layer: 'below',
      fillcolor: '#4d9fff', opacity: op, line: { width: 0 } })
    return <Plot data={trazasOrganos(d, d.posicion, claves, claves.map(Number), ['cristalino', 'retina'])} config={CONFIG}
      layout={layoutBase('Un corte de 1 cm a 60 keV, tubo girando', {
        height: 420, xaxis: eje('Altura del corte respecto del centro de los ojos (cm)'),
        yaxis: eje('Dosis por fotón emitido (Gy)', log), shapes: [franja(z - r, z + r, 0.08), franja(z - c, z + c, 0.15)],
        annotations: [{ x: z, y: 1, xref: 'x', yref: 'paper', yanchor: 'bottom', text: 'ojo', showarrow: false, font: { color: '#8aa0b8' } }],
        ...leyenda
      })} />
  }
  if (escenario === 'direccion') {
    return <Plot data={trazasOrganos(d, d.direccion, DIRECCIONES.map(([k]) => k), DIRECCIONES.map(([, t]) => t), todos, false, true)}
      config={CONFIG}
      layout={layoutBase('Corte de 1 cm a la altura de los ojos, 60 keV', {
        height: 420, barmode: 'group', xaxis: eje(''), yaxis: eje('Dosis por fotón emitido (Gy)', log), ...leyenda
      })} />
  }
  const claves = Object.keys(d.inclinacion).sort((a, b) => a - b)
  return <Plot data={trazasOrganos(d, d.inclinacion, claves, claves.map((k) => (Number(k) ? `Inclinado ${k}°` : 'Recto')), todos, true, true)}
    config={CONFIG}
    layout={layoutBase('Barrido de la cabeza a 60 keV', {
      height: 420, barmode: 'group', xaxis: eje('Gantry'), yaxis: eje('Dosis por fotón y cm de barrido (Gy·cm)', log), ...leyenda
    })} />
}

const TEXTO_ESCENARIO = {
  energia: 'Barrido de toda la cabeza (15 cm) con el tubo girando, a 50, 60, 80 y 100 keV.',
  posicion: 'Un solo corte de 1 cm desplazado de 0,5 en 0,5 cm: la dosis del cristalino depende sobre todo de si el ojo queda dentro del haz.',
  direccion: 'Corte a la altura de los ojos con el haz fijo de frente, desde atrás (atenuado por toda la cabeza) o girando.',
  inclinacion: 'Barrido con el gantry recto (pasa por las órbitas) o inclinado 20° (las órbitas quedan fuera), a igual número de fotones por cm de barrido. Las coberturas del cerebro no son idénticas.'
}

function CasoCraneo({ d, api }) {
  const [escenario, setEscenario] = useState('inclinacion')
  const inc = d.inclinacion
  const [recto, inclinado] = Object.keys(inc).sort((a, b) => a - b)
  const porCm = (k, o) => inc[k].dosis[o].map((v) => v * inc[k].barrido_cm)
  const [r, sr] = cociente(...porCm(inclinado, 'cristalino'), ...porCm(recto, 'cristalino'))
  const [rr, srr] = cociente(...porCm(inclinado, 'retina'), ...porCm(recto, 'retina'))
  const cubre = (k) => `${(100 * d.cobertura_cerebro[k]).toFixed(1)} %`
  const [ra, sra] = cociente(...d.posicion['0'].dosis.cristalino, ...d.posicion['2'].dosis.cristalino)
  const [rd, srd] = cociente(...d.direccion.frente.dosis.cristalino, ...d.direccion.atras.dosis.cristalino)
  const imagen = (nombre) => d.figuras.includes(`${nombre}.png`) && `${api}/figuras/anatomia/craneo/${nombre}.png`

  return (
    <div className="result-content">
      <p>
        Tomografía de cráneo sin protección ocular. Cabeza de vóxeles de {d.voxel_cm * 10} mm construida con formas
        geométricas (cuero cabelludo, cráneo, líquido cefalorraquídeo, cerebro, senos paranasales, órbitas y ojos con
        esclera, humor vítreo, retina y cristalino) y un tubo que gira alrededor de ella. El transporte usa el seguimiento
        de Woodcock sobre los mismos datos físicos del simulador de capas.
      </p>

      <div className="result-grid">
        <div className="metric">
          <span>Cristalino: gantry inclinado {inclinado}° frente a recto</span>
          <strong>{(100 * r).toFixed(1)} ± {(100 * sr).toFixed(1)} %</strong>
        </div>
        <div className="metric">
          <span>Retina: gantry inclinado {inclinado}° frente a recto</span>
          <strong>{(100 * rr).toFixed(1)} ± {(100 * srr).toFixed(1)} %</strong>
        </div>
        <div className="metric">
          <span>Cristalino: corte en los ojos frente a 2 cm arriba</span>
          <strong>{ra.toFixed(0)} ± {sra.toFixed(0)} veces</strong>
        </div>
        <div className="metric">
          <span>Cristalino: haz de frente frente a haz desde atrás</span>
          <strong>{rd.toFixed(0)} ± {srd.toFixed(0)} veces</strong>
        </div>
      </div>
      <p className="approximation">
        La comparación del gantry no es a igual cobertura: el barrido recto contiene el {cubre(recto)} del volumen del
        cerebro y el inclinado el {cubre(inclinado)}.
      </p>
      <p className="result-note">
        {d.n_escenarios} escenarios, {miles(d.fotones_total)} fotones en total.
      </p>

      <h4>Resultados por escenario</h4>
      <Pestanas opciones={ESCENARIOS} valor={escenario} cambiar={setEscenario} />
      <p className="result-note">{TEXTO_ESCENARIO[escenario]}</p>
      <GraficaCraneo d={d} escenario={escenario} />

      {imagen('inclinacion_gantry') && escenario === 'inclinacion' && (
        <figure className="figura-caso">
          <img src={imagen('inclinacion_gantry')} alt="Mapa de dosis sagital con el gantry recto e inclinado" loading="lazy" />
          <figcaption>Dosis sobre un corte sagital por el ojo derecho: la franja azul es la zona barrida.</figcaption>
        </figure>
      )}

      {imagen('fantoma_tc') && (
        <>
          <h4>El fantoma de cabeza</h4>
          <figure className="figura-caso">
            <img src={imagen('fantoma_tc')} alt="Imágenes de TC sintéticas del fantoma de cabeza" loading="lazy" />
            <figcaption>Imágenes de TC sintéticas: números Hounsfield calculados a 70 keV (ventana 40/200 HU).</figcaption>
          </figure>
        </>
      )}
      {imagen('radiografias') && (
        <figure className="figura-caso figura-media">
          <img src={imagen('radiografias')} alt="Radiografías sintéticas frontal y lateral de la cabeza" loading="lazy" />
          <figcaption>Radiografías sintéticas a 60 keV.</figcaption>
        </figure>
      )}
      <Animaciones parte="craneo" d={d.animacion} api={api} />

      <p className="approximation">
        Dosis por fotón emitido con haz monoenergético. Para expresarla en mGy por examen hace falta el CTDIvol del
        protocolo del tomógrafo. La cabeza tiene dimensiones aproximadas sin contrastar con valores de referencia, y la retina mide 1 mm por el tamaño del vóxel.
        Sin filtro en corbatín y con deposición local: los cocientes describen este modelo, no dosis clínicas.
      </p>
    </div>
  )
}

// --- Otras configuraciones ---------------------------------------------------------

function OtrasConfiguraciones({ filas, visor, api }) {
  const p = (x) => `${(100 * x).toFixed(1)} %`
  return (
    <div className="result-content">
      <p>Corridas de un millón de fotones que muestran el efecto del orden de las capas, la energía y el radio del haz.</p>
      <div className="tabla-contenedor">
        <table className="tabla-comparacion">
          <thead>
            <tr><th>Phantom (cm)</th><th>E (keV)</th><th>Radio (cm)</th><th>E depositada (keV)</th><th>%</th>
              <th>Transmitidos</th><th>Retrodisp.</th><th>Laterales</th></tr>
          </thead>
          <tbody>
            {filas.map((f) => {
              const nombre = f.capas.map(([m, e]) => `${NOMBRE_TEJIDO[m]} ${e}`).join(' · ')
              return (
                <tr key={`${nombre}${f.energia_kev}${f.radio_cm}`}>
                  <td className="celda-phantom">{nombre}</td><td>{f.energia_kev}</td><td>{f.radio_cm}</td>
                  <td>{f.edep_kev.toFixed(3)} ± {f.error_kev.toFixed(3)}</td><td>{(100 * f.edep_kev / f.energia_kev).toFixed(1)}</td>
                  <td>{p(f.transmitidos_z_max)}</td><td>{p(f.retrodispersados_z0)}</td><td>{p(f.laterales)}</td>
                </tr>
              )
            })}
          </tbody>
        </table>
      </div>
      <p className="result-note">
        Al invertir el orden de las capas cambia la energía depositada: al hueso más profundo le llega un haz más atenuado.
        Con un haz más ancho escapan más fotones por los lados.
      </p>
      {visor && (
        <a className="boton-secundario enlace-visor" href={`${api}/figuras/visores_3d/materiales_y_muslo.html`} target="_blank" rel="noreferrer">
          Abrir el visor 3D de los materiales ↗
        </a>
      )}
    </div>
  )
}

export function CasosAnatomicos({ api }) {
  const [datos, setDatos] = useState(null)
  const [error, setError] = useState('')
  const [caso, setCaso] = useState('craneo')

  useEffect(() => {
    fetch(`${api}/casos`)
      .then((r) => { if (!r.ok) throw new Error(); return r.json() })
      .then(setDatos)
      .catch(() => setError('No se pudieron cargar los casos anatómicos.'))
  }, [api])

  if (error) return <p className="error">{error}</p>
  if (!datos) return <p className="form-note">Cargando casos...</p>
  const opciones = [['craneo', 'Cráneo · TC y ojo'], ['muslo', 'Muslo · efecto del fémur'], ['otras', 'Otras configuraciones']]
  const d = datos[caso]
  return (
    <>
      <Pestanas opciones={opciones} valor={caso} cambiar={setCaso} />
      {!d && <p className="aviso-pendiente">Este caso aún no se ha calculado (python partes/{caso}.py).</p>}
      {d && caso === 'muslo' && <CasoMuslo d={d} api={api} />}
      {d && caso === 'otras' && <OtrasConfiguraciones filas={d} visor={datos.visor_materiales} api={api} />}
      {d && caso === 'craneo' && <CasoCraneo d={d} api={api} />}
    </>
  )
}
