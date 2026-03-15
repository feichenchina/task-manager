<template>
  <div class="dashboard">
    <div class="page-header">
      <h2>仪表盘</h2>
      <p class="subtitle">欢迎回来, {{ auth.user?.display_name || auth.user?.username }}</p>
    </div>

    <!-- Stats Cards -->
    <div class="stats-grid">
      <div class="stat-card" style="border-left: 4px solid #579DFF">
        <div class="stat-icon" style="background: rgba(87,157,255,0.12); color: #579DFF">
          <el-icon :size="20"><Folder /></el-icon>
        </div>
        <div class="stat-body">
          <div class="stat-value">{{ stats.total_projects }}</div>
          <div class="stat-label">项目</div>
        </div>
      </div>
      <div class="stat-card" style="border-left: 4px solid #E2B203">
        <div class="stat-icon" style="background: rgba(226,178,3,0.12); color: #E2B203">
          <el-icon :size="20"><List /></el-icon>
        </div>
        <div class="stat-body">
          <div class="stat-value">{{ stats.total_tasks }}</div>
          <div class="stat-label">总任务</div>
        </div>
      </div>
      <div class="stat-card" style="border-left: 4px solid #4BCE97">
        <div class="stat-icon" style="background: rgba(75,206,151,0.12); color: #4BCE97">
          <el-icon :size="20"><User /></el-icon>
        </div>
        <div class="stat-body">
          <div class="stat-value">{{ stats.my_tasks }}</div>
          <div class="stat-label">我的任务</div>
        </div>
      </div>
      <div class="stat-card" style="border-left: 4px solid #F87168">
        <div class="stat-icon" style="background: rgba(248,113,104,0.12); color: #F87168">
          <el-icon :size="20"><Warning /></el-icon>
        </div>
        <div class="stat-body">
          <div class="stat-value">{{ stats.overdue_count }}</div>
          <div class="stat-label">已逾期</div>
        </div>
      </div>
    </div>

    <!-- Status Distribution / My Projects -->
    <div class="two-col">
      <div class="card">
        <div class="card-header">任务状态分布</div>
        <div class="card-body">
          <div class="status-bars">
            <div class="bar-row" v-for="item in statusDistribution" :key="item.key">
              <span class="bar-label">{{ item.label }}</span>
              <div class="bar-track">
                <div class="bar-fill" :style="{ width: item.percent + '%', background: item.color }"></div>
              </div>
              <span class="bar-value">{{ item.count }}</span>
            </div>
          </div>
        </div>
      </div>

      <div class="card">
        <div class="card-header">
          我的项目
          <el-button type="primary" size="small" text @click="$router.push('/projects')">查看全部</el-button>
        </div>
        <div class="card-body">
          <div v-if="projects.length === 0" class="empty-hint">暂无项目，去创建一个吧！</div>
          <div
            v-for="p in projects.slice(0, 5)"
            :key="p.id"
            class="project-item"
            @click="goToBoard(p)"
          >
            <div class="project-item-avatar" :style="{ background: '#579DFF' }">
              {{ p.key.charAt(0) }}
            </div>
            <div class="project-item-info">
              <div class="project-item-name">{{ p.name }}</div>
              <div class="project-item-key">{{ p.key }}</div>
            </div>
            <el-icon class="project-item-arrow"><ArrowRight /></el-icon>
          </div>
        </div>
      </div>
    </div>

    <!-- Recent Activity -->
    <div class="card" style="margin-top: 16px">
      <div class="card-header">最近动态</div>
      <div class="card-body">
        <div v-if="stats.recent_activities?.length === 0" class="empty-hint">暂无动态</div>
        <div class="activity-list">
          <div class="activity-item" v-for="act in stats.recent_activities" :key="act.id">
            <div class="activity-avatar" :style="{ background: act.user?.avatar_color || '#909399' }">
              {{ (act.user?.display_name || act.user?.username || '?').charAt(0).toUpperCase() }}
            </div>
            <div class="activity-body">
              <span class="activity-user">{{ act.user?.display_name || act.user?.username }}</span>
              <span class="activity-action">{{ act.detail }}</span>
              <span class="activity-time">{{ formatTime(act.created_at) }}</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import api from '../api.js'
import { useAuthStore } from '../stores/auth.js'
import { useProjectStore } from '../stores/project.js'

const auth = useAuthStore()
const projectStore = useProjectStore()
const router = useRouter()

const stats = ref({
  total_projects: 0, total_tasks: 0, my_tasks: 0,
  todo_count: 0, in_progress_count: 0, in_review_count: 0,
  done_count: 0, cancelled_count: 0, total_users: 0, overdue_count: 0,
  recent_activities: [],
})
const projects = computed(() => projectStore.projects)

