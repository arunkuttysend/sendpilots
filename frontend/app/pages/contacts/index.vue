<script setup lang="ts">
definePageMeta({
  layout: 'default',
  middleware: ['auth']
})

const { fetchContacts, createContact, deleteContact, importContacts } = useContact()

const contacts = ref<any[]>([])
const total = ref(0)
const page = ref(1)
const isLoading = ref(false)
const showCreateModal = ref(false)
const searchQuery = ref('')
const showImportModal = ref(false)
const importFile = ref<File | null>(null)

const newContact = reactive({
  email: '',
  first_name: '',
  last_name: '',
  phone: '',
  company: '',
  tags: [] as string[]
})

onMounted(async () => {
  await loadContacts()
})

const loadContacts = async () => {
  isLoading.value = true
  const data = await fetchContacts(page.value, searchQuery.value)
  contacts.value = data.contacts || []
  total.value = data.total || 0
  isLoading.value = false
}

const handleSearch = useDebounceFn(() => {
  page.value = 1
  loadContacts()
}, 300)

watch(searchQuery, handleSearch)

const handleCreate = async () => {
  await createContact(newContact)
  showCreateModal.value = false
  Object.assign(newContact, { email: '', first_name: '', last_name: '', phone: '', company: '', tags: [] })
  await loadContacts()
}

const handleDelete = async (id: string) => {
  if (confirm('Are you sure you want to delete this contact?')) {
    await deleteContact(id)
    await loadContacts()
  }
}

const handleImport = async () => {
  if (!importFile.value) return
  await importContacts(importFile.value)
  showImportModal.value = false
  importFile.value = null
  await loadContacts()
}

const columns = [
  { key: 'email', label: 'Email' },
  { key: 'name', label: 'Name', getValue: (row: any) => `${row.first_name || ''} ${row.last_name || ''}`.trim() || '-' },
  { key: 'company', label: 'Company' },
  { key: 'tags', label: 'Tags', getValue: (row: any) => row.tags?.join(', ') || '-' },
  { key: 'created_at', label: 'Added', getValue: (row: any) => new Date(row.created_at).toLocaleDateString() }
]
</script>

<template>
  <ContainerWrapper>
    <div class="mb-6 flex justify-between items-center">
      <div>
        <h1 class="text-2xl font-bold">Contacts</h1>
        <p class="text-sm text-muted-foreground mt-1">{{ total }} contacts in your workspace</p>
      </div>
      <div class="flex gap-2">
        <Button variant="outline" @click="showImportModal = true">
          <Icon name="lucide:upload" class="mr-2 h-4 w-4" />
          Import CSV
        </Button>
        <Button @click="showCreateModal = true">
          <Icon name="lucide:plus" class="mr-2 h-4 w-4" />
          Add Contact
        </Button>
      </div>
    </div>

    <!-- Search -->
    <div class="mb-6">
      <Input
        v-model="searchQuery"
        placeholder="Search contacts..."
        class="max-w-md"
      >
        <template #prefix>
          <Icon name="lucide:search" class="h-4 w-4 text-muted-foreground" />
        </template>
      </Input>
    </div>

    <!-- Loading -->
    <div v-if="isLoading" class="flex items-center justify-center py-12">
      <Icon name="lucide:loader-2" class="w-8 h-8 animate-spin text-muted-foreground" />
    </div>

    <!-- Empty -->
    <div v-else-if="contacts.length === 0" class="text-center py-12 border-2 border-dashed rounded-lg">
      <Icon name="lucide:users" class="w-16 h-16 mx-auto text-gray-300 mb-4" />
      <h3 class="text-lg font-medium mb-2">No contacts yet</h3>
      <p class="text-gray-500 mb-4">Add contacts or import from CSV</p>
      <div class="flex gap-2 justify-center">
        <Button variant="outline" @click="showImportModal = true">Import CSV</Button>
        <Button @click="showCreateModal = true">Add Contact</Button>
      </div>
    </div>

    <!-- Table -->
    <Card v-else>
      <CardContent class="p-0">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead v-for="col in columns" :key="col.key">{{ col.label }}</TableHead>
              <TableHead class="w-20">Actions</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            <TableRow v-for="contact in contacts" :key="contact.id">
              <TableCell>{{ contact.email }}</TableCell>
              <TableCell>{{ columns[1].getValue?.(contact) || '-' }}</TableCell>
              <TableCell>{{ contact.company || '-' }}</TableCell>
              <TableCell>
                <div class="flex gap-1 flex-wrap">
                  <Badge v-for="tag in (contact.tags || [])" :key="tag" variant="secondary" class="text-xs">
                    {{ tag }}
                  </Badge>
                </div>
              </TableCell>
              <TableCell>{{ columns[4].getValue?.(contact) || '-' }}</TableCell>
              <TableCell>
                <Button variant="ghost" size="sm" @click="handleDelete(contact.id)">
                  <Icon name="lucide:trash-2" class="h-4 w-4 text-destructive" />
                </Button>
              </TableCell>
            </TableRow>
          </TableBody>
        </Table>

        <!-- Pagination -->
        <div class="flex items-center justify-between p-4 border-t">
          <div class="text-sm text-muted-foreground">
            Showing {{ contacts.length }} of {{ total }}
          </div>
          <div class="flex gap-2">
            <Button variant="outline" :disabled="page === 1" @click="page--; loadContacts()">
              Previous
            </Button>
            <Button variant="outline" :disabled="contacts.length < 50" @click="page++; loadContacts()">
              Next
            </Button>
          </div>
        </div>
      </CardContent>
    </Card>

    <!-- Create Modal -->
    <Dialog v-model:open="showCreateModal">
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Add Contact</DialogTitle>
        </DialogHeader>
        <div class="space-y-4 py-4">
          <div class="space-y-2">
            <Label for="email">Email *</Label>
            <Input id="email" v-model="newContact.email" type="email" />
          </div>
          <div class="grid grid-cols-2 gap-4">
            <div class="space-y-2">
              <Label for="first_name">First Name</Label>
              <Input id="first_name" v-model="newContact.first_name" />
            </div>
            <div class="space-y-2">
              <Label for="last_name">Last Name</Label>
              <Input id="last_name" v-model="newContact.last_name" />
            </div>
          </div>
          <div class="space-y-2">
            <Label for="phone">Phone</Label>
            <Input id="phone" v-model="newContact.phone" />
          </div>
          <div class="space-y-2">
            <Label for="company">Company</Label>
            <Input id="company" v-model="newContact.company" />
          </div>
        </div>
        <DialogFooter>
          <Button variant="outline" @click="showCreateModal = false">Cancel</Button>
          <Button @click="handleCreate" :disabled="!newContact.email">Add Contact</Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>

    <!-- Import Modal -->
    <Dialog v-model:open="showImportModal">
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Import Contacts</DialogTitle>
          <DialogDescription>
            Upload a CSV file with columns: email, first_name, last_name, phone, company
          </DialogDescription>
        </DialogHeader>
        <div class="py-4">
          <Input
            type="file"
            accept=".csv"
            @change="(e: Event) => importFile = (e.target as HTMLInputElement).files?.[0] || null"
          />
        </div>
        <DialogFooter>
          <Button variant="outline" @click="showImportModal = false">Cancel</Button>
          <Button @click="handleImport" :disabled="!importFile">Import</Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  </ContainerWrapper>
</template>