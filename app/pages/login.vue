<template>
  <div class="min-h-screen flex items-center justify-center bg-gray-100">
    <div class="bg-white p-8 rounded-lg shadow-md w-96">
      <h2 class="text-2xl font-bold mb-6 text-center text-gray-800">Login</h2>

      <form @submit.prevent="handleLogin">
        <div class="mb-4">
          <label class="block text-gray-700 text-sm font-bold mb-2" for="username">Username</label>
          <input v-model="username" class="shadow appearance-none border rounded w-full py-2 px-3 text-gray-700 leading-tight focus:outline-none focus:ring focus:border-blue-300" id="username" type="text" placeholder="Username" required>
        </div>

        <div class="mb-6">
          <label class="block text-gray-700 text-sm font-bold mb-2" for="password">Password</label>
          <input v-model="password" class="shadow appearance-none border rounded w-full py-2 px-3 text-gray-700 mb-3 leading-tight focus:outline-none focus:ring focus:border-blue-300" id="password" type="password" placeholder="******************" required>
        </div>

        <div class="flex items-center justify-between">
          <button class="bg-blue-500 hover:bg-blue-700 text-white font-bold py-2 px-4 rounded focus:outline-none focus:shadow-outline w-full" type="submit">
            Sign In
          </button>
        </div>
        <div class="mt-4 text-center">
          <NuxtLink to="/register" class="text-sm text-blue-500 hover:text-blue-700">Don't have an account? Register</NuxtLink>
        </div>
      </form>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'

const username = ref('')
const password = ref('')

const handleLogin = async () => {
  const config = useRuntimeConfig()

  const formData = new URLSearchParams()
  formData.append('username', username.value)
  formData.append('password', password.value)

  const { data, error } = await useFetch('/login', {
    baseURL: config.public.apiBase,
    method: 'POST',
    body: formData
  })

  if (error.value) {
    alert(error.value.data?.detail || 'Login failed. Please check your credentials.')
  } else if (data.value) {
    const token = useCookie('access_token')
    token.value = data.value.access_token
    navigateTo('/')
  }
}
</script>
