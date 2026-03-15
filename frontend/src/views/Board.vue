<template>
  <div class="board-page">
    <!-- Board Header -->
    <div class="board-header">
      <div class="board-header-left">
        <h2>{{ project?.name || '看板' }}</h2>
        <el-input
          v-model="searchKeyword"
          placeholder="搜索任务..."
          prefix-icon="Search"
          clearable
          size="small"
          style="width: 200px; margin-left: 16px"
          @input="filterCards"
        />
      </div>
      <div class="board-header-right">
        <!-- User filter avatars -->
        <div class="user-filter">
          <div
            v-for="u in users"
            :key="u.id"
            class="user-chip"
            :class="{ active: filterUserId === u.id }"
            @click="toggleUserFilter(u.id)"
            :title="u.display_name || u.username"
          >
            <div class="chip-avatar" :style="{ background: u.avatar_color || '#409eff' }">
              {{ (u.display_name || u.username).charAt(0).toUpperCase() }}
            </div>
          </div>
          <div
            v-if="filterUserId"
            class="clear-filter"
            @click="filterUserId = null; loadBoard()"
          >✕</div>
        </div>
        <el-button type="primary" size="small" @click="openCreateDialog">
          <el-icon><Plus /></el-icon> 创建任务
        </el-button>
      </div>
    </div>

    <!-- Board Columns -->
    <div class="board-columns">
      <div
        v-for="col in columns"
        :key="col.key"
        class="board-column"
      >
        <div class="column-header">
          <span class="column-dot" :style="{ background: col.color }"></span>
          <span class="column-title">{{ col.label }}</span>
          <span class="column-count">{{ col.tasks.length }}</span>
        </div>
        <div class="column-body">
          <Draggable
            :list="col.tasks"
            group="tasks"
            item-key="id"
            @end="onDragEnd($event, col.key)"
            class="draggable-list"
          >
            <template #item="{ element: task }">
              <div class="task-card" @click="openDetail(task)">
                <div class="card-labels" v-if="task.labels?.length">
                  <span v-for="lb in task.labels" :key="lb.id" class="card-label" :style="{ background: lb.color }">{{ lb.name }}</span>
                </div>
                <div class="card-title">{{ task.title }}</div>
                <div class="card-bottom">
                  <div class="card-meta">
                    <span class="card-key">{{ task.task_key }}</span>
                    <span class="card-priority" :class="'priority-' + task.priority">{{ priorityIcon(task.priority) }}</span>
                    <span class="card-type" :class="'type-' + task.task_type">{{ typeIcon(task.task_type) }}</span>
                  </div>
                  <div class="card-assignee" v-if="task.assignee" :style="{ background: task.assignee.avatar_color || '#909399' }" :title="task.assignee.display_name || task.assignee.username">
                    {{ (task.assignee.display_name || task.assignee.username).charAt(0).toUpperCase() }}
                  </div>
                </div>
              </div>
            </template>
          </Draggable>

          <div v-if="col.tasks.length === 0" class="column-empty">暂无任务</div>
        </div>
      </div>
    </div>

    <!-- Create Task Dialog -->
    <el-dialog v-model="showCreate" title="创建任务" width="560px" :close-on-click-modal="false">
      <el-form :model="createForm" label-position="top" label-width="80px">
        <el-form-item label="标题" required>
          <el-input v-model="createForm.title" placeholder="输入任务标题" maxlength="200" />
        </el-form-item>
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="类型">
              <el-select v-model="createForm.task_type" style="width: 100%">
                <el-option label="📋 任务" value="task" />
                <el-option label="🐛 Bug" value="bug" />
                <el-option label="📖 故事" value="story" />
                <el-option label="🎯 史诗" value="epic" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="优先级">
              <el-select v-model="createForm.priority" style="width: 100%">
                <el-option label="⬇ 最低" value="lowest" />
                <el-option label="↓ 低" value="low" />
                <el-option label="▬ 中" value="medium" />
                <el-option label="↑ 高" value="high" />
                <el-option label="⬆ 最高" value="highest" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="经办人">
              <el-select v-model="createForm.assignee_id" clearable placeholder="未分配" style="width: 100%">
                <el-option v-for="u in users" :key="u.id" :label="u.display_name || u.username" :value="u.id" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="截止日期">
              <el-date-picker v-model="createForm.due_date" type="date" placeholder="选择日期" style="width: 100%" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="描述">
          <el-input type="textarea" v-model="createForm.description" :rows="4" placeholder="任务描述..." />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showCreate = false">取消</el-button>
        <el-button type="primary" @click="createTask" :loading="creating" :disabled="!createForm.title">
          创建
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import api from '../api.js'
import { useProjectStore } from '../stores/project.js'
import Draggable from 'vuedraggable'

