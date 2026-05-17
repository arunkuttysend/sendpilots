<script setup lang="ts">
definePageMeta({
  layout: 'default',
  middleware: ['auth']
})

const route = useRoute()
const router = useRouter()
const { getCampaign, updateCampaign, launchCampaign } = useCampaign()

const campaignId = route.params.id as string
const campaign = ref<any>(null)
const isLoading = ref(true)
const isSaving = ref(false)
const isLaunching = ref(false)

const localNodes = ref<any[]>([])
const localEdges = ref<any[]>([])
const selectedNode = ref<any>(null)

onMounted(async () => {
  const data = await getCampaign(campaignId)
  campaign.value = data
  localNodes.value = data.flow_definition?.nodes || []
  localEdges.value = data.flow_definition?.edges || []
  isLoading.value = false
})

const handleUpdate = async ({ nodes, edges }: { nodes: any[], edges: any[] }) => {
  localNodes.value = nodes
  localEdges.value = edges
}

const handleSave = async () => {
  isSaving.value = true
  try {
    await updateCampaign(campaignId, {
      flow_definition: { nodes: localNodes.value, edges: localEdges.value }
    })
  } finally {
    isSaving.value = false
  }
}

const handleLaunch = async () => {
  if (confirm('Launch this campaign? This will start sending to all contacts.')) {
    isLaunching.value = true
    try {
      // Save first
      await updateCampaign(campaignId, {
        flow_definition: { nodes: localNodes.value, edges: localEdges.value }
      })
      await launchCampaign(campaignId)
      await router.push(`/campaigns/${campaignId}/analytics`)
    } finally {
      isLaunching.value = false
    }
  }
}

const addNode = (type: string) => {
  const id = `node_${Date.now()}`
  const newNode = {
    id,
    type,
    position: { x: 250, y: localNodes.value.length * 100 },
    data: getDefaultNodeData(type)
  }
  localNodes.value = [...localNodes.value, newNode]
}

const getDefaultNodeData = (type: string) => {
  switch (type) {
    case 'email':
      return { label: 'Send Email', config: { subject: '', body: '' } }
    case 'delay':
      return { label: 'Wait', config: { duration: 1, unit: 'hours' } }
    case 'condition':
      return { label: 'If/Else', config: { condition: 'replied' } }
    case 'sms':
      return { label: 'Send SMS', config: { message: '' } }
    default:
      return { label: type, config: {} }
  }
}

const deleteNode = (nodeId: string) => {
  localNodes.value = localNodes.value.filter(n => n.id !== nodeId)
  localEdges.value = localEdges.value.filter(e => e.source !== nodeId && e.target !== nodeId)
  selectedNode.value = null
}

const statusColors: Record<string, string> = {
  draft: 'bg-gray-100 text-gray-800',
  active: 'bg-green-100 text-green-800',
  paused: 'bg-yellow-100 text-yellow-800',
  completed: 'bg-blue-100 text-blue-800'
}
</script>

