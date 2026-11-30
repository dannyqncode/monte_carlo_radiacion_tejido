export const COLOR_TEJIDO = {
  agua: '#2a78d6',
  adiposo: '#eb6834',
  musculo: '#1baf7a',
  hueso_cortical: '#eda100'
}

export const NOMBRE_TEJIDO = {
  agua: 'Agua',
  adiposo: 'Tejido adiposo',
  musculo: 'Músculo',
  hueso_cortical: 'Hueso cortical'
}

export const MAX_CAPAS = 20
export const MAX_ESPESOR = 100

let siguienteId = 1
export const crearCapa = (material, espesor, etiqueta = '') => ({ id: siguienteId++, material, espesor, etiqueta })

export const totalCapas = (capas) =>
  Number(capas.reduce((s, c) => s + (Number(c.espesor) || 0), 0).toFixed(4))

export const capasParaApi = (capas) =>
  capas.map((c) => ({ material: c.material, espesor_cm: Number(c.espesor) }))

// Bandas de color por capa para las gráficas en profundidad; capas = [[material, espesor], ...]
export function bandasCapas(capas) {
  if (capas.length < 2) return []
  let z = 0
  return capas.map(([material, espesor]) => {
    const x0 = z
    z += espesor
    return {
      type: 'rect', xref: 'x', yref: 'paper', x0, x1: z, y0: 0, y1: 1, layer: 'below',
      fillcolor: COLOR_TEJIDO[material], opacity: 0.13, line: { width: 0 }
    }
  })
}
