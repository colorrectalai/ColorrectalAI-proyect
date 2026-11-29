// Recuperación de contraseña por correo: pedir el enlace y fijar la nueva contraseña.
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { flushPromises, montar, router } from './ayuda'

vi.mock('../../src/api', () => ({
  solicitarRecuperacion: vi.fn(), restablecerContrasena: vi.fn(),
  iniciarSesion: vi.fn(), registrarUsuario: vi.fn(), analizarImagen: vi.fn(), usuarioActual: vi.fn(),
}))
const api = await import('../../src/api')
const { default: RecoverView } = await import('../../src/views/RecoverView.vue')
const { default: ResetView } = await import('../../src/views/ResetView.vue')
const { default: LoginView } = await import('../../src/views/LoginView.vue')

beforeEach(() => { vi.clearAllMocks(); vi.useRealTimers() })

describe('enlace desde el inicio de sesión', () => {
  it('«¿Olvidaste tu contraseña?» lleva a /recuperar', async () => {
    const w = await montar(LoginView, '/acceso')
    expect(w.find('a.forgot-link').attributes('href')).toBe('/recuperar')
  })
})

describe('RecoverView', () => {
  it('pide el correo antes de llamar a la API', async () => {
    const w = await montar(RecoverView, '/recuperar')
    await w.find('form').trigger('submit')
    expect(w.find('[role="alert"]').text()).toContain('correo')
    expect(api.solicitarRecuperacion).not.toHaveBeenCalled()
  })
  it('envía el correo y muestra el mensaje del servidor', async () => {
    api.solicitarRecuperacion.mockResolvedValue({ mensaje: 'Si el correo está registrado, te enviamos un enlace.' })
    const w = await montar(RecoverView, '/recuperar')
    await w.find('input[type="email"]').setValue('ana@x.co')
    await w.find('form').trigger('submit'); await flushPromises()
    expect(api.solicitarRecuperacion).toHaveBeenCalledWith('ana@x.co')
    expect(w.find('[role="status"]').text()).toContain('te enviamos un enlace')
  })
  it('muestra el error si el servicio de correo no está disponible', async () => {
    api.solicitarRecuperacion.mockRejectedValue(new Error('La recuperación de contraseña no está disponible en este momento.'))
    const w = await montar(RecoverView, '/recuperar')
    await w.find('input[type="email"]').setValue('ana@x.co')
    await w.find('form').trigger('submit'); await flushPromises()
    expect(w.find('[role="alert"]').text()).toContain('no está disponible')
  })
})

describe('ResetView', () => {
  async function enviar(w, clave, confirmar = clave) {
    const campos = w.findAll('input[type="password"]')
    await campos[0].setValue(clave); await campos[1].setValue(confirmar)
    await w.find('form').trigger('submit'); await flushPromises()
  }
  it('sin token en el enlace no llama a la API', async () => {
    const w = await montar(ResetView, '/restablecer')
    await enviar(w, 'ClaveNueva22')
    expect(w.find('[role="alert"]').text()).toContain('enlace está incompleto')
    expect(api.restablecerContrasena).not.toHaveBeenCalled()
  })
  it('valida longitud y coincidencia', async () => {
    const w = await montar(ResetView, '/restablecer?token=abc')
    await enviar(w, 'corta')
    expect(w.find('[role="alert"]').text()).toContain('al menos 8')
    await enviar(w, 'ClaveNueva22', 'OtraClave33')
    expect(w.find('[role="alert"]').text()).toContain('no coinciden')
    expect(api.restablecerContrasena).not.toHaveBeenCalled()
  })
  it('con token válido guarda la contraseña y vuelve al inicio de sesión', async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true })
    api.restablecerContrasena.mockResolvedValue({ mensaje: 'Tu contraseña se actualizó.' })
    const w = await montar(ResetView, '/restablecer?token=abc123')
    await enviar(w, 'ClaveNueva22')
    expect(api.restablecerContrasena).toHaveBeenCalledWith({ token: 'abc123', contrasena: 'ClaveNueva22' })
    expect(w.find('[role="status"]').text()).toContain('se actualizó')
    vi.advanceTimersByTime(3000); await flushPromises()
    expect(router.currentRoute.value.path).toBe('/acceso')
  })
  it('enlace vencido: muestra el error de la API', async () => {
    api.restablecerContrasena.mockRejectedValue(new Error('El enlace no es válido, ya se usó o venció.'))
    const w = await montar(ResetView, '/restablecer?token=viejo')
    await enviar(w, 'ClaveNueva22')
    expect(w.find('[role="alert"]').text()).toContain('venció')
  })
})
