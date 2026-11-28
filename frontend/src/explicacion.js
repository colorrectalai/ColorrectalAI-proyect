// Explicación en lenguaje sencillo del resultado (mejora pedida en la evaluación de usabilidad, CP-15).
// Traduce la clasificación, la confianza y la ROI a texto, sin presentar nada como diagnóstico.

const pct = (v) => Math.round((Number(v) || 0) * 100)

export function nivelConfianza(confianza) {
  const c = Number(confianza) || 0
  if (c >= 0.75) return 'alta: el modelo está bastante seguro de lo que marcó'
  if (c >= 0.5) return 'media: el modelo tiene una seguridad moderada'
  return 'baja: conviene revisar la imagen con especial cuidado'
}

export function ubicacionRoi(roi) {
  const cx = roi.x + roi.ancho / 2
  const cy = roi.y + roi.alto / 2
  const vertical = cy < 1 / 3 ? 'superior' : cy > 2 / 3 ? 'inferior' : 'central'
  const horizontal = cx < 1 / 3 ? 'izquierda' : cx > 2 / 3 ? 'derecha' : 'centro'
  if (vertical === 'central' && horizontal === 'centro') return 'en el centro de la imagen'
  return `en la parte ${vertical}${horizontal === 'centro' ? ' central' : ' ' + horizontal} de la imagen`
}

export function explicarResultado(respuesta) {
  const rois = respuesta?.rois || []
  const cierre = 'Este resultado es experimental: solo un profesional de la salud puede confirmar si hay un pólipo.'
  if (!rois.length) {
    return 'El modelo no encontró regiones parecidas a un pólipo en esta imagen. Esto no descarta una lesión: ' +
      'el modelo puede pasar por alto pólipos pequeños o poco visibles, por lo que la imagen debe revisarla un profesional.'
  }
  const principal = [...rois].sort((a, b) => b.confianza - a.confianza)[0]
  const area = Math.max(1, pct(principal.ancho * principal.alto))
  const cuantas = rois.length === 1 ? 'una región' : `${rois.length} regiones`
  return `El modelo encontró ${cuantas} con características parecidas a un pólipo y la${rois.length === 1 ? '' : 's'} marcó en la imagen. ` +
    `La región principal está ${ubicacionRoi(principal)} y ocupa cerca del ${area} % de su área. ` +
    `Su confianza es del ${pct(principal.confianza)} %, que se considera ${nivelConfianza(principal.confianza)}. ${cierre}`
}
