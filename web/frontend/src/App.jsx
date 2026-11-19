
import { useEffect, useState } from 'react'
import Plot from './grafica'
import './App.css'
import {
  BalanceEnergia, BotonesDescarga, ComparacionTejidos, DestinoFotones,
  GraficaInteracciones, SobreModelo, ValidacionBeerLambert
} from './secciones'

// Dirección del backend. Al publicar, se define VITE_API_URL en un archivo .env
const API = import.meta.env.VITE_API_URL ?? 'http://127.0.0.1:8000'

const COLOR_EVENTO = { compton: '#1f77b4', rayleigh: '#2ca02c', fotoelectrico: '#d62728' }
const NOMBRE_EVENTO = { compton: 'Compton', rayleigh: 'Rayleigh', fotoelectrico: 'Fotoeléctrico' }

// El backend envía las matrices como [ix][iy], pero Plotly dibuja z[fila][columna]
// con las filas en el eje y: hay que transponer para que x e y no se intercambien.
function transponer(matriz) {
  return matriz?.[0]?.map((_, j) => matriz.map((fila) => fila[j]))
}

// Bloque de 10 × 10 × 10 cm (aristas), haz incidente, trayectorias e interacciones
function trazasTrayectorias(datos) {
  const caja = { x: [], y: [], z: [] }
  const vertices = []
  for (const x of [-5, 5]) for (const y of [-5, 5]) for (const z of [0, 10]) vertices.push([x, y, z])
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
    { ...caja, type: 'scatter3d', mode: 'lines', line: { color: '#52677d', width: 3 }, hoverinfo: 'skip', showlegend: false },
    { x: [-0.9, -0.9, null, 0, 0, null, 0.9, 0.9], y: [0, 0, null, 0, 0, null, 0, 0], z: [-3, -0.2, null, -3, -0.2, null, -3, -0.2],
      type: 'scatter3d', mode: 'lines', name: 'Haz', line: { color: '#e2a229', width: 6 }, hoverinfo: 'name' },
    { ...lineas, type: 'scatter3d', mode: 'lines', line: { color: '#8aa0b8', width: 2 }, hoverinfo: 'skip', showlegend: false },
    ...Object.entries(eventos).map(([evento, d]) => ({
      ...d, type: 'scatter3d', mode: 'markers', name: NOMBRE_EVENTO[evento],
      marker: { size: 4, color: COLOR_EVENTO[evento] }, hoverinfo: 'text'
    })),
    { ...escapes, type: 'scatter3d', mode: 'markers', name: 'Escape',
      marker: { size: 4, color: '#b8c7d9', symbol: 'x' }, hoverinfo: 'text' }
  ]
}

