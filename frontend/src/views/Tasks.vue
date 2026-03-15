<template>
  <div>
    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 16px">
      <h2 style="margin: 0">任务管理</h2>
      <div style="display:flex; gap:8px">
        <el-select v-model="viewMode" size="default" style="width: 120px">
          <el-option label="列表视图" value="list" />
          <el-option label="树状视图" value="tree" />
        </el-select>
        <el-select v-model="filterStatus" clearable placeholder="状态筛选" size="default" style="width: 130px">
          <el-option label="待办" value="todo" />
          <el-option label="进行中" value="in_progress" />
          <el-option label="已完成" value="done" />
          <el-option label="已取消" value="cancelled" />
        </el-select>
        <el-button type="primary" @click="openCreateDialog()">
          <el-icon><Plus /></el-icon> 新建任务
        </el-button>
      </div>
    </div>

    <!-- 列表视图 -->
    <el-card v-if="viewMode === 'list'" shadow="hover">
      <el-table :data="tasks" stripe style="width: 100%" v-loading="loading">
        <el-table-column prop="id" label="ID" width="60" />
        <el-table-column prop="title" label="标题" min-width="200">
          <template #default="{ row }">
            <span :style="{ paddingLeft: (row.level - 1) * 16 + 'px' }" class="task-link" @click="openTask(row.id)">
              <el-tag v-if="row.level > 1" size="small" type="info" style="margin-right: 4px">L{{ row.level }}</el-tag>
              {{ row.title }}
            </span>
          </template>
        </el-table-column>
        <el-table-column prop="status" label="状态" width="110">
          <template #default="{ row }">
            <el-tag :type="statusType(row.status)" size="small">{{ statusLabel(row.status) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="priority" label="优先级" width="90">
          <template #default="{ row }">
            <el-tag :type="priorityType(row.priority)" size="small">{{ priorityLabel(row.priority) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="创建者" width="100">
          <template #default="{ row }">{{ row.creator?.username || '-' }}</template>
        </el-table-column>
        <el-table-column label="指派" width="100">
          <template #default="{ row }">{{ row.assignee?.username || '-' }}</template>
        </el-table-column>
        <el-table-column label="操作" width="220" fixed="right">
          <template #default="{ row }">
            <el-button size="small" @click="openCreateDialog(row.id)" :disabled="row.level >= 5">
              <el-icon><Plus /></el-icon> 子任务
            </el-button>
            <el-button size="small" type="primary" @click="openEditDialog(row)">编辑</el-button>
            <el-popconfirm title="确定删除？含子任务" @confirm="deleteTask(row.id)">
              <template #reference>
                <el-button size="small" type="danger">删除</el-button>
              </template>
            </el-popconfirm>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 树状视图 -->
    <el-card v-else shadow="hover">
      <div v-loading="loading">
        <TaskTreeNode v-for="node in treeData" :key="node.id" :node="node" :depth="0"
          @add-child="openCreateDialog" @edit="openEditDialog" @delete="deleteTask" @open="openTask" />
        <el-empty v-if="!treeData.length && !loading" description="暂无任务" />
      </div>
    </el-card>

    <!-- 创建/编辑对话框 -->
    <el-dialog v-model="dialogVisible" :title="isEdit ? '编辑任务' : '新建任务'" width="520px" destroy-on-close>
      <el-form :model="form" label-width="80px">
        <el-form-item label="标题" required>
          <el-input v-model="form.title" placeholder="请输入任务标题" />
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="form.description" type="textarea" :rows="3" placeholder="任务描述（可选）" />
        </el-form-item>
        <el-form-item label="状态">
          <el-select v-model="form.status" style="width: 100%">
            <el-option label="待办" value="todo" />
            <el-option label="进行中" value="in_progress" />
            <el-option label="已完成" value="done" />
            <el-option label="已取消" value="cancelled" />
          </el-select>
        </el-form-item>
        <el-form-item label="优先级">
          <el-select v-model="form.priority" style="width: 100%">
            <el-option label="最低" value="lowest" />
            <el-option label="低" value="low" />
            <el-option label="中" value="medium" />
            <el-option label="高" value="high" />
            <el-option label="最高" value="highest" />
          </el-select>
        </el-form-item>
        <el-form-item label="指派给">
          <el-select v-model="form.assignee_id" clearable placeholder="选择用户" style="width: 100%">
            <el-option v-for="u in users" :key="u.id" :label="u.username" :value="u.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="截止日期">
          <el-date-picker v-model="form.due_date" type="datetime" placeholder="选择截止日期" style="width: 100%" />
        </el-form-item>
        <el-form-item v-if="form.parent_id" label="父任务">
          <el-tag>ID: {{ form.parent_id }}</el-tag>
        </el-form-item>

        <!-- 文件附件（仅编辑模式） -->
        <el-form-item v-if="isEdit" label="附件">
          <div style="width: 100%">
            <el-upload
              :action="`/api/tasks/${editId}/files`"
              :headers="{ Authorization: `Bearer ${authToken}` }"
              :on-success="onUploadSuccess"
              :on-error="onUploadError"
              :show-file-list="false"
              style="margin-bottom: 8px"
            >
              <el-button size="small" type="primary"><el-icon><Upload /></el-icon> 上传文件</el-button>
            </el-upload>
            <div v-for="f in attachments" :key="f.id" style="display: flex; align-items: center; gap: 8px; margin-bottom: 4px">
              <el-icon><Document /></el-icon>
              <a :href="`/api/tasks/${editId}/files/${f.id}/download`" target="_blank" style="flex: 1">
                {{ f.filename }} <span style="color: #999; font-size: 12px">({{ formatSize(f.filesize) }})</span>
              </a>
              <el-button size="small" text type="danger" @click="deleteFile(f.id)">
                <el-icon><Delete /></el-icon>
              </el-button>
            </div>
            <div v-if="!attachments.length" style="color: #999; font-size: 13px">暂无附件</div>
          </div>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="submitForm" :loading="submitting">{{ isEdit ? '保存' : '创建' }}</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted, watch } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import api from '../api.js'
import TaskTreeNode from '../components/TaskTreeNode.vue'

const router = useRouter()
const viewMode = ref('list')
const filterStatus = ref('')
const loading = ref(false)
const tasks = ref([])
const treeData = ref([])
const users = ref([])
const dialogVisible = ref(false)
const isEdit = ref(false)
const editId = ref(null)
const submitting = ref(false)
const attachments = ref([])
const authToken = localStorage.getItem('token') || ''

const defaultForm = () => ({
  title: '', description: '', status: 'todo', priority: 'medium',
  parent_id: null, assignee_id: null, due_date: null,
})
const form = ref(defaultForm())

async function fetchTasks() {
  loading.value = true
  try {
    const params = {}
    if (filterStatus.value) params.status = filterStatus.value
    const { data } = await api.get('/tasks', { params })
    tasks.value = data
  } finally {
    loading.value = false
  }
}

async function fetchTree() {
  loading.value = true
  try {
    const { data } = await api.get('/tasks/tree')
    treeData.value = data
  } finally {
    loading.value = false
  }
}

async function fetchUsers() {
  try {
    const { data } = await api.get('/users')
    users.value = data
  } catch { /* ignore if no permission */ }
}

function openCreateDialog(parentId = null) {
  isEdit.value = false
  editId.value = null
  form.value = defaultForm()
  if (parentId) form.value.parent_id = parentId
  dialogVisible.value = true
}

function openEditDialog(task) {
  isEdit.value = true
  editId.value = task.id
  form.value = {
    title: task.title,
    description: task.description,
    status: task.status,
    priority: task.priority,
    parent_id: task.parent_id,
    assignee_id: task.assignee_id,
    due_date: task.due_date,
  }
  fetchAttachments(task.id)
  dialogVisible.value = true
}

async function fetchAttachments(taskId) {
  try {
    const { data } = await api.get(`/tasks/${taskId}/files`)
    attachments.value = data
  } catch { attachments.value = [] }
}

function onUploadSuccess() {
  ElMessage.success('上传成功')
  if (editId.value) fetchAttachments(editId.value)
}

function onUploadError() {
  ElMessage.error('上传失败')
}

async function deleteFile(fileId) {
  await api.delete(`/tasks/${editId.value}/files/${fileId}`)
  ElMessage.success('已删除')
  fetchAttachments(editId.value)
}

function formatSize(bytes) {
  if (bytes < 1024) return bytes + ' B'
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB'
  return (bytes / 1024 / 1024).toFixed(1) + ' MB'
}

async function submitForm() {
  if (!form.value.title.trim()) return ElMessage.warning('请输入任务标题')
  submitting.value = true
  try {
    if (isEdit.value) {
      const { parent_id, ...body } = form.value
      await api.put(`/tasks/${editId.value}`, body)
      ElMessage.success('已更新')
    } else {
      await api.post('/tasks', form.value)
      ElMessage.success('已创建')
    }
    dialogVisible.value = false
    refresh()
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || '操作失败')
  } finally {
    submitting.value = false
  }
}

async function deleteTask(id) {
  await api.delete(`/tasks/${id}`)
  ElMessage.success('已删除')
  refresh()
}

function openTask(id) {
  router.push(`/tasks/${id}`)
}

function refresh() {
  if (viewMode.value === 'tree') fetchTree()
  else fetchTasks()
}

watch(viewMode, refresh)
watch(filterStatus, fetchTasks)

onMounted(() => {
  fetchTasks()
  fetchTree()
  fetchUsers()
})

function statusType(s) {
  return { todo: 'info', in_progress: '', done: 'success', cancelled: 'danger' }[s] || 'info'
}
function statusLabel(s) {
  return { todo: '待办', in_progress: '进行中', done: '已完成', cancelled: '已取消' }[s] || s
}
function priorityType(p) {
  return { lowest: 'info', low: 'info', medium: '', high: 'warning', highest: 'danger' }[p] || ''
}
function priorityLabel(p) {
  return { lowest: '最低', low: '低', medium: '中', high: '高', highest: '最高' }[p] || p
}
</script>

<style scoped>
.task-link { cursor: pointer; color: #0052cc; }
.task-link:hover { text-decoration: underline; }
</style>
