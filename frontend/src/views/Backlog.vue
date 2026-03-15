<template>
  <div class="backlog-page">
    <div class="page-header">
      <h2>{{ project?.name ? project.name + ' - 待办列表' : '待办列表' }}</h2>
      <div class="header-actions">
        <el-select v-model="sprintFilter" placeholder="Backlog" size="small" style="width: 180px" @change="loadTasks">
          <el-option label="Backlog（未分配 Sprint）" :value="0" />
          <el-option v-for="s in sprints" :key="s.id" :label="`${s.name}（${sprintStatusLabel(s.status)}）`" :value="s.id" />
        </el-select>
        <el-input
          v-model="keyword"
          placeholder="搜索任务..."
          prefix-icon="Search"
          clearable
          size="small"
          style="width: 200px"
          @clear="loadTasks"
          @keyup.enter="loadTasks"
        />
        <el-select v-model="statusFilter" clearable placeholder="状态" size="small" @change="loadTasks" style="width: 120px">
          <el-option label="待办" value="todo" />
          <el-option label="进行中" value="in_progress" />
          <el-option label="审核中" value="in_review" />
          <el-option label="已完成" value="done" />
          <el-option label="已取消" value="cancelled" />
        </el-select>
        <el-button type="primary" size="small" @click="showCreate = true">
          <el-icon><Plus /></el-icon> 创建任务
        </el-button>
        <el-button size="small" @click="$router.push(`/projects/${pid()}/roadmap`)">路线图</el-button>
      </div>
    </div>

    <div class="sprint-panel">
      <div class="sprint-title">Sprint 管理</div>
      <div class="sprint-actions">
        <el-select v-model="selectedSprintId" placeholder="选择 Sprint" clearable size="small" style="width: 220px">
          <el-option v-for="s in sprints" :key="s.id" :label="s.name" :value="s.id" />
        </el-select>
        <el-button size="small" @click="showSprintCreate = true">新建 Sprint</el-button>
        <el-button size="small" type="primary" :disabled="!selectedSprintId" @click="startSprint">启动 Sprint</el-button>
        <el-button size="small" type="success" :disabled="!selectedSprintId" @click="completeSprint">完成 Sprint</el-button>
      </div>
    </div>

    <!-- Task List -->
    <div class="task-list">
      <div class="list-header">
        <span class="col-key">编号</span>
        <span class="col-type">类型</span>
        <span class="col-title">标题</span>
        <span class="col-status">状态</span>
        <span class="col-priority">优先级</span>
        <span class="col-assignee">经办人</span>
        <span class="col-date">创建日期</span>
      </div>
      <div
        v-for="task in tasks"
        :key="task.id"
        class="list-row"
        @click="openTask(task.id)"
      >
        <span class="col-key">{{ task.task_key || '-' }}</span>
        <span class="col-type">{{ typeIcon(task.task_type) }}</span>
        <span class="col-title">
          <span :style="{ paddingLeft: ((task.level || 1) - 1) * 18 + 'px' }" class="task-title-wrap">
            <el-tag v-if="task.task_type === 'subtask'" size="small" type="warning">子任务</el-tag>
            <span v-if="task.parent_key" class="parent-key">{{ task.parent_key }}</span>
            {{ task.title }}
          </span>
          <span v-if="task.labels?.length" class="row-labels">
            <span v-for="lb in task.labels" :key="lb.id" class="row-label" :style="{ background: lb.color }"></span>
          </span>
        </span>
        <span class="col-status">
          <span class="status-badge" :class="'status-' + task.status">
            {{ statusLabel(task.status) }}
          </span>
        </span>
        <span class="col-priority">
          <span class="priority-badge" :class="'priority-' + task.priority">
            {{ priorityLabel(task.priority) }}
          </span>
        </span>
        <span class="col-assignee">
          <div v-if="task.assignee" class="assignee-chip">
            <div class="mini-avatar" :style="{ background: task.assignee.avatar_color || '#909399' }">
              {{ (task.assignee.display_name || task.assignee.username).charAt(0).toUpperCase() }}
            </div>
            <span>{{ task.assignee.display_name || task.assignee.username }}</span>
          </div>
          <span v-else class="unassigned">未分配</span>
        </span>
        <span class="col-date">{{ formatDate(task.created_at) }}</span>
      </div>

      <div v-if="tasks.length === 0" class="empty-state">
        <el-icon :size="40" color="#DFE1E6"><List /></el-icon>
        <p>暂无任务</p>
      </div>
    </div>

    <!-- Create Task Dialog -->
    <el-dialog v-model="showCreate" title="创建任务" width="560px" :close-on-click-modal="false">
      <el-form :model="form" label-position="top">
        <el-form-item label="标题" required>
          <el-input v-model="form.title" placeholder="输入任务标题" />
        </el-form-item>
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="类型">
              <el-select v-model="form.task_type" style="width: 100%">
                <el-option label="📋 任务" value="task" />
                <el-option label="🐛 Bug" value="bug" />
                <el-option label="📖 故事" value="story" />
                <el-option label="🎯 史诗" value="epic" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="优先级">
              <el-select v-model="form.priority" style="width: 100%">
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
              <el-select v-model="form.assignee_id" clearable placeholder="未分配" style="width: 100%">
                <el-option v-for="u in users" :key="u.id" :label="u.display_name || u.username" :value="u.id" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="所属 Sprint">
              <el-select v-model="form.sprint_id" clearable placeholder="Backlog" style="width: 100%">
                <el-option v-for="s in sprints" :key="s.id" :label="s.name" :value="s.id" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="截止日期">
              <el-date-picker v-model="form.due_date" type="date" placeholder="选择日期" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="故事点">
              <el-input-number v-model="form.story_points" :min="1" :max="100" style="width: 100%" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="描述">
          <el-input type="textarea" v-model="form.description" :rows="4" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showCreate = false">取消</el-button>
        <el-button type="primary" @click="createTask" :loading="creating" :disabled="!form.title">创建</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="showSprintCreate" title="新建 Sprint" width="500px" :close-on-click-modal="false">
      <el-form :model="sprintForm" label-position="top">
        <el-form-item label="Sprint 名称" required>
          <el-input v-model="sprintForm.name" maxlength="100" placeholder="例如：Sprint 2026-03 #1" />
        </el-form-item>
        <el-form-item label="目标">
          <el-input v-model="sprintForm.goal" type="textarea" :rows="3" placeholder="本次迭代目标" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showSprintCreate = false">取消</el-button>
        <el-button type="primary" :loading="creatingSprint" :disabled="!sprintForm.name" @click="createSprint">创建 Sprint</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import api from '../api.js'
