// Secciones de resultados de la plataforma: destino de los fotones, interacciones,
// balance, validación Beer-Lambert, comparación de tejidos, descargas y "sobre el modelo".
import { useState } from 'react'
import Plot from './grafica'
import { COLOR_TEJIDO, bandasCapas } from './capasDatos'
import { CONFIG, eje, layoutBase } from './estiloGraficas'

const COLOR_EVENTO = { compton: '#1f77b4', rayleigh: '#2ca02c', fotoelectrico: '#d62728' }
const ACENTO = '#34d5e4'
const pct = (x, d = 1) => `${(100 * x).toFixed(d)} %`

// --- Destino de los fotones e interacciones -----------------------------------------

export function DestinoFotones({ resultado }) {
  const n = resultado.n_fotones
  const t = resultado.terminaciones
  const e = resultado.escapes
  const categorias = [
    ['Absorbidos (fotoeléctrico)', t.absorbido],
    ['Transmitidos (salen por el fondo)', e.transmitidos_z_max],
    ['Retrodispersados (vuelven a la entrada)', e.retrodispersados_z0],
    ['Escapan por los lados', e.laterales]
  ]
  const otros = t.corte_energia + t.limite_eventos + t.error_numerico
  if (otros > 0) categorias.push(['Corte o límite', otros])
  const fracciones = categorias.map(([, c]) => c / n)

  return (
    <Plot
      data={[{
        type: 'bar',
        orientation: 'h',
        y: categorias.map(([nombre]) => nombre),
        x: fracciones.map((f) => 100 * f),
        text: categorias.map(([, c], i) => `${pct(fracciones[i])} (${c})`),
        textposition: 'outside',
        marker: { color: ACENTO },
        hovertemplate: '%{y}: %{x:.1f} %<extra></extra>'
      }]}
      layout={layoutBase('¿Qué les pasa a los fotones?', {
        xaxis: eje('Porcentaje de fotones (%)', { range: [0, 100 * Math.max(...fracciones) + 35] }),
        yaxis: { autorange: 'reversed', automargin: true },
        margin: { l: 20, r: 25, t: 60, b: 55 }
      })}
      config={CONFIG}
      style={{ width: '100%', height: 360 }}
    />
  )
}

export function GraficaInteracciones({ eventos }) {
  const tipos = [['Compton', 'compton'], ['Rayleigh', 'rayleigh'], ['Fotoeléctrico', 'fotoelectrico']]
  const total = tipos.reduce((s, [, k]) => s + eventos[k], 0)
  return (
    <Plot
      data={[{
        type: 'bar',
        x: tipos.map(([nombre]) => nombre),
        y: tipos.map(([, k]) => eventos[k]),
        text: tipos.map(([, k]) => `${eventos[k]} (${pct(total ? eventos[k] / total : 0)})`),
        textposition: 'outside',
        marker: { color: tipos.map(([, k]) => COLOR_EVENTO[k]) },
        hovertemplate: '%{x}: %{y} interacciones<extra></extra>'
      }]}
      layout={layoutBase('Interacciones registradas', {
        yaxis: eje('Número de interacciones', { rangemode: 'tozero' }),
        xaxis: { automargin: true }
      })}
      config={CONFIG}
      style={{ width: '100%', height: 360 }}
    />
  )
}

export function BalanceEnergia({ resultado }) {
  const b = resultado.balance_kev
  return (
    <div className="result-grid">
      <div className="metric"><span>Energía incidente</span><strong>{b.incidente.toFixed(0)} keV</strong></div>
      <div className="metric">
        <span>Depositada en el tejido</span>
        <strong>{b.depositada.toFixed(0)} keV ({pct(b.depositada / b.incidente)})</strong>
      </div>
      <div className="metric">
        <span>Escapa con los fotones</span>
        <strong>{b.escapada.toFixed(0)} keV ({pct(b.escapada / b.incidente)})</strong>
      </div>
      <div className="metric">
        <span>Error del balance</span>
        <strong>{resultado.balance_error_relativo.toExponential(1)}</strong>
      </div>
    </div>
  )
}

// --- Validación en vivo ----------------------------------------------------------------

