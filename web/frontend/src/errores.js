export const mensajeError = (err) =>
  err instanceof TypeError ? 'No se pudo conectar con el servidor de Python.' : err.message
