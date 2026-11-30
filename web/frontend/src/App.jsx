
import { useEffect, useRef, useState } from 'react'
import Plot from './grafica'
import './App.css'
import { ESCALA_DOSIS } from './estiloGraficas'
import {
  BalanceEnergia, BotonesDescarga, ComparacionTejidos, DestinoFotones,
  GraficaInteracciones, SobreModelo, ValidacionBeerLambert
} from './secciones'
import { BarraCapas, ConstructorCapas } from './capas'
import { CasosAnatomicos } from './casos'
import { MAX_ESPESOR, NOMBRE_TEJIDO, bandasCapas, capasParaApi, crearCapa, totalCapas } from './capasDatos'

// Dirección del backend. Al publicar, se define VITE_API_URL en un archivo .env
const API = import.meta.env.VITE_API_URL ?? 'http://127.0.0.1:8000'

const COLOR_EVENTO = { compton: '#1f77b4', rayleigh: '#2ca02c', fotoelectrico: '#d62728' }
const NOMBRE_EVENTO = { compton: 'Compton', rayleigh: 'Rayleigh', fotoelectrico: 'Fotoeléctrico' }

// El backend envía las matrices como [ix][iy], pero Plotly dibuja z[fila][columna]
// con las filas en el eje y: hay que transponer para que x e y no se intercambien.
function transponer(matriz) {
  return matriz?.[0]?.map((_, j) => matriz.map((fila) => fila[j]))
}

const alturaHaz = (espesor) => Math.max(1, 0.3 * espesor)

// Bloque (aristas), planos entre capas, haz incidente, trayectorias e interacciones
function trazasTrayectorias(datos) {
  const caja = { x: [], y: [], z: [] }
  const planos = { x: [], y: [], z: [] }
  const vertices = []
  const total = datos.capas.reduce((s, c) => s + c.espesor_cm, 0)
  const m = datos.lado_cm / 2
  const h = alturaHaz(total)
  for (const x of [-m, m]) for (const y of [-m, m]) for (const z of [0, total]) vertices.push([x, y, z])
  let zPlano = 0
  datos.capas.slice(0, -1).forEach((c) => {
    zPlano += c.espesor_cm
    planos.x.push(-m, m, m, -m, -m, null)
    planos.y.push(-m, -m, m, m, -m, null)
    planos.z.push(zPlano, zPlano, zPlano, zPlano, zPlano, null)
  })
  vertices.forEach((a, i) => vertices.slice(i + 1).forEach((b) => {
    if (a.filter((v, k) => v !== b[k]).length === 1) {
      caja.x.push(a[0], b[0], null); caja.y.push(a[1], b[1], null); caja.z.push(a[2], b[2], null)
    }
  }))

  const lineas = { x: [], y: [], z: [] }
  const eventos = Object.fromEntries(Object.keys(COLOR_EVENTO).map((e) => [e, { x: [], y: [], z: [], text: [] }]))
  const escapes = { x: [], y: [], z: [], text: [] }
  datos.fotones.forEach((foton, i) => {
    foton.xyz.forEach(([x, y, z]) => { lineas.x.push(x); lineas.y.push(y); lineas.z.push(z) })
    lineas.x.push(null); lineas.y.push(null); lineas.z.push(null)
    foton.eventos.forEach((evento, j) => {
      const [x, y, z] = foton.xyz[j]
      const energia = foton.energia_kev[j].toFixed(1)
      const destino = eventos[evento] ?? (evento === 'escapado' ? escapes : null)
      if (!destino) return
      destino.x.push(x); destino.y.push(y); destino.z.push(z)
      destino.text.push(evento === 'escapado'
        ? `Fotón ${i + 1}<br>Escapa con E = ${energia} keV`
        : `Fotón ${i + 1}<br>${NOMBRE_EVENTO[evento]}<br>E incidente = ${energia} keV`)
    })
  })

  return [
    { ...caja, type: 'scatter3d', mode: 'lines', line: { color: '#9a9a9a', width: 3 }, hoverinfo: 'skip', showlegend: false },
    { ...planos, type: 'scatter3d', mode: 'lines', line: { color: '#c4c4c4', width: 2 }, hoverinfo: 'skip', showlegend: false },
    { x: [-datos.radio_haz_cm, -datos.radio_haz_cm, null, 0, 0, null, datos.radio_haz_cm, datos.radio_haz_cm], y: [0, 0, null, 0, 0, null, 0, 0], z: [-h, -0.07 * h, null, -h, -0.07 * h, null, -h, -0.07 * h],
      type: 'scatter3d', mode: 'lines', name: 'Haz', line: { color: '#141414', width: 6 }, hoverinfo: 'name' },
    { ...lineas, type: 'scatter3d', mode: 'lines', line: { color: '#8a8a8a', width: 2 }, hoverinfo: 'skip', showlegend: false },
    ...Object.entries(eventos).map(([evento, d]) => ({
      ...d, type: 'scatter3d', mode: 'markers', name: NOMBRE_EVENTO[evento],
      marker: { size: 4, color: COLOR_EVENTO[evento] }, hoverinfo: 'text'
    })),
    { ...escapes, type: 'scatter3d', mode: 'markers', name: 'Escape',
      marker: { size: 4, color: '#444444', symbol: 'x' }, hoverinfo: 'text' }
  ]
}

