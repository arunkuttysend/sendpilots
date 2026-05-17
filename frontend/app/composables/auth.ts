import { createClient } from '@supabase/supabase-js'

const config = useRuntimeConfig()

export const useAuth = () => {
  const user = useState('user', () => null)
  const accessToken = useCookie('access_token')
  const refreshToken = useCookie('refresh_token')

  const isLoggedIn = computed(() => !!accessToken.value && !!user.value)

  const login = async (credentials: { email: string; password: string }) => {
    const supabase = createClient(config.public.supabaseUrl, config.public.supabaseAnonKey)

    const response = await $fetch<any>('/api/v1/auth/login', {
      method: 'POST',
      body: credentials,
      baseURL: config.public.apiUrl || 'http://localhost:8000'
    })

    accessToken.value = response.access_token
    refreshToken.value = response.refresh_token
    user.value = response.user

    // Also set in Supabase client
    await supabase.auth.setSession({
      access_token: response.access_token,
      refresh_token: response.refresh_token
    })

    return response
  }

  const signup = async (data: { email: string; password: string; fullName?: string; workspaceName?: string }) => {
    const response = await $fetch<any>('/api/v1/auth/signup', {
      method: 'POST',
      body: data,
      baseURL: config.public.apiUrl || 'http://localhost:8000'
    })

    accessToken.value = response.access_token
    refreshToken.value = response.refresh_token
    user.value = response.user

    return response
  }

  const logout = async () => {
    const supabase = createClient(config.public.supabaseUrl, config.public.supabaseAnonKey)
    await supabase.auth.signOut()
    accessToken.value = null
    refreshToken.value = null
    user.value = null
  }

  const refreshSession = async () => {
    if (!refreshToken.value) return null

    try {
      const response = await $fetch<any>('/api/v1/auth/refresh', {
        method: 'POST',
        body: { refresh_token: refreshToken.value },
        baseURL: config.public.apiUrl || 'http://localhost:8000'
      })

      accessToken.value = response.access_token
      refreshToken.value = response.refresh_token
      user.value = response.user

      return response
    } catch {
      await logout()
      return null
    }
  }

  return {
    user,
    isLoggedIn,
    accessToken,
    refreshToken,
    login,
    signup,
    logout,
    refreshSession
  }
}