const props = defineProps({ projectId: [String, Number] })
const route = useRoute()
const router = useRouter()
const projectStore = useProjectStore()

const project = ref(null)
const users = ref([])
const searchKeyword = ref('')
const filterUserId = ref(null)
const showCreate = ref(false)
const creating = ref(false)

const COLUMN_DEFS = [
  { key: 'todo', label: '待办', color: '#B6C2CF' },
  { key: 'in_progress', label: '进行中', color: '#579DFF' },
  { key: 'in_review', label: '审核中', color: '#E2B203' },
  { key: 'done', label: '已完成', color: '#4BCE97' },
  { key: 'cancelled', label: '已取消', color: '#F87168' },
]

const columns = ref(COLUMN_DEFS.map(c => ({ ...c, tasks: [] })))

const createForm = reactive({
  title: '', description: '', task_type: 'task',
  priority: 'medium', assignee_id: null, due_date: null,
})

// Drag state
let draggedTask = null
let dragSourceStatus = null

onMounted(async () => {
  const pid = Number(props.projectId || route.params.projectId)
  try {
    const [pRes, uRes] = await Promise.all([
      api.get(`/projects/${pid}`),
      api.get('/users'),
    ])
    project.value = pRes.data
    projectStore.setCurrentProject(pRes.data)
    users.value = uRes.data
  } catch (e) {
    ElMessage.error('加载项目失败')
  }
  await loadBoard()
})

async function loadBoard() {
  const pid = Number(props.projectId || route.params.projectId)
  try {
    const { data } = await api.get(`/tasks/board?project_id=${pid}`)
    columns.value = COLUMN_DEFS.map(c => ({
      ...c,
      tasks: (data.columns[c.key] || []).filter(t => {
        if (filterUserId.value && t.assignee?.id !== filterUserId.value) return false
        if (searchKeyword.value) {
          const kw = searchKeyword.value.toLowerCase()
          return (t.title?.toLowerCase().includes(kw) || t.task_key?.toLowerCase().includes(kw))
        }
        return true
      }),
    }))
  } catch (e) {
    console.error(e)
  }
}

function filterCards() {
  loadBoard()
}

function toggleUserFilter(uid) {
  filterUserId.value = filterUserId.value === uid ? null : uid
  loadBoard()
}

// ─── Drag & Drop ───
function onDragStart(ev, task, sourceStatus) {
  draggedTask = task
  dragSourceStatus = sourceStatus
  ev.dataTransfer.effectAllowed = 'move'
  ev.target.classList.add('dragging')
}

function onDragOver(ev) {
  ev.currentTarget.classList.add('drag-over')
}

function onDragLeave(ev) {
  ev.currentTarget.classList.remove('drag-over')
}

async function onDragEnd(evt, targetStatus) {
  // evt contains moved element and destination list
  const moved = evt.item ? evt.item.__vue__?.element || evt.item : evt.clone || null
  // find destination column by key
  const dstCol = columns.value.find(c => c.key === targetStatus)
  if (!moved || !dstCol) return
  // update status for moved element
  moved.status = targetStatus
  try {
    await api.put(`/tasks/${moved.id}/move`, { status: targetStatus, sort_order: dstCol.tasks.findIndex(t => t.id === moved.id) })
  } catch (e) {
    ElMessage.error('移动失败')
    await loadBoard()
  }
}

// ─── Create ───
function openCreateDialog() {
  Object.assign(createForm, {
    title: '', description: '', task_type: 'task',
    priority: 'medium', assignee_id: null, due_date: null,
  })
  showCreate.value = true
}

async function createTask() {
  creating.value = true
  try {
    await api.post('/tasks', {
      ...createForm,
      project_id: Number(props.projectId || route.params.projectId),
    })
    showCreate.value = false
    ElMessage.success('任务已创建')
    await loadBoard()
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || '创建失败')
  } finally {
    creating.value = false
  }
}

function openDetail(task) {
  router.push(`/tasks/${task.id}`)
}

