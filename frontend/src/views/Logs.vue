<template>
  <div>
    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 16px">
      <h2 style="margin: 0">操作日志</h2>
      <div style="display: flex; gap: 8px">
        <el-select v-model="filterAction" clearable placeholder="操作类型" size="default" style="width: 150px">
          <el-option label="创建任务" value="create_task" />
          <el-option label="更新任务" value="update_task" />
          <el-option label="删除任务" value="delete_task" />
          <el-option label="上传文件" value="upload_file" />
          <el-option label="删除文件" value="delete_file" />
        </el-select>
        <el-button @click="fetchLogs">刷新</el-button>
      </div>
    </div>

    <el-card shadow="hover">
      <el-table :data="logs" stripe style="width: 100%" v-loading="loading">
        <el-table-column prop="id" label="ID" width="60" />
        <el-table-column label="用户" width="120">
          <template #default="{ row }">{{ row.user?.username || '-' }}</template>
        </el-table-column>
        <el-table-column label="操作" width="120">
          <template #default="{ row }">
            <el-tag :type="actionType(row.action)" size="small">{{ actionLabel(row.action) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="task_id" label="任务ID" width="80">
          <template #default="{ row }">{{ row.task_id || '-' }}</template>
        </el-table-column>
        <el-table-column prop="detail" label="详情" min-width="250" />
        <el-table-column label="时间" width="180">
          <template #default="{ row }">{{ formatDate(row.created_at) }}</template>
        </el-table-column>
      </el-table>

      <div style="margin-top: 16px; text-align: center">
        <el-button :disabled="offset === 0" @click="prevPage">上一页</el-button>
        <span style="margin: 0 12px; color: #999">第 {{ page }} 页</span>
        <el-button :disabled="logs.length < pageSize" @click="nextPage">下一页</el-button>
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, onMounted, watch, computed } from 'vue'
import api from '../api.js'

const loading = ref(false)
const logs = ref([])
const filterAction = ref('')
const offset = ref(0)
const pageSize = 30

const page = computed(() => Math.floor(offset.value / pageSize) + 1)

async function fetchLogs() {
  loading.value = true
  try {
    const params = { limit: pageSize, offset: offset.value }
    if (filterAction.value) params.action = filterAction.value
    const { data } = await api.get('/logs', { params })
    logs.value = data
  } finally {
    loading.value = false
  }
}

function prevPage() {
  offset.value = Math.max(0, offset.value - pageSize)
  fetchLogs()
}

function nextPage() {
  offset.value += pageSize
  fetchLogs()
}

watch(filterAction, () => { offset.value = 0; fetchLogs() })
onMounted(fetchLogs)

function actionType(a) {
  return {
    create_task: 'success', update_task: '', delete_task: 'danger',
    upload_file: 'warning', delete_file: 'info'
  }[a] || 'info'
}

function actionLabel(a) {
  return {
    create_task: '创建任务', update_task: '更新任务', delete_task: '删除任务',
    upload_file: '上传文件', delete_file: '删除文件'
  }[a] || a
}

function formatDate(d) {
  return d ? new Date(d).toLocaleString('zh-CN') : '-'
}
</script>
