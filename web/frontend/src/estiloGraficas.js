// Aspecto común de las gráficas de Plotly (tema oscuro de la plataforma)
export const CONFIG = { responsive: true, displaylogo: false }

export function layoutBase(titulo, extra = {}) {
  return {
    autosize: true,
    height: 360,
    paper_bgcolor: 'rgba(0,0,0,0)',
    plot_bgcolor: 'rgba(0,0,0,0)',
    font: { color: '#b8c7d9' },
    title: { text: titulo, font: { color: '#e8edf5', size: 16 } },
    margin: { l: 75, r: 25, t: 60, b: 65 },
    ...extra
  }
}

export const eje = (titulo, extra = {}) => ({ title: { text: titulo }, gridcolor: '#26364b', zerolinecolor: '#52677d', ...extra })
