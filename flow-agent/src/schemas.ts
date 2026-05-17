import { z } from 'zod'

export const FlowNodeSchema = z.object({
  id: z.string(),
  type: z.enum(['trigger', 'email', 'delay', 'condition', 'sms', 'goal']),
  position: z.object({ x: z.number(), y: z.number() }),
  data: z.object({
    label: z.string(),
    config: z.record(z.any()).default({}),
  }),
})

export const FlowEdgeSchema = z.object({
  id: z.string(),
  source: z.string(),
  target: z.string(),
  type: z.enum(['default', 'condition-true', 'condition-false']).optional(),
})

export const FlowSchema = z.object({
  nodes: z.array(FlowNodeSchema),
  edges: z.array(FlowEdgeSchema),
})

export const FlowGPTCreateSchema = z.object({
  workspaceId: z.string(),
  message: z.string(),
  context: z.object({
    product: z.string().optional(),
    icp: z.string().optional(),
    goal: z.enum(['reply', 'click', 'meeting', 'demo']).optional(),
    tone: z.string().optional(),
  }).optional(),
})

export interface CopyItem {
  nodeId: string
  type: 'email' | 'sms'
  subject?: string
  body: string
}

export interface FlowGPTRresponse {
  flow: z.infer<typeof FlowSchema>
  copy: CopyItem[]
  explanation: string
}