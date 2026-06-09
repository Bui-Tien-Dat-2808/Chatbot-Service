export default defineNuxtRouteMiddleware((to) => {
  const token = useCookie<string | null>('access_token')
  const isAuthenticated = Boolean(token.value)

  if (to.path === '/' && !isAuthenticated) {
    return navigateTo('/login')
  }

  if (isAuthenticated && (to.path === '/login' || to.path === '/register')) {
    return navigateTo('/')
  }
})
