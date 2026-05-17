const config = useRuntimeConfig()

export const useCampaign = () => {
  const { accessToken } = useAuth()

  const headers = computed(() => ({
    Authorization: `Bearer ${accessToken.value}`,
    'Content-Type': 'application/json'
  }))

  const apiBase = config.public.apiUrl || 'http://localhost:8000/api/v1'

  const fetchCampaigns = async (page = 1, search?: string) => {
    const params = new URLSearchParams({ page: page.toString(), limit: '50' })
    if (search) params.append('search', search)

    const response = await $fetch<any>(`${apiBase}/campaigns?${params}`, { headers: headers.value })
    return response
  }

  const createCampaign = async (data: { name: string; goal_type?: string; target_ICP?: string }) => {
    const response = await $fetch<any>(`${apiBase}/campaigns`, {
      method: 'POST',
      headers: headers.value,
      body: data
    })
    return response
  }

  const getCampaign = async (id: string) => {
    const response = await $fetch<any>(`${apiBase}/campaigns/${id}`, { headers: headers.value })
    return response
  }

  const updateCampaign = async (id: string, data: any) => {
    const response = await $fetch<any>(`${apiBase}/campaigns/${id}`, {
      method: 'PUT',
      headers: headers.value,
      body: data
    })
    return response
  }

  const launchCampaign = async (id: string) => {
    const response = await $fetch<any>(`${apiBase}/campaigns/${id}/launch`, {
      method: 'POST',
      headers: headers.value
    })
    return response
  }

  const pauseCampaign = async (id: string) => {
    const response = await $fetch<any>(`${apiBase}/campaigns/${id}/pause`, {
      method: 'POST',
      headers: headers.value
    })
    return response
  }

  const deleteCampaign = async (id: string) => {
    await $fetch(`${apiBase}/campaigns/${id}`, {
      method: 'DELETE',
      headers: headers.value
    })
  }

  return {
    fetchCampaigns,
    createCampaign,
    getCampaign,
    updateCampaign,
    launchCampaign,
    pauseCampaign,
    deleteCampaign
  }
}