export function ValidacionBeerLambert({ bl, capas }) {
  const z = bl.transmision_z_score
  const varias = bl.n_capas > 1
  const coincide = Math.abs(z) < 3
  return (
    <>
      <Plot
        data={[
          {
            x: bl.z_cm, y: bl.teorico, type: 'scatter', mode: 'lines', name: varias ? 'Teoría: e^(−Σμᵢzᵢ)' : 'Teoría: e^(−μz)',
            line: { color: '#e2a229', width: 2.5 }
          },
          {
            x: bl.z_cm, y: bl.simulado, type: 'scatter', mode: 'markers', name: 'Simulación',
            marker: { color: ACENTO, size: 8 },
            error_y: { type: 'data', array: bl.sigma, visible: true, color: ACENTO }
          }
        ]}
        layout={layoutBase('Fotones que aún no han interactuado: simulación frente a Beer–Lambert', {
          xaxis: eje('Profundidad z (cm)'),
          yaxis: eje('Fracción de fotones primarios', { type: 'log', exponentformat: 'e' }),
          legend: { x: 0.98, xanchor: 'right', y: 0.98 },
          shapes: bandasCapas(capas)
        })}
        config={CONFIG}
        style={{ width: '100%', height: 360 }}
      />
      <p className={coincide ? 'veredicto veredicto-ok' : 'veredicto veredicto-aviso'}>
        {coincide ? '✔ ' : '⚠ '}
        Transmisión sin colisión a través de todo el espesor: simulada {bl.transmision_simulada.toFixed(4)},
        teórica {varias ? 'e^(−Σμᵢeᵢ)' : 'e^(−μL)'} = {bl.transmision_teorica.toFixed(4)}
        {' '}({varias ? 'μ promedio' : 'μ'} = {bl.mu_cm.toFixed(4)} cm⁻¹ del NIST).
        Diferencia de {Math.abs(z).toFixed(1)} desviaciones estándar
        {coincide ? ': la simulación coincide con la teoría.' : ': mayor de lo esperado, conviene revisar.'}
      </p>
    </>
  )
}

// --- Comparación de tejidos ------------------------------------------------------------

