<template>
  <div class="roadmap-page">
    <div class="page-header">
      <h2>{{ project?.name ? `${project.name} - 路线图` : '路线图' }}</h2>
      <el-button size="small" @click="$router.push(`/projects/${pid()}/backlog`)">返回 Backlog</el-button>
    </div>

    <div class="summary-grid">
      <el-card>
        <div class="sum-title">Sprint 总数</div>
        <div class="sum-value">{{ sprints.length }}</div>
      </el-card>
      <el-card>
        <div class="sum-title">进行中</div>
        <div class="sum-value">{{ sprints.filter(s => s.status === 'active').length }}</div>
      </el-card>
      <el-card>
        <div class="sum-title">已完成</div>
        <div class="sum-value">{{ sprints.filter(s => s.status === 'completed').length }}</div>
      </el-card>
    </div>

    <el-timeline v-if="sprints.length" style="margin-top: 20px">
      <el-timeline-item
        v-for="s in sprints"
        :key="s.id"
        :timestamp="dateRange(s)"
        :type="timelineType(s.status)"
      >
        <el-card>
          <div class="row-head">
            <div>
              <strong>{{ s.name }}</strong>
              <el-tag size="small" style="margin-left: 8px">{{ sprintStatusLabel(s.status) }}</el-tag>
            </div>
            <el-button text size="small" @click="openBurndown(s)">燃尽数据</el-button>
          </div>
          <div class="goal">目标：{{ s.goal || '暂无' }}</div>
          <div class="meta">任务数：{{ s.task_count }}</div>
          <div v-if="burndown[s.id]" class="burndown">
            完成 {{ burndown[s.id].done_tasks }}/{{ burndown[s.id].total_tasks }} ·
            剩余故事点 {{ burndown[s.id].remaining_points }}
          </div>
        </el-card>
      </el-timeline-item>
    </el-timeline>

    <el-empty v-else description="暂无 Sprint，先去 Backlog 创建一个" />
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import api from '../api.js'
import { useProjectStore } from '../stores/project.js'

const props = defineProps({ projectId: [String, Number] })
const route = useRoute()
const projectStore = useProjectStore()

const project = ref(null)
const sprints = ref([])
const burndown = ref({})

const pid = () => Number(props.projectId || route.params.projectId)

onMounted(async () => {
  await load()
})

async function load() {
  try {
    const [pRes, sRes] = await Promise.all([
      api.get(`/projects/${pid()}`),
      api.get('/sprints', { params: { project_id: pid() } }),
    ])
    project.value = pRes.data
    projectStore.setCurrentProject(pRes.data)
    sprints.value = sRes.data
  } catch (e) {
    ElMessage.error('加载路线图失败')
  }
}

async function openBurndown(s) {
  if (burndown.value[s.id]) return
  try {
    const { data } = await api.get(`/sprints/${s.id}/burndown`)
    burndown.value = { ...burndown.value, [s.id]: data }
  } catch (e) {
    ElMessage.error('加载燃尽数据失败')
  }
}

function sprintStatusLabel(s) {
  return { planning: '规划中', active: '进行中', completed: '已完成' }[s] || s
}

function dateRange(s) {
  const f = d => d ? new Date(d).toLocaleDateString('zh-CN') : '-'
  return `${f(s.start_date)} ~ ${f(s.end_date)}`
}

function timelineType(s) {
  return s === 'completed' ? 'success' : s === 'active' ? 'primary' : 'info'
}
</script>

<style scoped>
.roadmap-page { padding: 24px; }
.page-header { display:flex; justify-content:space-between; align-items:center; }
.summary-grid {
  margin-top: 16px;
  display:grid;
  grid-template-columns: repeat(3, minmax(0,1fr));
  gap: 12px;
}
.sum-title { color: #909399; font-size: 13px; }
.sum-value { font-size: 26px; font-weight: 700; margin-top: 8px; }
.row-head { display:flex; justify-content:space-between; align-items:center; }
.goal { margin-top: 8px; color: #606266; }
.meta { margin-top: 4px; color: #909399; }
.burndown { margin-top: 8px; font-weight: 600; }
</style>
