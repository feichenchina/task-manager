<template>
  <div class="task-detail-page">
    <el-card shadow="hover">
      <div class="detail-header">
        <div>
          <div v-if="parentTask" class="parent-link-row">
            <span class="parent-label">父任务</span>
            <el-button link type="primary" @click="openTask(parentTask.id)">
              {{ parentTask.task_key || ('#' + parentTask.id) }} · {{ parentTask.title }}
            </el-button>
          </div>
          <div class="key">{{ task.task_key || ('#' + task.id) }}</div>
          <h2 class="title">{{ task.title }}</h2>
          <div class="meta">状态: <el-tag>{{ statusLabel(task.status) }}</el-tag>
            · 优先级: <el-tag>{{ priorityLabel(task.priority) }}</el-tag>
            <span v-if="task.task_type === 'subtask'"> · 类型: <el-tag type="warning">子任务</el-tag></span>
          </div>
        </div>
        <div class="actions">
          <el-button size="small" type="primary" @click="saveFields" :loading="saving">保存字段</el-button>
          <el-button size="small" @click="openEdit">编辑</el-button>
          <el-button size="small" type="danger" @click="remove">删除</el-button>
        </div>
      </div>

      <div class="detail-body">
        <div class="left">
          <div class="section">
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px">
              <h3 style="margin:0">子任务</h3>
              <el-button size="small" type="primary" @click="showSubtaskDialog = true">新增子任务</el-button>
            </div>
            <div v-if="subtasks.length" class="relation-list">
              <div v-for="st in subtasks" :key="st.id" class="relation-row">
                <div class="relation-main">
                  <el-tag size="small" type="warning">子任务</el-tag>
                  <el-button link type="primary" @click="openTask(st.id)">
                    {{ st.task_key || ('#' + st.id) }}
                  </el-button>
                  <span>{{ st.title }}</span>
                </div>
                <div style="display:flex; gap:8px; align-items:center">
                  <el-tag size="small">{{ statusLabel(st.status) }}</el-tag>
                  <el-button text size="small" @click="openTask(st.id)">查看详情</el-button>
                </div>
              </div>
            </div>
            <div v-else style="color:#999">暂无子任务</div>
          </div>

          <div class="section">
            <h3>描述</h3>
            <div class="desc">{{ task.description || '暂无描述' }}</div>
          </div>

          <div class="section">
            <h3>评论</h3>
            <div v-for="c in comments" :key="c.id" class="comment">
              <div class="c-meta">{{ c.user?.display_name || c.user?.username }} · {{ formatDate(c.created_at) }}</div>
              <div class="c-body">{{ c.content }}</div>
            </div>
            <el-input v-model="newComment" type="textarea" :rows="3" placeholder="添加评论"></el-input>
            <div style="margin-top:8px">
              <el-button type="primary" size="small" @click="addComment" :loading="posting">发表评论</el-button>
            </div>
          </div>
        </div>

        <div class="right">
          <div class="section">
            <h4>字段</h4>
            <el-form label-position="top" size="small">
              <el-form-item label="状态">
                <el-select v-model="editForm.status" style="width: 100%">
                  <el-option label="待办" value="todo" />
                  <el-option label="进行中" value="in_progress" />
                  <el-option label="审核中" value="in_review" />
                  <el-option label="已完成" value="done" />
                  <el-option label="已取消" value="cancelled" />
                </el-select>
              </el-form-item>
              <el-form-item label="优先级">
                <el-select v-model="editForm.priority" style="width: 100%">
                  <el-option label="最低" value="lowest" />
                  <el-option label="低" value="low" />
                  <el-option label="中" value="medium" />
                  <el-option label="高" value="high" />
                  <el-option label="最高" value="highest" />
                </el-select>
              </el-form-item>
              <el-form-item label="经办人">
                <el-select v-model="editForm.assignee_id" clearable placeholder="未分配" style="width: 100%">
                  <el-option v-for="u in users" :key="u.id" :label="u.display_name || u.username" :value="u.id" />
                </el-select>
              </el-form-item>
              <el-form-item label="Sprint">
                <el-select v-model="editForm.sprint_id" clearable placeholder="Backlog" style="width: 100%">
                  <el-option v-for="s in sprints" :key="s.id" :label="s.name" :value="s.id" />
                </el-select>
              </el-form-item>
              <el-form-item label="故事点">
                <el-input-number v-model="editForm.story_points" :min="1" :max="100" style="width: 100%" />
              </el-form-item>
              <el-form-item label="截止日期">
                <el-date-picker v-model="editForm.due_date" type="date" placeholder="选择日期" style="width: 100%" />
              </el-form-item>
            </el-form>
          </div>

          <div class="section">
            <h4>附件</h4>
            <div v-for="f in files" :key="f.id" class="file-row">
              <el-icon><Document /></el-icon>
              <a :href="`/api/tasks/${task.id}/files/${f.id}/download`" target="_blank">{{ f.filename }}</a>
            </div>
          </div>

          <div class="section">
            <h4>分享链接</h4>
            <div style="display:flex; gap:8px; margin-bottom:8px">
              <el-button size="small" type="primary" @click="createShareLink">生成链接</el-button>
              <el-button size="small" @click="disableShareLink">关闭链接</el-button>
            </div>
            <div v-if="shareUrl" style="display:flex; gap:8px">
              <el-input :model-value="shareUrl" readonly />
              <el-button size="small" @click="copyShareUrl">复制</el-button>
            </div>
            <div v-else style="color:#999">尚未生成分享链接</div>
          </div>

          <div class="section">
            <h4>思源笔记</h4>
            <el-input v-model="siyuanUrl" placeholder="例如：http://127.0.0.1:6806/..." style="margin-bottom:8px" />
            <div style="display:flex; gap:8px; margin-bottom:8px">
              <el-button size="small" type="primary" @click="linkSiYuan">保存关联</el-button>
            </div>
            <el-input v-model="siyuanContent" type="textarea" :rows="3" placeholder="输入要同步到思源的记录内容" />
            <div style="margin-top:8px">
              <el-button size="small" type="success" @click="syncSiYuan">同步记录</el-button>
            </div>
          </div>
        </div>
      </div>
    </el-card>

    <el-dialog v-model="showSubtaskDialog" title="新增子任务" width="480px" destroy-on-close>
      <el-form :model="subtaskForm" label-width="90px">
        <el-form-item label="标题" required>
          <el-input v-model="subtaskForm.title" placeholder="请输入子任务标题" />
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="subtaskForm.description" type="textarea" :rows="3" />
        </el-form-item>
        <el-form-item label="优先级">
          <el-select v-model="subtaskForm.priority" style="width:100%">
            <el-option label="低" value="low" />
            <el-option label="中" value="medium" />
            <el-option label="高" value="high" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showSubtaskDialog = false">取消</el-button>
        <el-button type="primary" :loading="creatingSubtask" @click="createSubtask">创建</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import api from '../api.js'
