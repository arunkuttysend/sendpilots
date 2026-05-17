<script setup lang="ts">
definePageMeta({
  layout: 'default',
  middleware: ['auth']
})

const { fetchCampaigns, createCampaign, deleteCampaign, launchCampaign, pauseCampaign } = useCampaign()

const campaigns = ref<any[]>([])
const total = ref(0)
const page = ref(1)
const isLoading = ref(false)
const showCreateModal = ref(false)

const newCampaign = reactive({
  name: '',
  goal_type: 'reply',
  target_ICP: ''
})

onMounted(async () => {
  await loadCampaigns()
})

const loadCampaigns = async () => {
  isLoading.value = true
  const data = await fetchCampaigns(page.value)
  campaigns.value = data.campaigns || []
  total.value = data.total || 0
  isLoading.value = false
}

const handleCreate = async () => {
  const campaign = await createCampaign(newCampaign)
  showCreateModal.value = false
  newCampaign.name = ''
  newCampaign.goal_type = 'reply'
  newCampaign.target_ICP = ''
  await navigateTo(`/campaigns/${campaign.id}/edit`)
}

const handleDelete = async (id: string) => {
  if (confirm('Are you sure you want to delete this campaign?')) {
    await deleteCampaign(id)
    await loadCampaigns()
  }
}

const handleLaunch = async (id: string) => {
  if (confirm('Launch this campaign? This will start sending to all contacts.')) {
    await launchCampaign(id)
    await loadCampaigns()
  }
}

const handlePause = async (id: string) => {
  await pauseCampaign(id)
  await loadCampaigns()
}

const statusColors: Record<string, string> = {
  draft: 'bg-gray-100 text-gray-800 dark:bg-gray-800 dark:text-gray-300',
  active: 'bg-green-100 text-green-800 dark:bg-green-800 dark:text-green-100',
  paused: 'bg-yellow-100 text-yellow-800 dark:bg-yellow-800 dark:text-yellow-100',
  completed: 'bg-blue-100 text-blue-800 dark:bg-blue-800 dark:text-blue-100'
}

const goalLabels: Record<string, string> = {
  reply: 'Get Replies',
  click: 'Link Clicks',
  meeting: 'Book Meeting',
  demo: 'Schedule Demo'
}
</script>