function App() {
  const [materiales, setMateriales] = useState([])
  const [energia, setEnergia] = useState(60)
  const [fotones, setFotones] = useState(1000)
  const [partes, setPartes] = useState({})
  const [parte, setParte] = useState('')
  const [capas, setCapas] = useState(() => [crearCapa('agua', 10)])
  const [lado, setLado] = useState(10)
  const [radioHaz, setRadioHaz] = useState(1)
  const [corte, setCorte] = useState(1)
  const [modeloRayleigh, setModeloRayleigh] = useState('thomson')
  const [semilla, setSemilla] = useState(12345)
  const [cargando, setCargando] = useState(false)
  const [progreso, setProgreso] = useState(null)
  const [cancelando, setCancelando] = useState(false)
  const [avisoSimulacion, setAvisoSimulacion] = useState('')
  const trabajoActual = useRef(null)
  const [resultado, setResultado] = useState(null)
  const [profundidadSeleccionada, setProfundidadSeleccionada] = useState(0)
  const [error, setError] = useState('')
    // Estados para la visualización 3D de trayectorias
  const [trayectorias3D, setTrayectorias3D] = useState(null)
  const [casoTrayectorias, setCasoTrayectorias] = useState('configurado')
  const [cargandoTrayectorias, setCargandoTrayectorias] = useState(false)
  const [errorTrayectorias, setErrorTrayectorias] = useState('')
  const [escalaLog, setEscalaLog] = useState(true)
  const total = totalCapas(capas)
  const nombrePhantom = parte ? partes[parte]?.nombre
    : capas.length === 1 ? NOMBRE_TEJIDO[capas[0].material] : `Phantom de ${capas.length} capas`
  const haz = {
    lado_cm: Number(lado),
    radio_haz_cm: Number(radioHaz),
    corte_kev: Number(corte),
    modelo_rayleigh: modeloRayleigh
  }
  const porcentaje = progreso ? 100 * progreso.hechos / progreso.total : 0
  const restante = progreso?.hechos > 0 && progreso.hechos < progreso.total
    ? progreso.transcurrido_s * (progreso.total - progreso.hechos) / progreso.hechos : null
  const solicitudTrayectorias = {
    ...haz,
    energia_kev: Number(energia),
    n_fotones: 30,
    capas: casoTrayectorias === 'configurado'
      ? capasParaApi(capas) : [{ material: casoTrayectorias, espesor_cm: total }],
    semilla: Number(semilla)
  }
  const totalMostrado = trayectorias3D?.capas.reduce((s, c) => s + c.espesor_cm, 0) ?? 10
  const ladoMostrado = trayectorias3D?.lado_cm ?? 10
  const corteDosis = resultado?.cortes_profundidad?.dosis_gy_por_foton
  const profundidades = resultado?.cortes_profundidad?.z_cm ?? []
  const profundidadActual = profundidades[profundidadSeleccionada] ?? 0
  // corte a la profundidad elegida, transpuesto a [iy][ix] para Plotly
  const corteActual = transponer(corteDosis?.map(
    fila => fila.map(
      columna => columna[profundidadSeleccionada]
    )
  ))

  useEffect(() => {
    fetch(`${API}/materiales`)
      .then((respuesta) => {
        if (!respuesta.ok) throw new Error('No se pudieron cargar los materiales')
        return respuesta.json()
      })
      .then((datos) => setMateriales(datos.materiales))
      .catch(() => setError('No se pudo conectar con el servidor de Python.'))

    fetch(`${API}/anatomia`)
      .then((respuesta) => (respuesta.ok ? respuesta.json() : { partes: {} }))
      .then((datos) => setPartes(datos.partes))
      .catch(() => setPartes({}))
  }, [])

  async function ejecutarSimulacion(evento) {
    evento.preventDefault()
    const anterior = resultado
    setCargando(true)
    setCancelando(false)
    setError('')
    setAvisoSimulacion('')
    setResultado(null)
    setProgreso({ hechos: 0, total: Number(fotones), transcurrido_s: 0 })

    try {
      const respuesta = await fetch(`${API}/simulaciones`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          ...haz,
          energia_kev: Number(energia),
          n_fotones: Number(fotones),
          capas: capasParaApi(capas),
          semilla: Number(semilla),
          voxeles: [20, 20, 50],
          n_trayectorias: 30
        })
      })
      const trabajo = await respuesta.json()
      if (!respuesta.ok) throw new Error(trabajo.detail || 'Error al iniciar la simulación')
      trabajoActual.current = trabajo.id

      while (true) {
        await new Promise((listo) => setTimeout(listo, 250))
        const consulta = await fetch(`${API}/simulaciones/${trabajo.id}`)
        const datos = await consulta.json()
        if (!consulta.ok) throw new Error(datos.detail || 'Se perdió la simulación')
        setProgreso(datos)
        if (datos.estado === 'error') throw new Error(datos.error)
        if (datos.estado === 'terminado') {
          setResultado(datos.resultado)
          break
        }
        if (datos.estado === 'cancelado') {
          setResultado(anterior)
          setAvisoSimulacion(anterior
            ? 'Simulación cancelada. Se mantienen los resultados anteriores.'
            : 'Simulación cancelada.')
          break
        }
      }
    } catch (err) {
      setError(err.message)
    } finally {
      trabajoActual.current = null
      setCargando(false)
      setCancelando(false)
      setProgreso(null)
    }
  }

  async function cancelarSimulacion() {
    if (!trabajoActual.current) return
    setCancelando(true)
    try {
      await fetch(`${API}/simulaciones/${trabajoActual.current}`, { method: 'DELETE' })
    } catch {
      setCancelando(false)
    }
  }


  async function cargarTrayectorias() {
    setCargandoTrayectorias(true)
    setErrorTrayectorias('')

    try {
      const respuesta = await fetch(`${API}/trayectorias-3d`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(solicitudTrayectorias)
      })

      const datos = await respuesta.json()

      if (!respuesta.ok) {
        throw new Error(datos.detail || 'Error al cargar las trayectorias')
      }

      setTrayectorias3D({
        ...datos,
        nombre: casoTrayectorias === 'configurado' ? nombrePhantom : NOMBRE_TEJIDO[casoTrayectorias],
        firma: JSON.stringify(solicitudTrayectorias)
      })

    } catch (err) {
      setErrorTrayectorias(err.message)
    } finally {
      setCargandoTrayectorias(false)
    }
  }

  return (
    <main className="app">
      <header className="header">
        <div className="brand">
          <img className="logo-escudo" src="/logos/escudo-blanco.png" alt="Universidad de Nariño" />
          <div>
            <h1>MONTE CARLO</h1>
            <p>RADIACIÓN EN TEJIDO</p>
          </div>
        </div>
        <img className="logo-aniversario" src="/logos/122-anos-blanco.png" alt="Universidad de Nariño, 122 años" />
      </header>

      <section className="intro">
        <p className="eyebrow">FÍSICA MÉDICA · SIMULACIÓN COMPUTACIONAL</p>
        <h2>Transporte de fotones<br />en medios materiales</h2>
        <p>
          Configura una simulación Monte Carlo y estudia las interacciones
          de los fotones con diferentes materiales.
        </p>
      </section>

      <section className="workspace">
        <div className="panel">
          <div className="panel-heading">
            <span className="step">01</span>
            <div>
              <h3>Configuración</h3>
              <p>Define los parámetros de irradiación.</p>
            </div>
          </div>

          <form onSubmit={ejecutarSimulacion}>
            <label>
              Energía del fotón (1–300 keV)
              <input
                type="number"
                min="1"
                max="300"
                step="1"
                value={energia}
                onChange={(e) => setEnergia(e.target.value)}
                required
              />
            </label>

            <label>
              Número de fotones
              <input
                type="number"
                min="2"
                max="100000"
                value={fotones}
                onChange={(e) => setFotones(e.target.value)}
                required
              />
            </label>

            <label>
              Semilla aleatoria
              <input
                type="number"
                value={semilla}
                onChange={(e) => setSemilla(e.target.value)}
                required
              />
            </label>

            <fieldset className="constructor-capas">
              <legend>Haz y transporte</legend>
              <div className="constructor-opciones">
                <label>
                  Radio del haz (cm)
                  <input type="number" min="0.01" max={Number(lado) / 2 || undefined} step="0.01"
                    value={radioHaz} onChange={(e) => setRadioHaz(e.target.value)} required />
                </label>
                <label>
                  Corte de energía (keV)
                  <input type="number" min="1" max={Number(energia) || undefined} step="0.1"
                    value={corte} onChange={(e) => setCorte(e.target.value)} required />
                </label>
                <label>
                  Dispersión Rayleigh
                  <select value={modeloRayleigh} onChange={(e) => setModeloRayleigh(e.target.value)}>
                    <option value="thomson">Incluir (aproximación de Thomson)</option>
                    <option value="omitir">Omitir</option>
                  </select>
                </label>
              </div>
              <p className="form-note">
                Bajo el corte, la energía del fotón se deposita en el punto de interacción.
              </p>
            </fieldset>

            <ConstructorCapas
              materiales={materiales}
              partes={partes}
              parte={parte}
              setParte={setParte}
              capas={capas}
              setCapas={setCapas}
              lado={lado}
              setLado={setLado}
            />

            <button type="submit" disabled={cargando || total > MAX_ESPESOR}>
              {cargando ? 'EJECUTANDO SIMULACIÓN...' : 'EJECUTAR SIMULACIÓN'}
            </button>
          </form>

          <p className="form-note">
            Motor de cálculo: Python · Método Monte Carlo
          </p>
        </div>

        <div className="panel results-panel">
          <div className="panel-heading">
            <span className="step">02</span>
            <div>
              <h3>Resultados</h3>
              <p>Salida del motor de simulación.</p>
            </div>
          </div>

          {!resultado && !cargando && (
            <div className="empty-state">
              <div className="empty-icon">∑</div>
              <h3>Esperando simulación</h3>
              <p>
                Configura los parámetros y ejecuta el modelo para
                visualizar los resultados.
              </p>
            </div>
          )}

          {cargando && (
            <div className="empty-state">
              <h3>{cancelando ? 'Cancelando simulación...'
                : porcentaje >= 100 ? 'Preparando resultados...' : 'Calculando transporte de fotones...'}</h3>
              <div className="barra-progreso" role="progressbar" aria-valuemin="0" aria-valuemax="100"
                aria-valuenow={Math.round(porcentaje)}>
                <span style={{ width: `${porcentaje}%` }} />
              </div>
              <p>
                {porcentaje.toFixed(0)} % · {(progreso?.hechos ?? 0).toLocaleString('es')} de
                {' '}{(progreso?.total ?? 0).toLocaleString('es')} fotones
                {restante != null && ` · quedan unos ${Math.ceil(restante)} s`}
              </p>
              <button type="button" className="boton-secundario" onClick={cancelarSimulacion}
                disabled={cancelando || porcentaje >= 100}>
                Cancelar
              </button>
            </div>
          )}

          {avisoSimulacion && <p className="aviso-pendiente">{avisoSimulacion}</p>}
          {error && <p className="error">{error}</p>}




          {resultado && (
            <div className="result-content">
              <div className="result-grid">
                <div className="metric">
                  <span>Fotones simulados</span>
                  <strong>{resultado.n_fotones}</strong>
                </div>
                <div className="metric">
                  <span>Tiempo de cálculo</span>
                  <strong>{resultado.tiempo_s.toFixed(3)} s</strong>
                </div>
                <div className="metric">
                  <span>Energía depositada por fotón</span>
                  <strong>
                    {resultado.energia_depositada_media_por_foton_kev.toFixed(2)}
                    {' ± '}{resultado.error_estandar_kev.toFixed(2)} keV
                  </strong>
                </div>
                <div className="metric">
                  <span>Incertidumbre relativa</span>
                  <strong>
                    {resultado.incertidumbre_relativa == null
                      ? 'No estimable (sin energía depositada)'
                      : `${(resultado.incertidumbre_relativa * 100).toFixed(2)} %`}
                  </strong>
                </div>
              </div>

              <h4>Perfil de dosis en profundidad</h4>
              <BarraCapas capas={resultado.configuracion.capas} />

              <label className="control-group">
                <input
                  type="checkbox"
                  checked={escalaLog}
                  onChange={(e) => setEscalaLog(e.target.checked)}
                />
                {' '}Escala logarítmica
              </label>

              <Plot
                data={[
                  {
                    x: resultado.perfil_z.profundidad_cm,
                    y: resultado.perfil_z.dosis_gy_por_foton,
                    error_y: {
                      type: 'data',
                      array: resultado.perfil_z.incertidumbre_gy_por_foton,
                      visible: true,
                      color: '#8a8a8a'
                    },
                    type: 'scatter',
                    mode: 'lines+markers',
                    name: 'Dosis',
                    line: { color: '#141414', width: 2 },
                    marker: { size: 6 }
                  }
                ]}
                layout={{
                  autosize: true,
                  height: 380,
                  paper_bgcolor: 'rgba(0,0,0,0)',
                  plot_bgcolor: 'rgba(0,0,0,0)',
                  font: { color: '#444444' },
                  title: {
                    text: 'Distribución de dosis D(z)',
                    font: { color: '#141414', size: 16 }
                  },
                  xaxis: {
                    title: { text: 'Profundidad z (cm)' },
                    gridcolor: '#e2e2e2',
                    zerolinecolor: '#9a9a9a'
                  },
                  yaxis: {
                    title: { text: 'Dosis (Gy/fotón)' },
                    type: escalaLog ? 'log' : 'linear',
                    gridcolor: '#e2e2e2',
                    zerolinecolor: '#9a9a9a',
                    exponentformat: 'e'
                  },
                  shapes: bandasCapas(resultado.configuracion.capas),
                  margin: { l: 75, r: 25, t: 60, b: 65 }
                }}
                config={{
                  responsive: true,
                  displaylogo: false
                }}
                style={{ width: '100%', height: 380 }}
              />

                <h4>Mapa bidimensional de dosis</h4>

                <Plot
                  data={[{
                    x: resultado.mapa_xy.x_cm,
                    y: resultado.mapa_xy.y_cm,
                    z: transponer(resultado.mapa_xy.dosis_gy_por_foton),
                    type: 'heatmap',
                    colorscale: ESCALA_DOSIS,
                    colorbar: {
                      title: { text: 'Gy/fotón' },
                      tickformat: '.1e'
                    },
                    hovertemplate:
                      'X: %{x:.2f} cm<br>' +
                      'Y: %{y:.2f} cm<br>' +
                      'Dosis: %{z:.3e} Gy/fotón<extra></extra>'
                  }]}
                  layout={{
                    autosize: true,
                    height: 540,
                    paper_bgcolor: 'rgba(0,0,0,0)',
                    plot_bgcolor: 'rgba(0,0,0,0)',
                    font: { color: '#444444' },
                    title: {
                      text: 'Distribución transversal de dosis D(x,y)',
                      font: { color: '#141414', size: 16 }
                    },
                    xaxis: {
                      title: { text: 'Posición X (cm)' }, constrain: 'domain',
                      gridcolor: '#e2e2e2'
                    },
                    yaxis: {
                      title: { text: 'Posición Y (cm)' },
                      gridcolor: '#e2e2e2',
                      scaleanchor: 'x', constrain: 'domain',
                      scaleratio: 1
                    },
                    margin: { l: 75, r: 70, t: 60, b: 65 }
                  }}
                  config={{
                    responsive: true,
                    displaylogo: false
                  }}
                  style={{ width: '100%', height: 540 }}
                />

              <h4>Corte transversal de dosis</h4>

              <div className="control-group">
                <label>
                  Profundidad: {profundidadActual.toFixed(2)} cm
                </label>

                <input
                  type="range"
                  min="0"
                  max={Math.max(profundidades.length - 1, 0)}
                  step="1"
                  value={profundidadSeleccionada}
                  onChange={(e) => setProfundidadSeleccionada(Number(e.target.value))}
                />
              </div>

              <Plot
                data={[{
                  x: resultado.mapa_xy.x_cm,
                  y: resultado.mapa_xy.y_cm,
                  z: corteActual,
                  type: 'heatmap',
                  colorscale: ESCALA_DOSIS,
                  colorbar: {
                    title: { text: 'Gy/fotón' },
                    tickformat: '.1e'
                  },
                  hovertemplate:
                    'X: %{x:.2f} cm<br>' +
                    'Y: %{y:.2f} cm<br>' +
                    'Dosis: %{z:.3e} Gy/fotón<extra></extra>'
                }]}
                layout={{
                  autosize: true,
                  height: 540,
                  paper_bgcolor: 'rgba(0,0,0,0)',
                  plot_bgcolor: 'rgba(0,0,0,0)',
                  font: { color: '#444444' },
                  title: {
                    text: `Distribución de dosis a ${profundidadActual.toFixed(2)} cm`,
                    font: { color: '#141414', size: 16 }
                  },
                  xaxis: {
                    title: { text: 'Posición X (cm)' }, constrain: 'domain',
                    gridcolor: '#e2e2e2'
                  },
                  yaxis: {
                    title: { text: 'Posición Y (cm)' },
                    gridcolor: '#e2e2e2',
                    scaleanchor: 'x', constrain: 'domain',
                    scaleratio: 1
                  },
                  margin: { l: 75, r: 70, t: 60, b: 65 }
                }}
                config={{
                  responsive: true,
                  displaylogo: false
                }}
                style={{ width: '100%', height: 540 }}
              />

              <h4>Destino de los fotones e interacciones</h4>
              <div className="dos-columnas">
                <DestinoFotones resultado={resultado} />
                <GraficaInteracciones eventos={resultado.eventos} />
              </div>

              <h4>Balance energético</h4>
              <BalanceEnergia resultado={resultado} />

              <h4>Validación en vivo: ley de Beer–Lambert</h4>
              <ValidacionBeerLambert bl={resultado.beer_lambert} capas={resultado.configuracion.capas} />

              <p className="approximation">{resultado.aproximacion}</p>

              <BotonesDescarga resultado={resultado} />
            </div>
          )}
        </div>

        <div className="panel">
          <div className="panel-heading">
            <span className="step">03</span>
            <div>
              <h3>Comparación de tejidos</h3>
              <p>Agua, tejido adiposo, músculo y hueso cortical con el mismo haz.</p>
            </div>
          </div>

          <ComparacionTejidos api={API} energia={energia} espesor={total} semilla={semilla} haz={haz} />
        </div>

        <div className="panel">
          <div className="panel-heading">
            <span className="step">04</span>
            <div>
              <h3>Trayectorias 3D</h3>
              <p>Recorrido real de fotones individuales calculado por el simulador.</p>
            </div>
          </div>

          <div className="trajectory-controls">
            <label>
              Caso de visualización
              <select
                value={casoTrayectorias}
                onChange={(e) => setCasoTrayectorias(e.target.value)}
              >
                <option value="configurado">Phantom configurado ({nombrePhantom})</option>
                {Object.entries(NOMBRE_TEJIDO).map(([clave, nombre]) => (
                  <option key={clave} value={clave}>{nombre} (bloque homogéneo)</option>
                ))}
              </select>
            </label>

            <button
              type="button"
              className="boton-principal"
              onClick={cargarTrayectorias}
              disabled={cargandoTrayectorias}
            >
              {cargandoTrayectorias
                ? 'GENERANDO TRAYECTORIAS...'
                : 'GENERAR TRAYECTORIAS 3D'}
            </button>

            {trayectorias3D && trayectorias3D.firma !== JSON.stringify(solicitudTrayectorias) && (
              <p className="aviso-pendiente">
                La configuración cambió. Pulsa «Generar trayectorias 3D» para actualizar la vista.
              </p>
            )}

            {errorTrayectorias && (
              <p className="error">{errorTrayectorias}</p>
            )}
          </div>


          {trayectorias3D && (
            <div className="trajectory-view">
              <h4>
                Transporte de fotones · {trayectorias3D.nombre}
                {' · '}absorbidos {trayectorias3D.terminaciones.absorbido},
                escapados {trayectorias3D.terminaciones.escapado}
                {' '}(de {trayectorias3D.fotones.length})
              </h4>

              <Plot
                data={trazasTrayectorias(trayectorias3D)}
                layout={{
                  autosize: true,
                  height: 600,
                  paper_bgcolor: 'rgba(0,0,0,0)',
                  font: { color: '#444444' },
                  title: { text: `Trayectorias reales del simulador (espesor de ${Number(totalMostrado.toFixed(4))} cm)`, font: { color: '#141414', size: 16 } },
                  scene: {
                    xaxis: { title: { text: 'x (cm)' }, range: [-ladoMostrado / 2 - 1, ladoMostrado / 2 + 1], gridcolor: '#e2e2e2' },
                    yaxis: { title: { text: 'y (cm)' }, range: [-ladoMostrado / 2 - 1, ladoMostrado / 2 + 1], gridcolor: '#e2e2e2' },
                    // z es la profundidad: invertida para que el haz entre por arriba
                    zaxis: { title: { text: 'z, profundidad (cm)' }, range: [1.05 * totalMostrado, -1.15 * alturaHaz(totalMostrado)], gridcolor: '#e2e2e2' },
                    aspectmode: 'manual',
                    aspectratio: { x: 1, y: 1, z: Math.min(2.5, Math.max(0.5, 1.15 * totalMostrado / ladoMostrado)) },
                    camera: { eye: { x: 1.6, y: -1.6, z: 0.9 } }
                  },
                  legend: { orientation: 'h', x: 0.5, xanchor: 'center', y: 0 },
                  margin: { l: 0, r: 0, t: 60, b: 0 }
                }}
                config={{
                  responsive: true,
                  displaylogo: false
                }}
                style={{ width: '100%', height: 600 }}
              />
            </div>
          )}
        </div>

        <div className="panel">
          <div className="panel-heading">
            <span className="step">05</span>
            <div>
              <h3>Estudios calculados</h3>
              <p>Cráneo en una TC, muslo y otras configuraciones, simulados previamente.</p>
            </div>
          </div>

          <CasosAnatomicos api={API} />
        </div>

        <div className="panel">
          <div className="panel-heading">
            <span className="step">06</span>
            <div>
              <h3>Sobre el modelo</h3>
              <p>Cómo se comprobó el simulador y qué no incluye.</p>
            </div>
          </div>

          <SobreModelo />
        </div>
      </section>

      <footer>
        <img
          className="logos-franja"
          src="/logos/franja-blanco.png"
          alt="Universidad de Nariño, acreditada en alta calidad, certificaciones ICONTEC e IQNET, 122 años"
        />
        <div className="footer-texto">
          <p>MONTE CARLO · RADIACIÓN EN TEJIDO</p>
          <p>Plataforma de investigación en física computacional</p>
        </div>
      </footer>
    </main>
  )
}

export default App