const statusDistribution = computed(() => {
  const total = stats.value.total_tasks || 1
  return [
    { key: 'todo', label: '待办', count: stats.value.todo_count, color: '#B6C2CF', percent: (stats.value.todo_count / total * 100) },
    { key: 'in_progress', label: '进行中', count: stats.value.in_progress_count, color: '#579DFF', percent: (stats.value.in_progress_count / total * 100) },
    { key: 'in_review', label: '审核中', count: stats.value.in_review_count, color: '#E2B203', percent: (stats.value.in_review_count / total * 100) },
    { key: 'done', label: '已完成', count: stats.value.done_count, color: '#4BCE97', percent: (stats.value.done_count / total * 100) },
    { key: 'cancelled', label: '已取消', count: stats.value.cancelled_count, color: '#F87168', percent: (stats.value.cancelled_count / total * 100) },
  ]
})

onMounted(async () => {
  const { data } = await api.get('/tasks/stats')
  stats.value = data
  await projectStore.fetchProjects()
})

function goToBoard(p) {
  projectStore.setCurrentProject(p)
  router.push(`/projects/${p.id}/board`)
}

function formatTime(t) {
  if (!t) return ''
  const d = new Date(t)
  const now = new Date()
  const diff = Math.floor((now - d) / 1000)
  if (diff < 60) return '刚刚'
  if (diff < 3600) return Math.floor(diff / 60) + ' 分钟前'
  if (diff < 86400) return Math.floor(diff / 3600) + ' 小时前'
  return d.toLocaleDateString('zh-CN')
}
</script>

<style scoped>
.dashboard { padding: 24px; }
.page-header h2 { margin: 0 0 4px; font-size: 22px; color: #172B4D; }
.subtitle { color: #6B778C; margin: 0 0 20px; font-size: 14px; }

.stats-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 16px;
  margin-bottom: 16px;
}
.stat-card {
  background: #fff;
  border-radius: 8px;
  padding: 20px;
  display: flex;
  align-items: center;
  gap: 16px;
  box-shadow: 0 1px 3px rgba(0,0,0,0.06);
}
.stat-icon {
  width: 44px; height: 44px; border-radius: 10px;
  display: flex; align-items: center; justify-content: center;
}
.stat-value { font-size: 24px; font-weight: 700; color: #172B4D; line-height: 1; }
.stat-label { font-size: 13px; color: #6B778C; margin-top: 4px; }

.two-col { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }

.card { background: #fff; border-radius: 8px; box-shadow: 0 1px 3px rgba(0,0,0,0.06); }
.card-header {
  padding: 16px 20px;
  font-weight: 600;
  font-size: 15px;
  color: #172B4D;
  border-bottom: 1px solid #F0F1F3;
  display: flex;
  align-items: center;
  justify-content: space-between;
}
.card-body { padding: 16px 20px; }

.status-bars { display: flex; flex-direction: column; gap: 14px; }
.bar-row { display: flex; align-items: center; gap: 12px; }
.bar-label { width: 55px; font-size: 13px; color: #6B778C; flex-shrink: 0; }
.bar-track { flex: 1; height: 8px; background: #F0F1F3; border-radius: 4px; overflow: hidden; }
.bar-fill { height: 100%; border-radius: 4px; transition: width 0.3s; min-width: 2px; }
.bar-value { width: 30px; text-align: right; font-size: 13px; font-weight: 600; color: #172B4D; }

.project-item {
  display: flex; align-items: center; gap: 12px;
  padding: 10px 0; cursor: pointer; border-bottom: 1px solid #F7F8F9;
}
.project-item:last-child { border-bottom: none; }
.project-item:hover { background: #F7F8F9; margin: 0 -20px; padding: 10px 20px; border-radius: 6px; }
.project-item-avatar {
  width: 32px; height: 32px; border-radius: 6px;
  display: flex; align-items: center; justify-content: center;
  color: #fff; font-weight: 700; font-size: 14px; flex-shrink: 0;
}
.project-item-info { flex: 1; }
.project-item-name { font-size: 14px; font-weight: 500; color: #172B4D; }
.project-item-key { font-size: 12px; color: #6B778C; }
.project-item-arrow { color: #B6C2CF; }

.empty-hint { text-align: center; color: #B6C2CF; padding: 24px; font-size: 14px; }

.activity-list { display: flex; flex-direction: column; gap: 12px; }
.activity-item { display: flex; align-items: flex-start; gap: 10px; }
.activity-avatar {
  width: 28px; height: 28px; border-radius: 50%; flex-shrink: 0;
  display: flex; align-items: center; justify-content: center;
  color: #fff; font-size: 12px; font-weight: 600;
}
.activity-body { font-size: 13px; color: #6B778C; line-height: 1.5; }
.activity-user { color: #172B4D; font-weight: 500; margin-right: 4px; }
.activity-time { color: #B6C2CF; margin-left: 6px; font-size: 12px; }
</style>