import { useProjectStore } from '../stores/project.js'

const props = defineProps({ projectId: [String, Number] })
const route = useRoute()
const router = useRouter()
const projectStore = useProjectStore()

const project = ref(null)
const tasks = ref([])
const users = ref([])
const sprints = ref([])
const keyword = ref('')
const statusFilter = ref(null)
const sprintFilter = ref(0)
const selectedSprintId = ref(null)
const showCreate = ref(false)
const creating = ref(false)
const showSprintCreate = ref(false)
const creatingSprint = ref(false)
const form = reactive({
  title: '', description: '', task_type: 'task',
  priority: 'medium', assignee_id: null, due_date: null, sprint_id: null, story_points: null,
})
const sprintForm = reactive({ name: '', goal: '' })

const pid = () => Number(props.projectId || route.params.projectId)

onMounted(async () => {
  const [pRes, uRes, sRes] = await Promise.all([
    api.get(`/projects/${pid()}`),
    api.get('/users'),
    api.get('/sprints', { params: { project_id: pid() } }),
  ])
  project.value = pRes.data
  projectStore.setCurrentProject(pRes.data)
  users.value = uRes.data
  sprints.value = sRes.data
  selectedSprintId.value = sprints.value.find(s => s.status === 'active')?.id || null
  await loadTasks()
})

async function loadTasks() {
  const { data } = await api.get('/tasks/tree', { params: { project_id: pid() } })

  const flattened = []
  const walk = (nodes, parentKey = null) => {
    for (const node of nodes || []) {
      const matchedSprint = sprintFilter.value === 0
        ? !node.sprint_id
        : sprintFilter.value == null
          ? true
          : node.sprint_id === sprintFilter.value
      const matchedStatus = !statusFilter.value || node.status === statusFilter.value
      const matchedKeyword = !keyword.value || [node.title, node.task_key, parentKey].filter(Boolean).some(v => String(v).toLowerCase().includes(keyword.value.toLowerCase()))

      if (matchedSprint && matchedStatus && matchedKeyword) {
        flattened.push({ ...node, parent_key: parentKey })
      }
      walk(node.children || [], node.task_key || parentKey)
    }
  }

  walk(data)
  tasks.value = flattened
}

async function createTask() {
  creating.value = true
  try {
    await api.post('/tasks', { ...form, project_id: pid() })
    showCreate.value = false
    form.title = ''
    form.description = ''
    form.task_type = 'task'
    form.priority = 'medium'
    form.assignee_id = null
    form.due_date = null
    form.story_points = null
    form.sprint_id = null
    ElMessage.success('任务已创建')
    await loadTasks()
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || '创建失败')
  } finally {
    creating.value = false
  }
}

async function createSprint() {
  creatingSprint.value = true
  try {
    await api.post('/sprints', {
      name: sprintForm.name,
      goal: sprintForm.goal,
      project_id: pid(),
    })
    sprintForm.name = ''
    sprintForm.goal = ''
    showSprintCreate.value = false
    const { data } = await api.get('/sprints', { params: { project_id: pid() } })
    sprints.value = data
    ElMessage.success('Sprint 已创建')
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || '创建 Sprint 失败')
  } finally {
    creatingSprint.value = false
  }
}