function App() {
  const [materiales, setMateriales] = useState([])
  const [energia, setEnergia] = useState(60)
  const [fotones, setFotones] = useState(1000)
  const [material, setMaterial] = useState('agua')
  const [espesor, setEspesor] = useState(10)
  const [semilla, setSemilla] = useState(12345)
  const [cargando, setCargando] = useState(false)
  const [resultado, setResultado] = useState(null)
  const [profundidadSeleccionada, setProfundidadSeleccionada] = useState(0)
  const [error, setError] = useState('')
    // Estados para la visualización 3D de trayectorias
  const [trayectorias3D, setTrayectorias3D] = useState(null)
  const [materialTrayectorias, setMaterialTrayectorias] = useState('agua')
  // material que se está mostrando: solo cambia al pulsar "Generar trayectorias 3D"
  const [materialMostrado, setMaterialMostrado] = useState(null)
  const [cargandoTrayectorias, setCargandoTrayectorias] = useState(false)
  const [errorTrayectorias, setErrorTrayectorias] = useState('')
  const [escalaLog, setEscalaLog] = useState(true)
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
  }, [])

  async function ejecutarSimulacion(evento) {
    evento.preventDefault()
    setCargando(true)
    setError('')
    setResultado(null)

    try {
      const respuesta = await fetch(`${API}/simular`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          energia_kev: Number(energia),
          n_fotones: Number(fotones),
          material,
          espesor_cm: Number(espesor),
          semilla: Number(semilla),
          voxeles: [20, 20, 50],
          radio_haz_cm: 1,
          n_trayectorias: 30
        })
      })

      const datos = await respuesta.json()

      if (!respuesta.ok) {
        throw new Error(datos.detail || 'Error al ejecutar la simulación')
      }

      setResultado(datos)
    } catch (err) {
      setError(err.message)
    } finally {
      setCargando(false)
    }
  }


  async function cargarTrayectorias() {
    setCargandoTrayectorias(true)
    setErrorTrayectorias('')

    try {
      const respuesta = await fetch(`${API}/trayectorias-3d`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          energia_kev: Number(energia),
          n_fotones: 30,
          semilla: Number(semilla)
        })
      })

      const datos = await respuesta.json()

      if (!respuesta.ok) {
        throw new Error(datos.detail || 'Error al cargar las trayectorias')
      }

      setTrayectorias3D(datos)
      setMaterialMostrado(materialTrayectorias)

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
          <div className="brand-icon">MC</div>
          <div>
            <h1>MONTE CARLO</h1>
            <p>RADIACIÓN EN TEJIDO</p>
          </div>
        </div>
        <span className="status">PLATAFORMA DE SIMULACIÓN</span>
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
              Energía del fotón (keV)
              <input
                type="number"
                min="1"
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
              Material del phantom
              <select
                value={material}
                onChange={(e) => setMaterial(e.target.value)}
              >
                {materiales.map((nombre) => (
                  <option key={nombre} value={nombre}>
                    {nombre.replace('_', ' ')}
                  </option>
                ))}
                {materiales.length === 0 && (
                  <option value="agua">agua</option>
                )}
              </select>
            </label>

            <label>
              Espesor del material (cm)
              <input
                type="number"
                min="0.1"
                max="100"
                step="0.1"
                value={espesor}
                onChange={(e) => setEspesor(e.target.value)}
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

            <button type="submit" disabled={cargando}>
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
              <h3>Calculando transporte de fotones...</h3>
              <p>El motor Monte Carlo está trabajando.</p>
            </div>
          )}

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
                    {(resultado.incertidumbre_relativa * 100).toFixed(2)} %
                  </strong>
                </div>
              </div>

              <h4>Perfil de dosis en profundidad</h4>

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
                      color: '#55e0c2'
                    },
                    type: 'scatter',
                    mode: 'lines+markers',
                    name: 'Dosis',
                    line: { color: '#29c9e8', width: 2 },
                    marker: { size: 6 }
                  }
                ]}
                layout={{
                  autosize: true,
                  height: 380,
                  paper_bgcolor: 'rgba(0,0,0,0)',
                  plot_bgcolor: 'rgba(0,0,0,0)',
                  font: { color: '#b8c7d9' },
                  title: {
                    text: 'Distribución de dosis D(z)',
                    font: { color: '#e8edf5', size: 16 }
                  },
                  xaxis: {
                    title: 'Profundidad z (cm)',
                    gridcolor: '#26364b',
                    zerolinecolor: '#52677d'
                  },
                  yaxis: {
                    title: 'Dosis (Gy/fotón)',
                    type: escalaLog ? 'log' : 'linear',
                    gridcolor: '#26364b',
                    zerolinecolor: '#52677d',
                    exponentformat: 'e'
                  },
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
                    colorscale: 'Viridis',
                    colorbar: {
                      title: 'Gy/fotón',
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
                    font: { color: '#b8c7d9' },
                    title: {
                      text: 'Distribución transversal de dosis D(x,y)',
                      font: { color: '#e8edf5', size: 16 }
                    },
                    xaxis: {
                      title: 'Posición X (cm)',
                      gridcolor: '#26364b'
                    },
                    yaxis: {
                      title: 'Posición Y (cm)',
                      gridcolor: '#26364b',
                      scaleanchor: 'x',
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
                  colorscale: 'Viridis',
                  colorbar: {
                    title: 'Gy/fotón',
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
                  font: { color: '#b8c7d9' },
                  title: {
                    text: `Distribución de dosis a ${profundidadActual.toFixed(2)} cm`,
                    font: { color: '#e8edf5', size: 16 }
                  },
                  xaxis: {
                    title: 'Posición X (cm)',
                    gridcolor: '#26364b'
                  },
                  yaxis: {
                    title: 'Posición Y (cm)',
                    gridcolor: '#26364b',
                    scaleanchor: 'x',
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
              <ValidacionBeerLambert bl={resultado.beer_lambert} />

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

          <ComparacionTejidos api={API} energia={energia} espesor={espesor} semilla={semilla} />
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
              Material de visualización
              <select
                value={materialTrayectorias}
                onChange={(e) => setMaterialTrayectorias(e.target.value)}
              >
                <option value="agua">Agua</option>
                <option value="adiposo">Tejido adiposo</option>
                <option value="musculo">Músculo</option>
                <option value="hueso_cortical">Hueso cortical</option>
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

            {materialMostrado && materialTrayectorias !== materialMostrado && (
              <p className="aviso-pendiente">
                Pulsa «Generar trayectorias 3D» para ver el nuevo material.
              </p>
            )}

            {errorTrayectorias && (
              <p className="error">{errorTrayectorias}</p>
            )}
          </div>


          {/* Visualización 3D de trayectorias (del material generado, no del seleccionado) */}
          {trayectorias3D && materialMostrado && trayectorias3D[materialMostrado] && (
            <div className="trajectory-view">
              <h4>
                Transporte de fotones en {trayectorias3D[materialMostrado].nombre}
                {' · '}absorbidos {trayectorias3D[materialMostrado].terminaciones.absorbido},
                escapados {trayectorias3D[materialMostrado].terminaciones.escapado}
                {' '}(de {trayectorias3D[materialMostrado].fotones.length})
              </h4>

              <Plot
                data={trazasTrayectorias(trayectorias3D[materialMostrado])}
                layout={{
                  autosize: true,
                  height: 600,
                  paper_bgcolor: 'rgba(0,0,0,0)',
                  font: { color: '#b8c7d9' },
                  title: { text: 'Trayectorias reales del simulador (bloque de 10 cm)', font: { color: '#e8edf5', size: 16 } },
                  scene: {
                    xaxis: { title: 'x (cm)', range: [-6, 6], gridcolor: '#26364b' },
                    yaxis: { title: 'y (cm)', range: [-6, 6], gridcolor: '#26364b' },
                    // z es la profundidad: invertida para que el haz entre por arriba
                    zaxis: { title: 'z, profundidad (cm)', range: [10.5, -3.5], gridcolor: '#26364b' },
                    aspectmode: 'manual',
                    aspectratio: { x: 1, y: 1, z: 1.15 },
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
              <h3>Sobre el modelo</h3>
              <p>Cómo se comprobó el simulador y qué no incluye.</p>
            </div>
          </div>

          <SobreModelo />
        </div>
      </section>

      <footer>
        <p>MONTE CARLO · RADIACIÓN EN TEJIDO</p>
        <p>Plataforma de investigación en física computacional</p>
      </footer>
    </main>
  )
}

export default App
