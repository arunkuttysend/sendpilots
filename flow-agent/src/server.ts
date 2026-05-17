import Fastify from 'fastify'
import cors from '@fastify/cors'
import { FlowGPTAgent } from './agent'
import { FlowGPTCreateSchema } from './schemas'

const server = Fastify({ logger: true })

await server.register(cors, {
  origin: ['http://localhost:3000', 'http://127.0.0.1:3000'],
  credentials: true,
})

// Store active agents per session
const agents = new Map<string, FlowGPTAgent>()

function getOrCreateAgent(sessionId: string): FlowGPTAgent {
  let agent = agents.get(sessionId)
  if (!agent) {
    agent = new FlowGPTAgent()
    agents.set(sessionId, agent)
  }
  return agent
}

// Chat endpoint
server.post('/api/chat', async (request) => {
  const { sessionId, workspaceId, message } = request.body as any

  if (!message) {
    return { error: 'Message is required' }
  }

  const agent = getOrCreateAgent(sessionId || 'default')

  if (workspaceId) {
    // Could load workspace-specific context here
  }

  return agent.chat(message)
})

// Generate flow endpoint
server.post('/api/generate', async (request) => {
  try {
    const parsed = FlowGPTCreateSchema.parse(request.body)
    const agent = new FlowGPTAgent()

    if (parsed.context) {
      agent.setContext(parsed.context)
    }

    const result = await agent.chat(`Generate a flow for: ${parsed.message}`)

    return {
      flow: result.flow,
      explanation: result.response,
    }
  } catch (error: any) {
    server.log.error(error)
    return { error: error.message || 'Failed to generate flow' }
  }
})

// Reset session
server.post('/api/reset', async (request) => {
  const { sessionId } = request.body as any

  if (sessionId) {
    agents.delete(sessionId)
  }

  return { status: 'reset' }
})

// Health check
server.get('/health', async () => {
  return { status: 'healthy', service: 'flow-gpt-agent' }
})

// Start server
const start = async () => {
  try {
    await server.listen({ port: 3001, host: '0.0.0.0' })
    console.log('FlowGPT Agent running on http://localhost:3001')
  } catch (err) {
    server.log.error(err)
    process.exit(1)
  }
}

start()