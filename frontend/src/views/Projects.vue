<template>
  <div class="projects-page">
    <div class="page-header">
      <h2>项目</h2>
      <el-button type="primary" @click="showCreate = true">
        <el-icon><Plus /></el-icon> 新建项目
      </el-button>
    </div>

    <div class="projects-grid">
      <div
        v-for="p in projectStore.projects"
        :key="p.id"
        class="project-card"
        @click="goToBoard(p)"
      >
        <div class="project-card-top">
          <div class="project-card-avatar" :style="{ background: colors[p.id % colors.length] }">
            {{ p.key }}
          </div>
          <el-dropdown trigger="click" @command="handleCommand($event, p)" @click.stop>
            <el-button text size="small" class="more-btn" @click.stop>
              <el-icon><MoreFilled /></el-icon>
            </el-button>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item command="board">看板</el-dropdown-item>
                <el-dropdown-item command="backlog">待办列表</el-dropdown-item>
                <el-dropdown-item command="delete" divided>
                  <span style="color: #F87168">删除项目</span>
                </el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
        <div class="project-card-name">{{ p.name }}</div>
        <div class="project-card-desc">{{ p.description || '暂无描述' }}</div>
        <div class="project-card-meta">
          <span>{{ p.key }}</span>
          <span>{{ formatDate(p.created_at) }}</span>
        </div>
      </div>

      <!-- Create card placeholder -->
      <div class="project-card create-card" @click="showCreate = true">
        <el-icon :size="32" color="#B6C2CF"><Plus /></el-icon>
        <span>新建项目</span>
      </div>
    </div>

    <!-- Create Dialog -->
    <el-dialog v-model="showCreate" title="新建项目" width="480px" :close-on-click-modal="false">
      <el-form :model="form" label-position="top">
        <el-form-item label="项目名称" required>
          <el-input v-model="form.name" placeholder="如：前端开发" maxlength="100" />
        </el-form-item>
        <el-form-item label="项目标识 (KEY)" required>
          <el-input v-model="form.key" placeholder="如：FE (大写字母开头，2-10位)" maxlength="10"
            @input="form.key = form.key.toUpperCase().replace(/[^A-Z0-9]/g, '')" />
          <div class="form-hint">任务编号将使用此标识，如 {{ form.key || 'KEY' }}-1, {{ form.key || 'KEY' }}-2</div>
        </el-form-item>
        <el-form-item label="描述">
          <el-input type="textarea" v-model="form.description" :rows="3" placeholder="项目描述（可选）" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showCreate = false">取消</el-button>
        <el-button type="primary" @click="createProject" :loading="creating"
          :disabled="!form.name || !form.key || form.key.length < 2">
          创建
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { useProjectStore } from '../stores/project.js'

const router = useRouter()
const projectStore = useProjectStore()

const showCreate = ref(false)
const creating = ref(false)
const form = ref({ name: '', key: '', description: '' })

const colors = ['#579DFF', '#4BCE97', '#E2B203', '#F87168', '#9F8FEF', '#E774BB', '#F5CD47', '#6CC3E0']

async function createProject() {
  creating.value = true
  try {
    const p = await projectStore.createProject(form.value)
    showCreate.value = false
    form.value = { name: '', key: '', description: '' }
    ElMessage.success('项目创建成功')
    goToBoard(p)
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || '创建失败')
  } finally {
    creating.value = false
  }
}

function goToBoard(p) {
  projectStore.setCurrentProject(p)
  router.push(`/projects/${p.id}/board`)
}

function handleCommand(cmd, p) {
  if (cmd === 'board') {
    goToBoard(p)
  } else if (cmd === 'backlog') {
    projectStore.setCurrentProject(p)
    router.push(`/projects/${p.id}/backlog`)
  } else if (cmd === 'delete') {
    ElMessageBox.confirm(`确定要删除项目 "${p.name}" 吗？所有任务也将被删除。`, '删除确认', {
      confirmButtonText: '删除',
      cancelButtonText: '取消',
      type: 'warning',
      confirmButtonClass: 'el-button--danger',
    }).then(async () => {
      await projectStore.deleteProject(p.id)
      ElMessage.success('已删除')
    }).catch(() => {})
  }
}

function formatDate(t) {
  return t ? new Date(t).toLocaleDateString('zh-CN') : '-'
}
</script>

<style scoped>
.projects-page { padding: 24px; }
.page-header {
  display: flex; align-items: center; justify-content: space-between;
  margin-bottom: 24px;
}
.page-header h2 { margin: 0; font-size: 22px; color: #172B4D; }

.projects-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
  gap: 16px;
}
.project-card {
  background: #fff;
  border-radius: 8px;
  padding: 20px;
  cursor: pointer;
  box-shadow: 0 1px 3px rgba(0,0,0,0.06);
  transition: box-shadow 0.2s, transform 0.2s;
}
.project-card:hover {
  box-shadow: 0 4px 12px rgba(0,0,0,0.1);
  transform: translateY(-2px);
}
.project-card-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 12px;
}
.project-card-avatar {
  padding: 6px 12px;
  border-radius: 6px;
  color: #fff;
  font-weight: 700;
  font-size: 13px;
  letter-spacing: 1px;
}
.more-btn { opacity: 0; transition: opacity 0.2s; }
.project-card:hover .more-btn { opacity: 1; }
.project-card-name {
  font-size: 16px; font-weight: 600; color: #172B4D;
  margin-bottom: 6px;
}
.project-card-desc {
  font-size: 13px; color: #6B778C;
  min-height: 36px;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}
.project-card-meta {
  margin-top: 16px;
  display: flex;
  justify-content: space-between;
  font-size: 12px;
  color: #B6C2CF;
}

.create-card {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 8px;
  border: 2px dashed #DFE1E6;
  background: transparent;
  min-height: 170px;
  color: #B6C2CF;
  font-size: 14px;
}
.create-card:hover {
  border-color: #579DFF;
  color: #579DFF;
}

.form-hint { font-size: 12px; color: #B6C2CF; margin-top: 4px; }
</style>