<template>
  <ContainerWrapper>
    <div class="mb-6 flex justify-between items-center">
      <div>
        <h1 class="text-2xl font-bold">Campaigns</h1>
        <p class="text-sm text-muted-foreground mt-1">Manage your outreach campaigns</p>
      </div>
      <Button @click="showCreateModal = true">
        <Icon name="lucide:plus" class="mr-2" />
        New Campaign
      </Button>
    </div>

    <!-- Loading State -->
    <div v-if="isLoading" class="flex items-center justify-center py-12">
      <Icon name="lucide:loader-2" class="w-8 h-8 animate-spin text-muted-foreground" />
    </div>

    <!-- Empty State -->
    <div v-else-if="campaigns.length === 0" class="text-center py-12 border-2 border-dashed rounded-lg">
      <Icon name="lucide:mail" class="w-16 h-16 mx-auto text-gray-300 mb-4" />
      <h3 class="text-lg font-medium mb-2">No campaigns yet</h3>
      <p class="text-gray-500 mb-4">Create your first campaign to start outreach</p>
      <Button @click="showCreateModal = true">
        <Icon name="lucide:plus" class="mr-2" />
        Create Campaign
      </Button>
    </div>

    <!-- Campaigns Grid -->
    <div v-else class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
      <Card v-for="campaign in campaigns" :key="campaign.id" class="hover:shadow-md transition-shadow">
        <CardHeader class="pb-3">
          <div class="flex justify-between items-start">
            <div class="flex-1">
              <NuxtLink :to="`/campaigns/${campaign.id}/edit`" class="font-semibold hover:text-primary">
                {{ campaign.name }}
              </NuxtLink>
              <Badge :class="statusColors[campaign.status || 'draft']" class="mt-2">
                {{ campaign.status || 'draft' }}
              </Badge>
            </div>
            <DropdownMenu>
              <DropdownMenuTrigger as-child>
                <Button variant="ghost" size="sm">
                  <Icon name="lucide:more-horizontal" />
                </Button>
              </DropdownMenuTrigger>
              <DropdownMenuContent align="end">
                <DropdownMenuItem @click="navigateTo(`/campaigns/${campaign.id}/edit`)">
                  <Icon name="lucide:edit" class="mr-2 h-4 w-4" />
                  Edit
                </DropdownMenuItem>
                <DropdownMenuItem @click="navigateTo(`/campaigns/${campaign.id}/analytics`)">
                  <Icon name="lucide:bar-chart-2" class="mr-2 h-4 w-4" />
                  Analytics
                </DropdownMenuItem>
                <DropdownMenuSeparator />
                <DropdownMenuItem
                  v-if="campaign.status === 'draft'"
                  @click="handleLaunch(campaign.id)"
                >
                  <Icon name="lucide:rocket" class="mr-2 h-4 w-4" />
                  Launch
                </DropdownMenuItem>
                <DropdownMenuItem
                  v-if="campaign.status === 'active'"
                  @click="handlePause(campaign.id)"
                >
                  <Icon name="lucide:pause" class="mr-2 h-4 w-4" />
                  Pause
                </DropdownMenuItem>
                <DropdownMenuItem
                  class="text-red-600"
                  @click="handleDelete(campaign.id)"
                >
                  <Icon name="lucide:trash-2" class="mr-2 h-4 w-4" />
                  Delete
                </DropdownMenuItem>
              </DropdownMenuContent>
            </DropdownMenu>
          </div>
        </CardHeader>
        <CardContent>
          <div class="flex items-center gap-4 text-sm text-muted-foreground">
            <div class="flex items-center gap-1">
              <Icon name="lucide:git-branch" class="w-4 h-4" />
              {{ campaign.flow_definition?.nodes?.length || 0 }} nodes
            </div>
            <Badge variant="outline">
              {{ goalLabels[campaign.goal_type] || campaign.goal_type || 'Reply' }}
            </Badge>
          </div>
          <div class="mt-3 text-xs text-muted-foreground">
            Created {{ new Date(campaign.created_at).toLocaleDateString() }}
          </div>
        </CardContent>
      </Card>
    </div>

    <!-- Create Modal -->
    <Dialog v-model:open="showCreateModal">
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Create Campaign</DialogTitle>
          <DialogDescription>
            Create a new outreach campaign
          </DialogDescription>
        </DialogHeader>
        <div class="space-y-4 py-4">
          <div class="space-y-2">
            <Label for="name">Campaign Name</Label>
            <Input
              id="name"
              v-model="newCampaign.name"
              placeholder="My First Campaign"
            />
          </div>
          <div class="space-y-2">
            <Label for="goal">Campaign Goal</Label>
            <Select v-model="newCampaign.goal_type">
              <SelectTrigger id="goal">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="reply">Get Replies</SelectItem>
                <SelectItem value="click">Link Clicks</SelectItem>
                <SelectItem value="meeting">Book Meeting</SelectItem>
                <SelectItem value="demo">Schedule Demo</SelectItem>
              </SelectContent>
            </Select>
          </div>
          <div class="space-y-2">
            <Label for="icp">Target ICP</Label>
            <Input
              id="icp"
              v-model="newCampaign.target_ICP"
              placeholder="SaaS founders in US"
            />
          </div>
        </div>
        <DialogFooter>
          <Button variant="outline" @click="showCreateModal = false">Cancel</Button>
          <Button @click="handleCreate" :disabled="!newCampaign.name">
            Create Campaign
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  </ContainerWrapper>
</template>