import { ElMessage } from 'element-plus'

const route = useRoute()
const router = useRouter()
const task = ref({})
const parentTask = ref(null)
const comments = ref([])
const files = ref([])
const users = ref([])
const sprints = ref([])
const newComment = ref('')
const posting = ref(false)
const saving = ref(false)
const creatingSubtask = ref(false)
const showSubtaskDialog = ref(false)
const subtasks = ref([])
const shareUrl = ref('')
const siyuanUrl = ref('')
const siyuanContent = ref('')
const editForm = ref({
  status: 'todo',
  priority: 'medium',
  assignee_id: null,
  sprint_id: null,
  story_points: null,
  due_date: null,
})

const taskId = computed(() => Number(route.params.taskId))
const subtaskForm = ref({
  title: '',
  description: '',
  priority: 'medium',
})

watch(taskId, () => {
  load()
}, { immediate: true })

async function load() {
  try {
    const [{ data: t }, { data: cs }, { data: fs }, { data: sts }] = await Promise.all([
      api.get(`/tasks/${taskId.value}`),
      api.get(`/tasks/${taskId.value}/comments`),
      api.get(`/tasks/${taskId.value}/files`),
      api.get(`/tasks/${taskId.value}/subtasks`),
    ])
    task.value = t
    comments.value = cs
    files.value = fs
    subtasks.value = sts
    parentTask.value = null
    siyuanUrl.value = t.siyuan_url || ''
    shareUrl.value = t.share_enabled && t.share_token
      ? `${window.location.origin}/api/tasks/share/${t.share_token}`
      : ''
    if (t.parent_id) {
      const { data } = await api.get(`/tasks/${t.parent_id}`)
      parentTask.value = data
    }
    if (t.project_id) {
      const [uRes, sRes] = await Promise.all([
        api.get('/users'),
        api.get('/sprints', { params: { project_id: t.project_id } }),
      ])
      users.value = uRes.data
      sprints.value = sRes.data
    }
    editForm.value = {
      status: t.status,
      priority: t.priority,
      assignee_id: t.assignee_id,
      sprint_id: t.sprint_id,
      story_points: t.story_points,
      due_date: t.due_date,
    }
  } catch (e) {
    ElMessage.error('加载失败')
  }
}

