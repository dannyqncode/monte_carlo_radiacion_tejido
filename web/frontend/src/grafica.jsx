// Gráfica de Plotly con el ancho de su contenedor: se mide con ResizeObserver y se
// pasa como ancho fijo, porque el ajuste automático de Plotly solo sigue a la ventana.
import { useEffect, useRef, useState } from 'react'
import Plot from 'react-plotly.js'

export default function Grafica({ layout, style, ...props }) {
  const ref = useRef(null)
  const [ancho, setAncho] = useState(0)
  const alto = layout.height ?? 400

  useEffect(() => {
    const observador = new ResizeObserver(([entrada]) => setAncho(Math.floor(entrada.contentRect.width)))
    observador.observe(ref.current)
    return () => observador.disconnect()
  }, [])

  return (
    <div ref={ref} style={{ width: '100%', minWidth: 0, minHeight: alto }}>
      {ancho > 0 && (
        <Plot
          {...props}
          layout={{ ...layout, autosize: false, width: ancho, height: alto }}
          style={{ ...style, width: ancho, height: alto }}
        />
      )}
    </div>
  )
}
