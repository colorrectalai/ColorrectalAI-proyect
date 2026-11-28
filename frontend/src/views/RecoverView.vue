<script setup>
import { ref } from 'vue'
import AuthLayout from '../components/AuthLayout.vue'
import { solicitarRecuperacion } from '../api'

// Correo de la cuenta que se quiere recuperar.
const email = ref('')
const error = ref('')
// Mensaje del servidor cuando la solicitud se recibió (no dice si la cuenta existe).
const enviado = ref('')
const sending = ref(false)

async function submit() {
  error.value = ''
  enviado.value = ''
  if (!email.value) {
    error.value = 'Escribe el correo con el que te registraste.'
    return
  }
  sending.value = true
  try {
    enviado.value = (await solicitarRecuperacion(email.value)).mensaje
  } catch (e) {
    error.value = e.message
  } finally {
    sending.value = false
  }
}
</script>

<template>
  <AuthLayout
    headline="Recupera el acceso a tu cuenta."
    introduction="Te enviaremos un enlace al correo con el que te registraste para que crees una nueva contraseña."
  >
    <form class="auth-form" @submit.prevent="submit">
      <div class="form-heading">
        <h1>¿Olvidaste tu contraseña?</h1>
      </div>
      <p class="auth-switch">¿La recordaste? <RouterLink to="/acceso">Inicia sesión</RouterLink></p>

      <label class="auth-field">
        Correo electrónico
        <input v-model="email" type="email" autocomplete="email" placeholder="nombre@correo.com" required />
      </label>

      <p v-if="error" class="form-error" role="alert">{{ error }}</p>
      <p v-if="enviado" class="form-ok" role="status">{{ enviado }}</p>

      <button class="button" type="submit" :disabled="sending">
        {{ sending ? 'Enviando…' : 'Enviar enlace de recuperación' }} <span>→</span>
      </button>
    </form>
  </AuthLayout>
</template>

<style scoped>
.form-ok {
  margin: 0;
  padding: 10px 12px;
  border-radius: 8px;
  background: var(--brand-soft);
  color: var(--ink, inherit);
  font-size: 0.9rem;
  line-height: 1.4;
}
</style>
