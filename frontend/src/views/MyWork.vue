<template>
  <div class="my-work-page">
    <div class="page-header">
      <h2>我的工作</h2>
      <div class="filters">
        <el-select v-model="status" clearable placeholder="状态" size="small" style="width: 140px" @change="loadTasks">
          <el-option label="待办" value="todo" />
          <el-option label="进行中" value="in_progress" />
          <el-option label="审核中" value="in_review" />
          <el-option label="已完成" value="done" />
          <el-option label="已取消" value="cancelled" />
        </el-select>
        <el-input
          v-model="keyword"
          placeholder="搜索标题/编号"
          size="small"
          style="width: 220px"
          clearable
          @clear="loadTasks"
          @keyup.enter="loadTasks"
        />
      </div>
    </div>

    <el-card>
      <el-table :data="tasks" v-loading="loading" empty-text="暂无任务" @row-click="goDetail" style="width: 100%">
        <el-table-column prop="task_key" label="编号" width="120" />
        <el-table-column prop="title" label="标题" min-width="260" />
        <el-table-column label="状态" width="120">
          <template #default="{ row }">{{ statusLabel(row.status) }}</template>
        </el-table-column>
        <el-table-column label="优先级" width="100">
          <template #default="{ row }">{{ priorityLabel(row.priority) }}</template>
        </el-table-column>
        <el-table-column label="故事点" width="90">
          <template #default="{ row }">{{ row.story_points ?? '-' }}</template>
        </el-table-column>
        <el-table-column label="截止" width="170">
          <template #default="{ row }">{{ formatDate(row.due_date) }}</template>
        </el-table-column>
      </el-table>
    </el-card>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import api from '../api.js'
import { useAuthStore } from '../stores/auth.js'

const router = useRouter()
const auth = useAuthStore()

const loading = ref(false)
const tasks = ref([])
const status = ref(null)
const keyword = ref('')

onMounted(async () => {
  if (!auth.user) {
    await auth.fetchUser()
  }
  await loadTasks()
})

async function loadTasks() {
  if (!auth.user?.id) return
  loading.value = true
  try {
    const params = { assignee_id: auth.user.id, limit: 200 }
    if (status.value) params.status = status.value
    if (keyword.value) params.keyword = keyword.value
    const { data } = await api.get('/tasks', { params })
    tasks.value = data
  } catch (e) {
    ElMessage.error('加载我的任务失败')
  } finally {
    loading.value = false
  }
}

function goDetail(row) {
  router.push(`/tasks/${row.id}`)
}

function formatDate(d) {
  return d ? new Date(d).toLocaleString('zh-CN') : '-'
}

function statusLabel(s) {
  return { todo: '待办', in_progress: '进行中', in_review: '审核中', done: '已完成', cancelled: '已取消' }[s] || s
}

function priorityLabel(p) {
  return { lowest: '最低', low: '低', medium: '中', high: '高', highest: '最高' }[p] || p
}
</script>

<style scoped>
.my-work-page { padding: 24px; }
.page-header { display: flex; align-items: center; justify-content: space-between; margin-bottom: 16px; }
.page-header h2 { margin: 0; }
.filters { display: flex; gap: 8px; }
</style>
