const config = useRuntimeConfig()

export const useInbox = () => {
  const { accessToken } = useAuth()

  const headers = computed(() => ({
    Authorization: `Bearer ${accessToken.value}`,
    'Content-Type': 'application/json'
  }))

  const apiBase = config.public.apiUrl || 'http://localhost:8000/api/v1'

  const fetchInboxes = async () => {
    const response = await $fetch<any>(`${apiBase}/inboxes`, { headers: headers.value })
    return response.inboxes || []
  }

  const createInbox = async (data: any) => {
    const response = await $fetch<any>(`${apiBase}/inboxes`, {
      method: 'POST',
      headers: headers.value,
      body: data
    })
    return response.inbox
  }

  const updateInbox = async (id: string, data: any) => {
    const response = await $fetch<any>(`${apiBase}/inboxes/${id}`, {
      method: 'PUT',
      headers: headers.value,
      body: data
    })
    return response
  }

  const deleteInbox = async (id: string) => {
    await $fetch(`${apiBase}/inboxes/${id}`, {
      method: 'DELETE',
      headers: headers.value
    })
  }

  const connectGoogle = async () => {
    const response = await $fetch<any>(`${apiBase}/inboxes/connect/google`, {
      method: 'POST',
      headers: headers.value
    })
    window.location.href = response.auth_url
  }

  const connectOutlook = async () => {
    const response = await $fetch<any>(`${apiBase}/inboxes/connect/outlook`, {
      method: 'POST',
      headers: headers.value
    })
    window.location.href = response.auth_url
  }

  return {
    fetchInboxes,
    createInbox,
    updateInbox,
    deleteInbox,
    connectGoogle,
    connectOutlook
  }
}