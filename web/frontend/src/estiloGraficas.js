// Aspecto común de las gráficas de Plotly (blanco, negro y gris)
export const CONFIG = { responsive: true, displaylogo: false }

export function layoutBase(titulo, extra = {}) {
  return {
    autosize: true,
    height: 360,
    paper_bgcolor: 'rgba(0,0,0,0)',
    plot_bgcolor: 'rgba(0,0,0,0)',
    font: { color: '#444444' },
    title: { text: titulo, font: { color: '#141414', size: 16 } },
    margin: { l: 75, r: 25, t: 60, b: 65 },
    ...extra
  }
}

export const eje = (titulo, extra = {}) => ({ title: { text: titulo }, gridcolor: '#e2e2e2', zerolinecolor: '#9a9a9a', ...extra })

// Dosis en grises: blanco = cero, negro = máximo
export const ESCALA_DOSIS = [[0, '#ffffff'], [0.5, '#8c8c8c'], [1, '#0d0d0d']]