function priorityIcon(p) {
  return { lowest: '⬇', low: '↓', medium: '▬', high: '↑', highest: '⬆' }[p] || '▬'
}
function typeIcon(t) {
  return { task: '📋', bug: '🐛', story: '📖', epic: '🎯', subtask: '📎' }[t] || '📋'
}
</script>

<style scoped>
.board-page {
  display: flex;
  flex-direction: column;
  height: 100%;
  overflow: hidden;
}
.board-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 16px 24px;
  background: #fff;
  border-bottom: 1px solid #E6E8EB;
  flex-shrink: 0;
}
.board-header-left { display: flex; align-items: center; }
.board-header-left h2 { margin: 0; font-size: 20px; color: #172B4D; }
.board-header-right { display: flex; align-items: center; gap: 12px; }

.user-filter { display: flex; align-items: center; gap: 4px; }
.user-chip {
  cursor: pointer;
  border-radius: 50%;
  border: 2px solid transparent;
  transition: border-color 0.2s;
}
.user-chip.active { border-color: #579DFF; }
.chip-avatar {
  width: 28px; height: 28px; border-radius: 50%;
  display: flex; align-items: center; justify-content: center;
  color: #fff; font-size: 12px; font-weight: 600;
}
.clear-filter {
  width: 24px; height: 24px; display: flex; align-items: center; justify-content: center;
  cursor: pointer; color: #6B778C; font-size: 12px; border-radius: 50%;
  background: #F0F1F3;
}
.clear-filter:hover { background: #DFE1E6; }

/* Board columns - horizontal scroll */
.board-columns {
  display: flex;
  gap: 12px;
  padding: 16px 24px;
  flex: 1;
  overflow-x: auto;
  overflow-y: hidden;
}
.board-column {
  min-width: 280px;
  max-width: 320px;
  flex: 1;
  display: flex;
  flex-direction: column;
  background: #F1F2F4;
  border-radius: 12px;
  max-height: calc(100vh - 140px);
}
.column-header {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 12px 16px 8px;
  font-size: 12px;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.5px;
  color: #44546F;
}
.column-dot { width: 8px; height: 8px; border-radius: 50%; flex-shrink: 0; }
.column-title { flex: 1; }
.column-count {
  background: #DFE1E6;
  color: #44546F;
  padding: 0 8px;
  border-radius: 10px;
  font-size: 11px;
  min-width: 20px;
  text-align: center;
}

.column-body {
  flex: 1;
  padding: 4px 8px 12px;
  overflow-y: auto;
  min-height: 60px;
  transition: background 0.2s;
}
.column-body.drag-over {
  background: rgba(87,157,255,0.08);
  border-radius: 0 0 12px 12px;
}

.task-card {
  background: #fff;
  border-radius: 8px;
  padding: 12px;
  margin-bottom: 8px;
  cursor: pointer;
  box-shadow: 0 1px 2px rgba(0,0,0,0.06);
  transition: box-shadow 0.15s, transform 0.15s;
  user-select: none;
}
.task-card:hover {
  box-shadow: 0 4px 8px rgba(0,0,0,0.1);
}
.task-card.dragging {
  opacity: 0.5;
  transform: rotate(2deg);
}

.card-labels { display: flex; gap: 4px; flex-wrap: wrap; margin-bottom: 6px; }
.card-label {
  padding: 2px 8px;
  border-radius: 3px;
  font-size: 11px;
  color: #fff;
  font-weight: 600;
}

.card-title {
  font-size: 14px;
  color: #172B4D;
  line-height: 1.4;
  margin-bottom: 10px;
  word-break: break-word;
}

.card-bottom {
  display: flex;
  align-items: center;
  justify-content: space-between;
}
.card-meta {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
}
.card-key { color: #6B778C; font-weight: 500; }
.card-priority { font-size: 14px; }
.priority-highest, .priority-high { color: #F87168; }
.priority-medium { color: #E2B203; }
.priority-low, .priority-lowest { color: #579DFF; }
.card-type { font-size: 13px; }

.card-assignee {
  width: 24px; height: 24px; border-radius: 50%;
  display: flex; align-items: center; justify-content: center;
  color: #fff; font-size: 11px; font-weight: 600;
  flex-shrink: 0;
}

.column-empty {
  text-align: center;
  color: #B6C2CF;
  font-size: 13px;
  padding: 20px 0;
}
</style>
