<script setup lang="ts">
definePageMeta({
  layout: 'default',
  middleware: ['auth']
})

const route = useRoute()
const router = useRouter()
const { getCampaign } = useCampaign()

const campaignId = route.params.id as string
const campaign = ref<any>(null)
const isLoading = ref(true)

const metrics = ref({
  total: 0,
  active: 0,
  completed: 0,
  conversionRate: 0
})

onMounted(async () => {
  campaign.value = await getCampaign(campaignId)
  isLoading.value = false
})
</script>

<template>
  <ContainerWrapper>
    <div class="mb-6 flex items-center gap-4">
      <Button variant="ghost" @click="router.back()">
        <Icon name="lucide:arrow-left" class="mr-2" />
        Back
      </Button>
      <div v-if="campaign">
        <h1 class="text-2xl font-bold">{{ campaign.name }}</h1>
        <p class="text-muted-foreground">Campaign Analytics</p>
      </div>
    </div>

    <div v-if="isLoading" class="flex items-center justify-center py-12">
      <Icon name="lucide:loader-2" class="w-8 h-8 animate-spin text-muted-foreground" />
    </div>

    <template v-else-if="campaign">
      <!-- Metric Cards -->
      <div class="grid grid-cols-4 gap-4 mb-6">
        <Card>
          <CardContent class="pt-6">
            <div class="text-2xl font-bold">{{ metrics.total }}</div>
            <div class="text-sm text-muted-foreground">Total Contacts</div>
          </CardContent>
        </Card>
        <Card>
          <CardContent class="pt-6">
            <div class="text-2xl font-bold">{{ metrics.active }}</div>
            <div class="text-sm text-muted-foreground">Active</div>
          </CardContent>
        </Card>
        <Card>
          <CardContent class="pt-6">
            <div class="text-2xl font-bold">{{ metrics.completed }}</div>
            <div class="text-sm text-muted-foreground">Completed</div>
          </CardContent>
        </Card>
        <Card>
          <CardContent class="pt-6">
            <div class="text-2xl font-bold">{{ metrics.conversionRate }}%</div>
            <div class="text-sm text-muted-foreground">Conversion Rate</div>
          </CardContent>
        </Card>
      </div>

      <!-- Campaign Status -->
      <div class="grid grid-cols-2 gap-6">
        <Card>
          <CardHeader>
            <CardTitle>Campaign Information</CardTitle>
          </CardHeader>
          <CardContent>
            <div class="space-y-4">
              <div class="flex justify-between">
                <span class="text-muted-foreground">Status</span>
                <Badge>{{ campaign.status }}</Badge>
              </div>
              <div class="flex justify-between">
                <span class="text-muted-foreground">Goal</span>
                <span>{{ campaign.goal_type || 'Reply' }}</span>
              </div>
              <div class="flex justify-between">
                <span class="text-muted-foreground">Created</span>
                <span>{{ new Date(campaign.created_at).toLocaleDateString() }}</span>
              </div>
              <div v-if="campaign.launched_at" class="flex justify-between">
                <span class="text-muted-foreground">Launched</span>
                <span>{{ new Date(campaign.launched_at).toLocaleDateString() }}</span>
              </div>
              <div class="flex justify-between">
                <span class="text-muted-foreground">Target ICP</span>
                <span>{{ campaign.target_ICP || 'Not set' }}</span>
              </div>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Flow Overview</CardTitle>
          </CardHeader>
          <CardContent>
            <div class="space-y-4">
              <div class="flex justify-between">
                <span class="text-muted-foreground">Total Nodes</span>
                <span>{{ campaign.flow_definition?.nodes?.length || 0 }}</span>
              </div>
              <div class="flex justify-between">
                <span class="text-muted-foreground">Email Nodes</span>
                <span>{{ campaign.flow_definition?.nodes?.filter((n: any) => n.type === 'email').length || 0 }}</span>
              </div>
              <div class="flex justify-between">
                <span class="text-muted-foreground">Delay Nodes</span>
                <span>{{ campaign.flow_definition?.nodes?.filter((n: any) => n.type === 'delay').length || 0 }}</span>
              </div>
              <div class="flex justify-between">
                <span class="text-muted-foreground">Condition Nodes</span>
                <span>{{ campaign.flow_definition?.nodes?.filter((n: any) => n.type === 'condition').length || 0 }}</span>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>

      <!-- Actions -->
      <div class="mt-6 flex gap-4">
        <Button variant="outline" @click="navigateTo(`/campaigns/${campaignId}/edit`)">
          <Icon name="lucide:edit" class="mr-2 h-4 w-4" />
          Edit Campaign
        </Button>
        <Button v-if="campaign.status === 'active'" variant="outline">
          <Icon name="lucide:pause" class="mr-2 h-4 w-4" />
          Pause Campaign
        </Button>
      </div>
    </template>
  </ContainerWrapper>
</template>