// Explicación en lenguaje sencillo del resultado (CP-15, mejora de usabilidad).
import { describe, expect, it } from 'vitest'
import { explicarResultado, nivelConfianza, ubicacionRoi } from '../../src/explicacion'

describe('explicarResultado', () => {
  it('sin regiones: dice que no encontró nada y que no descarta una lesión', () => {
    const t = explicarResultado({ rois: [] })
    expect(t).toContain('no encontró regiones')
    expect(t).toContain('no descarta')
  })
  it('con una región: ubicación, área, confianza y aviso no diagnóstico', () => {
    const t = explicarResultado({ rois: [{ x: 0.6, y: 0.05, ancho: 0.3, alto: 0.2, confianza: 0.86 }] })
    expect(t).toContain('una región')
    expect(t).toContain('parte superior derecha')
    expect(t).toContain('6 %')
    expect(t).toContain('86 %')
    expect(t).toContain('alta')
    expect(t).toContain('solo un profesional de la salud')
  })
  it('con varias regiones usa la de mayor confianza', () => {
    const t = explicarResultado({ rois: [
      { x: 0.1, y: 0.1, ancho: 0.1, alto: 0.1, confianza: 0.3 },
      { x: 0.4, y: 0.4, ancho: 0.2, alto: 0.2, confianza: 0.6 },
    ] })
    expect(t).toContain('2 regiones')
    expect(t).toContain('en el centro de la imagen')
    expect(t).toContain('60 %')
    expect(t).toContain('media')
  })
})

describe('auxiliares', () => {
  it('niveles de confianza', () => {
    expect(nivelConfianza(0.9)).toMatch(/^alta/)
    expect(nivelConfianza(0.6)).toMatch(/^media/)
    expect(nivelConfianza(0.2)).toMatch(/^baja/)
  })
  it('ubicación por tercios', () => {
    expect(ubicacionRoi({ x: 0, y: 0.8, ancho: 0.1, alto: 0.1 })).toBe('en la parte inferior izquierda de la imagen')
    expect(ubicacionRoi({ x: 0.45, y: 0.05, ancho: 0.1, alto: 0.1 })).toBe('en la parte superior central de la imagen')
  })
})