<template>
  <div class="h-[calc(100vh-66px)] flex flex-col">
    <!-- Header -->
    <div class="flex items-center justify-between p-4 border-b bg-background">
      <div class="flex items-center gap-4">
        <Button variant="ghost" @click="router.back()">
          <Icon name="lucide:arrow-left" class="mr-2" />
          Back
        </Button>
        <div v-if="campaign">
          <h1 class="font-semibold">{{ campaign.name }}</h1>
          <Badge :class="statusColors[campaign.status]">{{ campaign.status }}</Badge>
        </div>
      </div>

      <div class="flex items-center gap-2">
        <span v-if="isSaving" class="text-sm text-muted-foreground">
          <Icon name="lucide:loader-2" class="animate-spin mr-1" />
          Saving...
        </span>
        <Button variant="outline" @click="handleSave">
          <Icon name="lucide:save" class="mr-2" />
          Save
        </Button>
        <Button
          v-if="campaign?.status === 'draft'"
          @click="handleLaunch"
          :disabled="isLaunching"
        >
          <Icon v-if="isLaunching" name="lucide:loader-2" class="animate-spin mr-2" />
          <Icon v-else name="lucide:rocket" class="mr-2" />
          {{ isLaunching ? 'Launching...' : 'Launch' }}
        </Button>
      </div>
    </div>

    <!-- Canvas -->
    <div class="flex-1 flex">
      <!-- Left sidebar - Node types -->
      <div class="w-48 border-r bg-background p-4">
        <h3 class="font-semibold mb-3">Add Node</h3>
        <div class="space-y-2">
          <Button
            v-for="type in ['email', 'delay', 'condition', 'sms', 'goal']"
            :key="type"
            variant="outline"
            class="w-full justify-start"
            @click="addNode(type)"
          >
            <Icon :name="getNodeIcon(type)" class="mr-2 h-4 w-4" />
            {{ type }}
          </Button>
        </div>

        <div class="mt-6">
          <h3 class="font-semibold mb-3">Nodes</h3>
          <div class="space-y-1 text-sm">
            <div
              v-for="node in localNodes"
              :key="node.id"
              class="p-2 rounded hover:bg-accent cursor-pointer"
              :class="{ 'bg-accent': selectedNode?.id === node.id }"
              @click="selectedNode = node"
            >
              <div class="flex items-center gap-2">
                <Icon :name="getNodeIcon(node.type)" class="h-4 w-4" />
                {{ node.data?.label || node.type }}
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- Canvas area -->
      <div class="flex-1 relative overflow-auto bg-muted/30">
        <div class="p-8">
          <!-- Simple visual representation -->
          <div class="space-y-4 max-w-2xl mx-auto">
            <Card
              v-for="(node, index) in localNodes"
              :key="node.id"
              class="cursor-pointer hover:ring-2 hover:ring-primary transition-all"
              :class="{ 'ring-2 ring-primary': selectedNode?.id === node.id }"
              @click="selectedNode = node"
            >
              <CardContent class="p-4">
                <div class="flex items-center justify-between">
                  <div class="flex items-center gap-3">
                    <div :class="getNodeColorClass(node.type)" class="w-10 h-10 rounded-lg flex items-center justify-center">
                      <Icon :name="getNodeIcon(node.type)" class="h-5 w-5" />
                    </div>
                    <div>
                      <div class="font-medium">{{ node.data?.label || node.type }}</div>
                      <div class="text-sm text-muted-foreground capitalize">{{ node.type }}</div>
                    </div>
                  </div>
                  <Button
                    variant="ghost"
                    size="sm"
                    @click.stop="deleteNode(node.id)"
                  >
                    <Icon name="lucide:trash-2" class="h-4 w-4 text-destructive" />
                  </Button>
                </div>

                <!-- Node config preview -->
                <div v-if="node.type === 'email'" class="mt-3 pt-3 border-t">
                  <div class="text-sm">
                    <div class="font-medium">Subject: {{ node.data?.config?.subject || 'Not set' }}</div>
                  </div>
                </div>
                <div v-if="node.type === 'delay'" class="mt-3 pt-3 border-t">
                  <div class="text-sm">
                    Wait {{ node.data?.config?.duration || 1 }} {{ node.data?.config?.unit || 'hours' }}
                  </div>
                </div>
                <div v-if="node.type === 'condition'" class="mt-3 pt-3 border-t">
                  <div class="text-sm">
                    If {{ node.data?.config?.condition || 'replied' }}
                  </div>
                </div>
              </CardContent>
            </Card>
          </div>

          <!-- Empty state -->
          <div v-if="localNodes.length === 0" class="text-center py-12">
            <Icon name="lucide:git-branch" class="w-16 h-16 mx-auto text-gray-300 mb-4" />
            <h3 class="text-lg font-medium">No nodes yet</h3>
            <p class="text-gray-500">Add nodes from the sidebar to build your flow</p>
          </div>
        </div>
      </div>

      <!-- Right panel - Config -->
      <div v-if="selectedNode" class="w-80 border-l bg-background overflow-y-auto">
        <div class="p-4 border-b flex justify-between items-center">
          <h3 class="font-semibold capitalize">{{ selectedNode.type }} Node</h3>
          <Button variant="ghost" size="sm" @click="selectedNode = null">
            <Icon name="lucide:x" />
          </Button>
        </div>

        <div class="p-4 space-y-4">
          <div class="space-y-2">
            <Label>Label</Label>
            <Input v-model="selectedNode.data.label" />
          </div>

          <template v-if="selectedNode.type === 'email'">
            <div class="space-y-2">
              <Label>Subject</Label>
              <Input v-model="selectedNode.data.config.subject" placeholder="Email subject..." />
            </div>
            <div class="space-y-2">
              <Label>Body</Label>
              <Textarea v-model="selectedNode.data.config.body" rows="8" placeholder="Email body..." />
            </div>
            <div class="space-y-2">
              <Label>From Name</Label>
              <Input v-model="selectedNode.data.config.fromName" placeholder="Your name" />
            </div>
          </template>

          <template v-if="selectedNode.type === 'delay'">
            <div class="flex gap-2">
              <div class="flex-1 space-y-2">
                <Label>Duration</Label>
                <Input v-model="selectedNode.data.config.duration" type="number" />
              </div>
              <div class="flex-1 space-y-2">
                <Label>Unit</Label>
                <Select v-model="selectedNode.data.config.unit">
                  <SelectTrigger>
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="minutes">Minutes</SelectItem>
                    <SelectItem value="hours">Hours</SelectItem>
                    <SelectItem value="days">Days</SelectItem>
                  </SelectContent>
                </Select>
              </div>
            </div>
          </template>

          <template v-if="selectedNode.type === 'condition'">
            <div class="space-y-2">
              <Label>Condition</Label>
              <Select v-model="selectedNode.data.config.condition">
                <SelectTrigger>
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="opened">Email Opened</SelectItem>
                  <SelectItem value="clicked">Link Clicked</SelectItem>
                  <SelectItem value="replied">Replied</SelectItem>
                  <SelectItem value="no_reply">No Reply</SelectItem>
                </SelectContent>
              </Select>
            </div>
          </template>

          <template v-if="selectedNode.type === 'sms'">
            <div class="space-y-2">
              <Label>Message</Label>
              <Textarea v-model="selectedNode.data.config.message" rows="4" placeholder="SMS message..." />
            </div>
          </template>

          <Button variant="destructive" class="w-full" @click="deleteNode(selectedNode.id)">
            Delete Node
          </Button>
        </div>
      </div>
    </div>
  </div>
</template>

<script lang="ts">
const getNodeIcon = (type: string) => {
  const icons: Record<string, string> = {
    trigger: 'lucide:play',
    email: 'lucide:mail',
    delay: 'lucide:clock',
    condition: 'lucide:git-branch',
    sms: 'lucide:message-square',
    goal: 'lucide:target'
  }
  return icons[type] || 'lucide:circle'
}

const getNodeColorClass = (type: string) => {
  const classes: Record<string, string> = {
    trigger: 'bg-blue-100 text-blue-600',
    email: 'bg-blue-100 text-blue-600',
    delay: 'bg-yellow-100 text-yellow-600',
    condition: 'bg-purple-100 text-purple-600',
    sms: 'bg-green-100 text-green-600',
    goal: 'bg-green-100 text-green-600'
  }
  return classes[type] || 'bg-gray-100 text-gray-600'
}
</script>