export function ComparacionTejidos({ api, energia, espesor, semilla, haz }) {
  const [datos, setDatos] = useState(null)
  const [parametros, setParametros] = useState(null)
  const [cargando, setCargando] = useState(false)
  const [error, setError] = useState('')
  const N_FOTONES = 10000

  async function comparar() {
    setCargando(true)
    setError('')
    const p = { ...haz, energia_kev: Number(energia), espesor_cm: Number(espesor), semilla: Number(semilla), n_fotones: N_FOTONES }
    try {
      const respuesta = await fetch(`${api}/comparar`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(p)
      })
      const json = await respuesta.json()
      if (!respuesta.ok) throw new Error(json.detail || 'Error al comparar los tejidos')
      setDatos(json)
      setParametros(p)
    } catch (err) {
      setError(err.message)
    } finally {
      setCargando(false)
    }
  }

  const tejidos = datos ? Object.entries(datos) : []

  return (
    <>
      <div className="trajectory-controls">
        <button type="button" className="boton-principal" onClick={comparar} disabled={cargando}>
          {cargando ? 'SIMULANDO LOS 4 TEJIDOS...' : 'COMPARAR LOS 4 TEJIDOS'}
        </button>
        <p className="form-note">
          Bloques homogéneos con el haz, la sección, el espesor total y la semilla de la configuración, con {N_FOTONES.toLocaleString('es')} fotones
          por tejido (unos segundos).
        </p>
        {error && <p className="error">{error}</p>}
      </div>

      {datos && (
        <div className="result-content">
          <h4>
            {parametros.energia_kev} keV · bloque de {parametros.espesor_cm} cm ·
            {' '}{parametros.n_fotones.toLocaleString('es')} fotones por tejido
          </h4>

          <div className="dos-columnas">
            <Plot
              data={tejidos.map(([clave, t]) => ({
                type: 'bar', name: t.nombre, x: [t.nombre], y: [100 * t.fraccion_energia],
                text: [pct(t.fraccion_energia)], textposition: 'outside',
                marker: { color: COLOR_TEJIDO[clave] },
                error_y: { type: 'data', array: [100 * t.error_estandar_kev / parametros.energia_kev], visible: true },
                hovertemplate: `${t.nombre}: %{y:.1f} % de la energía<extra></extra>`
              }))}
              layout={layoutBase('Energía depositada en cada tejido', {
                yaxis: eje('% de la energía incidente', { range: [0, 105] }),
                showlegend: false
              })}
              config={CONFIG}
              style={{ width: '100%', height: 360 }}
            />
            <Plot
              data={tejidos.map(([clave, t]) => ({
                type: 'scatter', mode: 'lines', name: t.nombre,
                x: t.perfil_z.profundidad_cm, y: t.perfil_z.dosis_gy_por_foton,
                line: { color: COLOR_TEJIDO[clave], width: 2.5 },
                hovertemplate: `${t.nombre}<br>z = %{x:.1f} cm<br>D = %{y:.2e} Gy/fotón<extra></extra>`
              }))}
              layout={layoutBase('Dosis en profundidad D(z)', {
                xaxis: eje('Profundidad z (cm)'),
                yaxis: eje('Dosis (Gy/fotón)', { type: 'log', exponentformat: 'e' }),
                legend: { orientation: 'h', x: 0.5, xanchor: 'center', y: -0.34 },
                margin: { l: 75, r: 25, t: 60, b: 105 }
              })}
              config={CONFIG}
              style={{ width: '100%', height: 360 }}
            />
          </div>

          <div className="tabla-contenedor">
            <table className="tabla-comparacion">
              <thead>
                <tr>
                  <th>Tejido</th><th>ρ (g/cm³)</th><th>μ (cm⁻¹)</th><th>Prob. fotoeléctrica</th>
                  <th>Absorbidos</th><th>Transmitidos</th><th>Retrodispersados</th>
                  <th>Energía depositada por fotón</th><th>Dosis media (Gy/fotón)</th>
                </tr>
              </thead>
              <tbody>
                {tejidos.map(([clave, t]) => (
                  <tr key={clave}>
                    <td><span className="punto-color" style={{ background: COLOR_TEJIDO[clave] }} />{t.nombre}</td>
                    <td>{t.densidad_g_cm3.toFixed(2)}</td>
                    <td>{t.mu_cm.toFixed(3)}</td>
                    <td>{pct(t.prob_fotoelectrica)}</td>
                    <td>{pct(t.absorbidos)}</td>
                    <td>{pct(t.transmitidos)}</td>
                    <td>{pct(t.retrodispersados)}</td>
                    <td>{t.energia_depositada_kev.toFixed(2)} ± {t.error_estandar_kev.toFixed(2)} keV</td>
                    <td>{t.dosis_media_gy_por_foton.toExponential(2)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <p className="result-note">
            El hueso cortical absorbe mucha más energía porque contiene calcio (Z = 20) y fósforo (Z = 15):
            la probabilidad del efecto fotoeléctrico crece muy rápido con el número atómico Z.
          </p>
        </div>
      )}
    </>
  )
}

// --- Descargas -----------------------------------------------------------------------

function descargar(nombreArchivo, contenido, tipo) {
  const url = URL.createObjectURL(new Blob([contenido], { type: tipo }))
  const enlace = document.createElement('a')
  enlace.href = url
  enlace.download = nombreArchivo
  enlace.click()
  URL.revokeObjectURL(url)
}

export function BotonesDescarga({ resultado }) {
  const c = resultado.configuracion
  const base = `${c.capas.length > 1 ? 'multicapa' : c.capas[0][0]}_${c.energia_kev}keV_N${resultado.n_fotones}`
  const csv = () => {
    const p = resultado.perfil_z
    const filas = p.profundidad_cm.map((z, i) =>
      `${z},${p.dosis_gy_por_foton[i]},${p.incertidumbre_gy_por_foton[i]}`)
    return ['z_cm,dosis_gy_por_foton,incertidumbre_gy_por_foton', ...filas].join('\n')
  }
  return (
    <div className="descargas">
      <button type="button" className="boton-secundario"
        onClick={() => descargar(`${base}_resultados.json`, JSON.stringify(resultado, null, 2), 'application/json')}>
        ⬇ Descargar resultados (JSON)
      </button>
      <button type="button" className="boton-secundario"
        onClick={() => descargar(`${base}_perfil_z.csv`, csv(), 'text/csv')}>
        ⬇ Descargar D(z) (CSV)
      </button>
    </div>
  )
}

// --- Sobre el modelo -------------------------------------------------------------------

const VALIDACIONES = [
  ['Coeficientes de interacción', 'Interpolación frente a 240 valores de NIST XCOM: error ≤ 0.45 %.'],
  ['Ley de Beer–Lambert', 'Los fotones sin colisión siguen e^(−μz), también a través de varias capas.'],
  ['Dispersión Compton', 'Ángulos muestreados frente a Klein–Nishina: prueba χ² con p = 0.29–0.43.'],
  ['Energía transferida', 'Frente a μen/ρ del NIST (agua, 1–300 keV): diferencia ≤ 1.25 %.'],
  ['Conservación de la energía', 'Energía incidente = depositada + escapada, con error < 3 × 10⁻¹⁴.'],
  ['Estadística', 'La incertidumbre baja como 1/√N y coincide con la dispersión de réplicas independientes.'],
  ['Transporte en vóxeles', 'El seguimiento de Woodcock sigue e^(−Σμᵢ Lᵢ) y da la misma energía por capa que el motor de capas, dentro del error estadístico.']
]

const LIMITACIONES = [
  'No se transportan los electrones: su energía se deposita en el punto de interacción (aproximación de deposición local).',
  'La dispersión Rayleigh usa una distribución angular aproximada (sin factores de forma atómicos).',
  'No hay fluorescencia de rayos X, y en Compton el electrón se supone libre.',
  'La dosis de los fotones dispersados no se ha comparado con una referencia independiente.',
  'No se ha comparado todavía con otros códigos (Geant4, EGSnrc) ni con mediciones.',
  'Haces monoenergéticos; la cabeza y el muslo son fantomas geométricos, no anatomía de pacientes.',
  'Es un modelo de estudio: no es una herramienta clínica.'
]

export function SobreModelo() {
  return (
    <div className="result-content">
      <h4>Validaciones del simulador</h4>
      <div className="tarjetas-modelo">
        {VALIDACIONES.map(([titulo, texto]) => (
          <div className="metric" key={titulo}>
            <span>✔ {titulo}</span>
            <p>{texto}</p>
          </div>
        ))}
      </div>

      <h4>Datos físicos</h4>
      <p>
        Coeficientes de interacción de la base NIST XCOM y tejidos de referencia ICRU-44 (densidad y
        composición de NISTIR 5632). Energías de 1 a 300 keV. Constantes físicas de CODATA 2018.
      </p>

      <h4>Limitaciones</h4>
      <ul className="lista-limitaciones">
        {LIMITACIONES.map((texto) => <li key={texto}>{texto}</li>)}
      </ul>
    </div>
  )
}
