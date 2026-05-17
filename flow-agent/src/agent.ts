import Anthropic from '@anthropic-ai/sdk'
import { SYSTEM_PROMPT } from './prompts'
import { FlowSchema, FlowGPTCreateSchema } from './schemas'

const anthropic = new Anthropic()

interface FlowContext {
  product?: string
  icp?: string
  goal?: string
  tone?: string
}

export class FlowGPTAgent {
  private context: FlowContext = {}
  private messageHistory: Array<{ role: 'user' | 'assistant'; content: string }> = []

  async chat(message: string): Promise<{ response: string; flow?: any }> {
    this.messageHistory.push({ role: 'user', content: message })

    // Extract context from message
    this.extractContext(message)

    // Check if we have enough context to generate
    if (!this.context.product || !this.context.icp || !this.context.goal) {
      const questions = this.askClarifyingQuestions()
      this.messageHistory.push({ role: 'assistant', content: questions })
      return { response: questions }
    }

    // Generate flow
    try {
      const result = await this.generateFlow(message)
      this.messageHistory.push({ role: 'assistant', content: result.explanation })
      return result
    } catch (error) {
      console.error('Flow generation error:', error)
      return { response: 'Sorry, I had trouble generating the flow. Please try again.' }
    }
  }

  private extractContext(message: string): void {
    const lower = message.toLowerCase()

    // Extract product
    if (!this.context.product) {
      const productPatterns = [
        /(?:product|service|tool|software|platform)[:\s]+([^\n,]+)/i,
        /(?:I'm selling|we sell|selling)[:\s]+([^\n,]+)/i,
        /(?:help|solve|for)[:\s]+([^\n,]+)/i,
      ]
      for (const pattern of productPatterns) {
        const match = message.match(pattern)
        if (match) {
          this.context.product = match[1].trim()
          break
        }
      }
    }

    // Extract ICP
    if (!this.context.icp) {
      const icpPatterns = [
        /(?:target|for|aimed at|looking for)[:\s]+([^\n,]+)/i,
        /(?:founders|cto|ceo|vps?|directors?|managers?)/gi,
        /(?:saas|b2b|ecommerce|startup)/gi,
      ]
      const matches = message.match(icpPatterns)
      if (matches && matches.length > 0) {
        this.context.icp = matches.join(', ')
      }
    }

    // Extract goal
    if (!this.context.goal) {
      if (lower.includes('meeting') || lower.includes('call') || lower.includes('schedule')) {
        this.context.goal = 'meeting'
      } else if (lower.includes('demo')) {
        this.context.goal = 'demo'
      } else if (lower.includes('click') || lower.includes('visit') || lower.includes('traffic')) {
        this.context.goal = 'click'
      } else if (lower.includes('reply') || lower.includes('response')) {
        this.context.goal = 'reply'
      }
    }
  }

  private askClarifyingQuestions(): string {
    const missing: string[] = []

    if (!this.context.product) {
      missing.push('What product/service are you selling?')
    }
    if (!this.context.icp) {
      missing.push('Who is your target audience (ICP)?')
    }
    if (!this.context.goal) {
      missing.push('What is your campaign goal (reply, click, meeting, demo)?')
    }

    return `I'd love to help you create a campaign! To build the perfect flow, please tell me:

1. ${missing[0] || 'What is your product/service?'}
2. ${missing[1] || 'Who is your target audience?'}
3. ${missing[2] || 'What action do you want recipients to take?'}

For example: "I want to sell a project management tool to SaaS founders and book a meeting."

Based on your message so far, I see: ${JSON.stringify(this.context)}`
  }

  private async generateFlow(userMessage: string): Promise<{ response: string; flow: any; explanation: string }> {
    const contextStr = JSON.stringify(this.context)

    const response = await anthropic.messages.create({
      model: 'claude-sonnet-4-20250514',
      max_tokens: 8192,
      system: SYSTEM_PROMPT,
      messages: [
        {
          role: 'user',
          content: `Generate a complete campaign flow for:

Product: ${this.context.product || 'not specified'}
Target ICP: ${this.context.icp || 'not specified'}
Goal: ${this.context.goal || 'reply'}

${userMessage}

Output the complete flow as a JSON object with flow, copy, and explanation fields.`,
        },
      ],
    })

    const text = response.content[0].type === 'text' ? response.content[0].text : ''

    // Parse JSON from response
    const jsonMatch = text.match(/\{[\s\S]*?\n\}/)

    if (!jsonMatch) {
      throw new Error('Failed to parse flow JSON')
    }

    try {
      const parsed = JSON.parse(jsonMatch[0])
      const flow = FlowSchema.parse(parsed.flow || parsed)

      return {
        flow,
        response: parsed.explanation || `Generated a ${flow.nodes.length} node campaign flow`,
        explanation: parsed.explanation || this.generateExplanation(flow),
      }
    } catch (error) {
      console.error('JSON parse error:', error)
      throw new Error('Failed to generate valid flow')
    }
  }

  private generateExplanation(flow: any): string {
    const nodeCount = flow.nodes?.length || 0
    const emailCount = flow.nodes?.filter((n: any) => n.type === 'email').length || 0
    const delayCount = flow.nodes?.filter((n: any) => n.type === 'delay').length || 0

    return `I've created a campaign flow with ${nodeCount} nodes:
- ${emailCount} email step${emailCount !== 1 ? 's' : ''}
- ${delayCount} delay step${delayCount !== 1 ? 's' : ''}

The flow is designed to ${this.context.goal || 'get replies'} from ${this.context.icp || 'your target audience'}. Review the nodes and edit any copy as needed before launching.`
  }

  setContext(context: FlowContext): void {
    this.context = { ...this.context, ...context }
  }

  reset(): void {
    this.context = {}
    this.messageHistory = []
  }

  getContext(): FlowContext {
    return { ...this.context }
  }
}