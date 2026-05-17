<script setup lang="ts">
definePageMeta({
  layout: 'default',
  middleware: ['auth']
})

const { fetchInboxes, deleteInbox, connectGoogle, connectOutlook } = useInbox()

const inboxes = ref<any[]>([])
const isLoading = ref(true)
const showConnectModal = ref(false)

onMounted(async () => {
  await loadInboxes()
})

const loadInboxes = async () => {
  isLoading.value = true
  inboxes.value = await fetchInboxes()
  isLoading.value = false
}

const handleDelete = async (id: string) => {
  if (confirm('Are you sure you want to delete this inbox?')) {
    await deleteInbox(id)
    await loadInboxes()
  }
}

const handleConnectGoogle = async () => {
  await connectGoogle()
}

const handleConnectOutlook = async () => {
  await connectOutlook()
}

const providerLabels: Record<string, string> = {
  gmail: 'Google / GSuite',
  outlook: 'Microsoft / Outlook',
  smtp: 'Custom SMTP'
}

const getHealthColor = (score: number) => {
  if (score >= 80) return 'text-green-600'
  if (score >= 50) return 'text-yellow-600'
  return 'text-red-600'
}
</script>

<template>
  <ContainerWrapper>
    <div class="mb-6 flex justify-between items-center">
      <div>
        <h1 class="text-2xl font-bold">Inboxes</h1>
        <p class="text-sm text-muted-foreground mt-1">Manage your sending email accounts</p>
      </div>
      <Button @click="showConnectModal = true">
        <Icon name="lucide:plus" class="mr-2 h-4 w-4" />
        Connect Inbox
      </Button>
    </div>

    <!-- Loading -->
    <div v-if="isLoading" class="flex items-center justify-center py-12">
      <Icon name="lucide:loader-2" class="w-8 h-8 animate-spin text-muted-foreground" />
    </div>

    <!-- Empty -->
    <div v-else-if="inboxes.length === 0" class="text-center py-12 border-2 border-dashed rounded-lg">
      <Icon name="lucide:mail" class="w-16 h-16 mx-auto text-gray-300 mb-4" />
      <h3 class="text-lg font-medium mb-2">No inboxes connected</h3>
      <p class="text-gray-500 mb-4">Connect your email accounts to start sending</p>
      <Button @click="showConnectModal = true">
        <Icon name="lucide:plus" class="mr-2 h-4 w-4" />
        Connect Inbox
      </Button>
    </div>

    <!-- Inboxes Grid -->
    <div v-else class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
      <Card v-for="inbox in inboxes" :key="inbox.id">
        <CardHeader class="pb-3">
          <div class="flex justify-between items-start">
            <div class="flex items-center gap-3">
              <div class="w-10 h-10 rounded-lg bg-primary/10 flex items-center justify-center">
                <Icon name="lucide:mail" class="h-5 w-5" />
              </div>
              <div>
                <div class="font-semibold">{{ inbox.email_address }}</div>
                <Badge variant="outline">{{ providerLabels[inbox.provider] || inbox.provider }}</Badge>
              </div>
            </div>
            <DropdownMenu>
              <DropdownMenuTrigger as-child>
                <Button variant="ghost" size="sm">
                  <Icon name="lucide:more-horizontal" />
                </Button>
              </DropdownMenuTrigger>
              <DropdownMenuContent align="end">
                <DropdownMenuItem class="text-red-600" @click="handleDelete(inbox.id)">
                  <Icon name="lucide:trash-2" class="mr-2 h-4 w-4" />
                  Delete
                </DropdownMenuItem>
              </DropdownMenuContent>
            </DropdownMenu>
          </div>
        </CardHeader>
        <CardContent>
          <div class="space-y-3">
            <div class="flex justify-between items-center">
              <span class="text-sm text-muted-foreground">Health Score</span>
              <span class="font-semibold" :class="getHealthColor(inbox.health_score)">
                {{ inbox.health_score || 100 }}%
              </span>
            </div>
            <div class="flex justify-between items-center">
              <span class="text-sm text-muted-foreground">Bounce Rate</span>
              <span>{{ inbox.bounce_rate || 0 }}%</span>
            </div>
            <div class="flex justify-between items-center">
              <span class="text-sm text-muted-foreground">Spam Rate</span>
              <span>{{ inbox.spam_rate || 0 }}%</span>
            </div>
            <div class="flex justify-between items-center">
              <span class="text-sm text-muted-foreground">Status</span>
              <Badge :variant="inbox.is_active ? 'default' : 'secondary'">
                {{ inbox.is_active ? 'Active' : 'Inactive' }}
              </Badge>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>

    <!-- Connect Modal -->
    <Dialog v-model:open="showConnectModal">
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Connect Inbox</DialogTitle>
          <DialogDescription>
            Connect your email account to start sending campaigns
          </DialogDescription>
        </DialogHeader>
        <div class="space-y-4 py-4">
          <Card class="cursor-pointer hover:bg-accent" @click="handleConnectGoogle">
            <CardContent class="p-4 flex items-center gap-4">
              <Icon name="logos:google-icon" class="h-8 w-8" />
              <div>
                <div class="font-medium">Google / GSuite</div>
                <div class="text-sm text-muted-foreground">Connect using Google OAuth</div>
              </div>
            </CardContent>
          </Card>
          <Card class="cursor-pointer hover:bg-accent" @click="handleConnectOutlook">
            <CardContent class="p-4 flex items-center gap-4">
              <Icon name="logos:microsoft" class="h-8 w-8" />
              <div>
                <div class="font-medium">Microsoft / Outlook</div>
                <div class="text-sm text-muted-foreground">Connect using Microsoft OAuth</div>
              </div>
            </CardContent>
          </Card>
          <Card class="cursor-pointer hover:bg-accent">
            <CardContent class="p-4">
              <div class="font-medium">Custom SMTP</div>
              <div class="text-sm text-muted-foreground">Use your own SMTP server</div>
            </CardContent>
          </Card>
        </div>
        <DialogFooter>
          <Button variant="outline" @click="showConnectModal = false">Cancel</Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  </ContainerWrapper>
</template>