async function createSubtask() {
  if (!subtaskForm.value.title.trim()) {
    ElMessage.warning('请输入子任务标题')
    return
  }
  creatingSubtask.value = true
  try {
    await api.post(`/tasks/${taskId.value}/subtasks`, {
      ...subtaskForm.value,
      project_id: task.value.project_id,
      sprint_id: task.value.sprint_id,
    })
    ElMessage.success('子任务已创建')
    showSubtaskDialog.value = false
    subtaskForm.value = { title: '', description: '', priority: 'medium' }
    await load()
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || '创建子任务失败')
  } finally {
    creatingSubtask.value = false
  }
}

async function createShareLink() {
  try {
    const { data } = await api.post(`/tasks/${taskId.value}/share`, { expires_in_hours: 168 })
    shareUrl.value = data.share_url
    ElMessage.success('分享链接已生成')
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || '生成失败')
  }
}

async function disableShareLink() {
  try {
    await api.delete(`/tasks/${taskId.value}/share`)
    shareUrl.value = ''
    ElMessage.success('分享链接已关闭')
    await load()
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || '关闭失败')
  }
}

async function copyShareUrl() {
  if (!shareUrl.value) return
  await navigator.clipboard.writeText(shareUrl.value)
  ElMessage.success('已复制')
}

async function linkSiYuan() {
  if (!siyuanUrl.value.trim()) {
    ElMessage.warning('请输入思源地址')
    return
  }
  try {
    await api.put(`/tasks/${taskId.value}/siyuan/link`, { siyuan_url: siyuanUrl.value.trim() })
    ElMessage.success('思源关联已保存')
    await load()
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || '保存失败')
  }
}

async function syncSiYuan() {
  if (!siyuanContent.value.trim()) {
    ElMessage.warning('请输入同步内容')
    return
  }
  try {
    await api.post(`/tasks/${taskId.value}/siyuan/sync`, { content: siyuanContent.value.trim() })
    ElMessage.success('已记录同步事件')
    siyuanContent.value = ''
    await load()
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || '同步失败')
  }
}

async function saveFields() {
  saving.value = true
  try {
    await api.put(`/tasks/${taskId.value}`, { ...editForm.value })
    ElMessage.success('字段已更新')
    await load()
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || '更新失败')
  } finally {
    saving.value = false
  }
}

function formatDate(d) {
  return d ? new Date(d).toLocaleString('zh-CN') : '-'
}

async function addComment() {
  if (!newComment.value.trim()) return
  posting.value = true
  try {
    await api.post(`/tasks/${taskId.value}/comments`, { content: newComment.value })
    newComment.value = ''
    await load()
  } catch (e) {
    ElMessage.error('发布失败')
  } finally { posting.value = false }
}

async function remove() {
  try {
    await api.delete(`/tasks/${taskId.value}`)
    ElMessage.success('已删除')
    const p = task.value.project_id
    if (p) {
      router.push(`/projects/${p}/backlog`)
    } else {
      router.push('/dashboard')
    }
  } catch (e) { ElMessage.error('删除失败') }
}

function openEdit() {
  const p = task.value.project_id
  if (p) {
    router.push(`/projects/${p}/backlog`)
  } else {
    router.push('/dashboard')
  }
}

function openTask(id) {
  router.push(`/tasks/${id}`)
}

function statusLabel(s) { return { todo: '待办', in_progress: '进行中', in_review: '审核中', done: '已完成', cancelled: '已取消' }[s] || s }
function priorityLabel(p) { return { lowest: '最低', low: '低', medium: '中', high: '高', highest: '最高' }[p] || p }
</script>

<style scoped>
.task-detail-page { padding: 16px }
.detail-header { display:flex; justify-content:space-between; align-items:flex-start; gap:16px }
.detail-header .title { margin: 4px 0 }
.detail-body { display:flex; gap:16px; margin-top: 12px }
.detail-body .left { flex: 1 }
.detail-body .right { width: 320px }
.section { background:#fff; padding:12px; border-radius:8px; margin-bottom:12px }
.comment { padding:8px 0; border-bottom:1px solid #f0f0f0 }
.file-row { display:flex; align-items:center; gap:8px; padding:6px 0 }
.key { color:#579DFF; font-weight:700 }
.parent-link-row { display:flex; align-items:center; gap:8px; margin-bottom:6px }
.parent-label { color:#6B778C; font-size:12px; font-weight:600 }
.relation-list { display:flex; flex-direction:column; gap:8px }
.relation-row { display:flex; justify-content:space-between; align-items:center; border-bottom:1px solid #f0f0f0; padding:8px 0 }
.relation-main { display:flex; align-items:center; gap:8px; flex-wrap:wrap }
</style>
