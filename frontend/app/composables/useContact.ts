const config = useRuntimeConfig()

export const useContact = () => {
  const { accessToken } = useAuth()

  const headers = computed(() => ({
    Authorization: `Bearer ${accessToken.value}`,
    'Content-Type': 'application/json'
  }))

  const apiBase = config.public.apiUrl || 'http://localhost:8000/api/v1'

  const fetchContacts = async (page = 1, search?: string, tag?: string) => {
    const params = new URLSearchParams({ page: page.toString(), limit: '50' })
    if (search) params.append('search', search)
    if (tag) params.append('tag', tag)

    const response = await $fetch<any>(`${apiBase}/contacts?${params}`, { headers: headers.value })
    return response
  }

  const createContact = async (data: any) => {
    const response = await $fetch<any>(`${apiBase}/contacts`, {
      method: 'POST',
      headers: headers.value,
      body: data
    })
    return response
  }

  const updateContact = async (id: string, data: any) => {
    const response = await $fetch<any>(`${apiBase}/contacts/${id}`, {
      method: 'PUT',
      headers: headers.value,
      body: data
    })
    return response
  }

  const deleteContact = async (id: string) => {
    await $fetch(`${apiBase}/contacts/${id}`, {
      method: 'DELETE',
      headers: headers.value
    })
  }

  const importContacts = async (file: File) => {
    const formData = new FormData()
    formData.append('file', file)

    const response = await $fetch<any>(`${apiBase}/contacts/import`, {
      method: 'POST',
      headers: { Authorization: `Bearer ${accessToken.value}` },
      body: formData
    })
    return response
  }

  return {
    fetchContacts,
    createContact,
    updateContact,
    deleteContact,
    importContacts
  }
}