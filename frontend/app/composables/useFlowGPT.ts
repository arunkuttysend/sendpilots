const config = useRuntimeConfig()

export interface FlowGPTMessage {
  role: 'user' | 'assistant'
  content: string
  flow?: any
}

export const useFlowGPT = () => {
  const messages = ref<FlowGPTMessage[]>([])
  const isLoading = ref(false)
  const sessionId = ref(crypto.randomUUID())
  const flowAgentUrl = config.public.flowAgentUrl || 'http://localhost:3001'

  const sendMessage = async (message: string) => {
    isLoading.value = true

    try {
      const response = await $fetch<any>(`${flowAgentUrl}/api/chat`, {
        method: 'POST',
        body: {
          sessionId: sessionId.value,
          message,
        },
      })

      messages.value.push({ role: 'user', content: message })
      messages.value.push({
        role: 'assistant',
        content: response.response || response.explanation || 'Flow generated',
        flow: response.flow,
      })

      return response
    } catch (error: any) {
      console.error('FlowGPT error:', error)
      messages.value.push({
        role: 'assistant',
        content: 'Sorry, I had trouble generating the flow. Please try again.',
      })
      return null
    } finally {
      isLoading.value = false
    }
  }

  const applyFlow = (flow: any) => {
    return flow
  }

  const reset = () => {
    messages.value = []
    $fetch(`${flowAgentUrl}/api/reset`, {
      method: 'POST',
      body: { sessionId: sessionId.value },
    }).catch(() => {})
    sessionId.value = crypto.randomUUID()
  }

  return {
    messages,
    isLoading,
    sendMessage,
    applyFlow,
    reset,
    sessionId,
  }
}