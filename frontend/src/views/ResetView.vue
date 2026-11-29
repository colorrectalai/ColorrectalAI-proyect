<script setup>
import { computed, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import AuthLayout from '../components/AuthLayout.vue'
import { restablecerContrasena } from '../api'

const route = useRoute()
const router = useRouter()
// El token llega en el enlace del correo: /restablecer?token=...
const token = computed(() => String(route.query.token || ''))
const password = ref('')
const confirm = ref('')
const error = ref('')
const listo = ref('')
const sending = ref(false)

async function submit() {
  error.value = ''
  if (!token.value) {
    error.value = 'El enlace está incompleto. Ábrelo de nuevo desde tu correo o solicita uno nuevo.'
    return
  }
  if (password.value.length < 8) {
    error.value = 'La contraseña debe tener al menos 8 caracteres.'
    return
  }
  if (password.value !== confirm.value) {
    error.value = 'Las contraseñas no coinciden.'
    return
  }
  sending.value = true
  try {
    listo.value = (await restablecerContrasena({ token: token.value, contrasena: password.value })).mensaje
    setTimeout(() => router.push('/acceso'), 2500)
  } catch (e) {
    error.value = e.message
  } finally {
    sending.value = false
  }
}
</script>

<template>
  <AuthLayout
    headline="Crea una nueva contraseña."
    introduction="Por seguridad, el enlace del correo vence en 30 minutos y solo se puede usar una vez."
  >
    <form class="auth-form" @submit.prevent="submit">
      <div class="form-heading">
        <h1>Nueva contraseña</h1>
      </div>

      <label class="auth-field">
        Nueva contraseña
        <input v-model="password" type="password" autocomplete="new-password" placeholder="Mínimo 8 caracteres" minlength="8" required />
      </label>
      <label class="auth-field">
        Confirma la contraseña
        <input v-model="confirm" type="password" autocomplete="new-password" placeholder="Repite la contraseña" minlength="8" required />
      </label>

      <p v-if="error" class="form-error" role="alert">{{ error }}</p>
      <p v-if="listo" class="form-ok" role="status">{{ listo }} Te llevamos al inicio de sesión…</p>

      <button class="button" type="submit" :disabled="sending || !!listo">
        {{ sending ? 'Guardando…' : 'Guardar contraseña' }} <span>→</span>
      </button>
      <RouterLink class="forgot-link" to="/recuperar">Solicitar un enlace nuevo</RouterLink>
    </form>
  </AuthLayout>
</template>

<style scoped>
.form-ok {
  margin: 0;
  padding: 10px 12px;
  border-radius: 8px;
  background: var(--brand-soft);
  font-size: 0.9rem;
  line-height: 1.4;
}
</style>