async function startSprint() {
  if (!selectedSprintId.value) return
  try {
    await api.post(`/sprints/${selectedSprintId.value}/start`)
    const { data } = await api.get('/sprints', { params: { project_id: pid() } })
    sprints.value = data
    ElMessage.success('Sprint 已启动')
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || '启动失败')
  }
}

async function completeSprint() {
  if (!selectedSprintId.value) return
  try {
    await api.post(`/sprints/${selectedSprintId.value}/complete`)
    const { data } = await api.get('/sprints', { params: { project_id: pid() } })
    sprints.value = data
    sprintFilter.value = 0
    await loadTasks()
    ElMessage.success('Sprint 已完成，未完成任务已回到 Backlog')
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || '完成失败')
  }
}

function openTask(id) {
  router.push(`/tasks/${id}`)
}

function statusLabel(s) {
  return { todo: '待办', in_progress: '进行中', in_review: '审核中', done: '已完成', cancelled: '已取消' }[s] || s
}
function priorityLabel(p) {
  return { lowest: '最低', low: '低', medium: '中', high: '高', highest: '最高' }[p] || p
}
function typeIcon(t) {
  return { task: '📋', bug: '🐛', story: '📖', epic: '🎯', subtask: '📎' }[t] || '📋'
}
function sprintStatusLabel(s) {
  return { planning: '规划中', active: '进行中', completed: '已完成' }[s] || s
}
function formatDate(d) {
  return d ? new Date(d).toLocaleDateString('zh-CN') : '-'
}
</script>

<style scoped>
.backlog-page { padding: 24px; }
.page-header {
  display: flex; align-items: center; justify-content: space-between; margin-bottom: 16px;
}
.page-header h2 { margin: 0; font-size: 20px; color: #172B4D; }
.header-actions { display: flex; align-items: center; gap: 8px; }

.sprint-panel {
  background: #fff;
  border-radius: 8px;
  padding: 12px 14px;
  margin-bottom: 12px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}
.sprint-title { font-weight: 600; color: #172B4D; }
.sprint-actions { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }

.task-list {
  background: #fff;
  border-radius: 8px;
  box-shadow: 0 1px 3px rgba(0,0,0,0.06);
  overflow: hidden;
}
.list-header, .list-row {
  display: grid;
  grid-template-columns: 90px 40px 1fr 90px 76px 140px 90px;
  align-items: center;
  padding: 0 16px;
  gap: 8px;
}
.list-header {
  font-size: 11px;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.5px;
  color: #6B778C;
  background: #FAFBFC;
  height: 36px;
  border-bottom: 1px solid #F0F1F3;
}
.list-row {
  height: 44px;
  font-size: 13px;
  color: #172B4D;
  border-bottom: 1px solid #F7F8F9;
  cursor: pointer;
  transition: background 0.15s;
}
.list-row:hover { background: #F7F8F9; }
.list-row:last-child { border-bottom: none; }

.col-key { color: #579DFF; font-weight: 500; font-size: 12px; }
.col-type { font-size: 15px; }
.col-title {
  font-weight: 500; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
  display: flex; align-items: center; gap: 6px;
}
.task-title-wrap { display:flex; align-items:center; gap:6px; min-width:0 }
.parent-key { color:#6B778C; font-size:12px }
.row-labels { display: flex; gap: 3px; }
.row-label { width: 8px; height: 8px; border-radius: 2px; display: inline-block; }

.status-badge {
  font-size: 11px; font-weight: 600; padding: 2px 8px; border-radius: 3px; white-space: nowrap;
}
.status-todo { background: #DFE1E6; color: #44546F; }
.status-in_progress { background: rgba(87,157,255,0.15); color: #0055CC; }
.status-in_review { background: rgba(226,178,3,0.15); color: #7F5F01; }
.status-done { background: rgba(75,206,151,0.15); color: #216E4E; }
.status-cancelled { background: rgba(248,113,104,0.15); color: #AE2A19; }

.priority-badge { font-size: 11px; font-weight: 600; }
.priority-highest, .priority-high { color: #F87168; }
.priority-medium { color: #E2B203; }
.priority-low, .priority-lowest { color: #579DFF; }

.assignee-chip { display: flex; align-items: center; gap: 6px; }
.mini-avatar {
  width: 20px; height: 20px; border-radius: 50%;
  display: flex; align-items: center; justify-content: center;
  color: #fff; font-size: 10px; font-weight: 600; flex-shrink: 0;
}
.unassigned { color: #B6C2CF; font-size: 12px; }

.empty-state { text-align: center; padding: 60px; color: #B6C2CF; }
.empty-state p { margin: 12px 0 0; font-size: 14px; }
</style>
