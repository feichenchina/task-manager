<template>
  <el-container style="height: 100vh">
    <!-- Jira-style Sidebar -->
    <el-aside :width="isCollapse ? '64px' : '240px'" class="sidebar">
      <div class="sidebar-inner">
        <!-- Logo -->
        <div class="logo" @click="$router.push('/dashboard')">
          <el-icon :size="24"><Promotion /></el-icon>
          <span v-show="!isCollapse" class="logo-text">TaskFlow</span>
        </div>

        <!-- Main Nav -->
        <el-menu
          :default-active="activeMenu"
          router
          :collapse="isCollapse"
          background-color="transparent"
          text-color="#B6C2CF"
          active-text-color="#579DFF"
          :collapse-transition="false"
          class="sidebar-menu"
        >
          <el-menu-item index="/dashboard">
            <el-icon><DataAnalysis /></el-icon>
            <template #title>仪表盘</template>
          </el-menu-item>
          <el-menu-item index="/projects">
            <el-icon><Folder /></el-icon>
            <template #title>项目</template>
          </el-menu-item>
          <el-menu-item index="/my-work">
            <el-icon><Document /></el-icon>
            <template #title>我的工作</template>
          </el-menu-item>
        </el-menu>

        <!-- Current Project Nav -->
        <div v-if="projectStore.currentProject && !isCollapse" class="project-nav">
          <div class="project-nav-header">
            <div class="project-avatar" :style="{ background: '#579DFF' }">
              {{ projectStore.currentProject.key.charAt(0) }}
            </div>
            <div class="project-info">
              <div class="project-name">{{ projectStore.currentProject.name }}</div>
              <div class="project-key">{{ projectStore.currentProject.key }}</div>
            </div>
          </div>
          <el-menu
            :default-active="activeMenu"
            router
            background-color="transparent"
            text-color="#B6C2CF"
            active-text-color="#579DFF"
            class="sidebar-menu project-sub"
          >
            <el-menu-item :index="`/projects/${projectStore.currentProject.id}/board`">
              <el-icon><Grid /></el-icon>
              <template #title>看板</template>
            </el-menu-item>
            <el-menu-item :index="`/projects/${projectStore.currentProject.id}/backlog`">
              <el-icon><List /></el-icon>
              <template #title>待办列表</template>
            </el-menu-item>
            <el-menu-item :index="`/projects/${projectStore.currentProject.id}/roadmap`">
              <el-icon><DataAnalysis /></el-icon>
              <template #title>路线图</template>
            </el-menu-item>
          </el-menu>
        </div>

        <!-- Bottom Nav -->
        <div class="sidebar-bottom">
          <el-menu
            :default-active="activeMenu"
            router
            :collapse="isCollapse"
            background-color="transparent"
            text-color="#B6C2CF"
            active-text-color="#579DFF"
            :collapse-transition="false"
            class="sidebar-menu"
          >
            <el-menu-item index="/users" v-if="auth.isAdmin">
              <el-icon><UserFilled /></el-icon>
              <template #title>成员管理</template>
            </el-menu-item>
            <el-menu-item index="/logs">
              <el-icon><Document /></el-icon>
              <template #title>操作日志</template>
            </el-menu-item>
          </el-menu>
        </div>
      </div>
    </el-aside>

    <el-container>
      <!-- Top Bar -->
      <el-header class="topbar">
        <div class="topbar-left">
          <el-button :icon="isCollapse ? 'Expand' : 'Fold'" text @click="isCollapse = !isCollapse" />
          <el-breadcrumb separator="/" style="margin-left: 12px">
            <el-breadcrumb-item :to="{ path: '/dashboard' }">首页</el-breadcrumb-item>
            <el-breadcrumb-item v-if="projectStore.currentProject">
              {{ projectStore.currentProject.name }}
            </el-breadcrumb-item>
          </el-breadcrumb>
        </div>
        <div class="topbar-right">
          <div class="user-avatar" :style="{ background: auth.user?.avatar_color || '#409eff' }">
            {{ (auth.user?.display_name || auth.user?.username || '?').charAt(0).toUpperCase() }}
          </div>
          <span class="user-name">{{ auth.user?.display_name || auth.user?.username }}</span>
          <el-tag size="small" :type="auth.isAdmin ? 'warning' : 'info'" effect="plain" style="margin-left: 4px">
            {{ auth.isAdmin ? '管理员' : '成员' }}
          </el-tag>
          <el-button type="danger" text size="small" @click="handleLogout" style="margin-left: 8px">退出</el-button>
        </div>
      </el-header>

      <!-- Content -->
      <el-main class="main-content">
        <router-view />
      </el-main>
    </el-container>
  </el-container>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAuthStore } from '../stores/auth.js'
import { useProjectStore } from '../stores/project.js'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const projectStore = useProjectStore()
const isCollapse = ref(false)

const activeMenu = computed(() => route.path)

onMounted(async () => {
  if (auth.isLoggedIn && !auth.user) {
    await auth.fetchUser()
  }
  await projectStore.fetchProjects()
})

function handleLogout() {
  auth.logout()
  router.push('/login')
}
</script>

<style scoped>
.sidebar {
  background: #1D2125;
  transition: width 0.2s;
  overflow: hidden;
  border-right: 1px solid #2C333A;
}
.sidebar-inner {
  display: flex;
  flex-direction: column;
  height: 100%;
}
.logo {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 16px 20px;
  cursor: pointer;
  color: #fff;
}
.logo-text {
  font-size: 18px;
  font-weight: 700;
  letter-spacing: 0.5px;
}
.sidebar-menu {
  border: none !important;
}
.sidebar-menu .el-menu-item {
  height: 36px;
  line-height: 36px;
  margin: 2px 8px;
  border-radius: 6px;
  font-size: 14px;
}
.sidebar-menu .el-menu-item:hover {
  background: rgba(255,255,255,0.08) !important;
}
.sidebar-menu .el-menu-item.is-active {
  background: rgba(87,157,255,0.16) !important;
}

.project-nav {
  margin-top: 12px;
  padding-top: 12px;
  border-top: 1px solid #2C333A;
}
.project-nav-header {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 4px 20px 8px;
}
.project-avatar {
  width: 28px;
  height: 28px;
  border-radius: 4px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff;
  font-weight: 700;
  font-size: 13px;
  flex-shrink: 0;
}
.project-info {
  overflow: hidden;
}
.project-name {
  font-size: 13px;
  font-weight: 600;
  color: #C7D1DB;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.project-key {
  font-size: 11px;
  color: #8C9BAB;
}
.project-sub .el-menu-item {
  padding-left: 48px !important;
}

.sidebar-bottom {
  margin-top: auto;
  border-top: 1px solid #2C333A;
  padding-top: 4px;
}

.topbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  border-bottom: 1px solid #e6e8eb;
  background: #fff;
  height: 48px;
  padding: 0 16px;
}
.topbar-left {
  display: flex;
  align-items: center;
}
.topbar-right {
  display: flex;
  align-items: center;
  gap: 8px;
}
.user-avatar {
  width: 28px;
  height: 28px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff;
  font-weight: 600;
  font-size: 13px;
}
.user-name {
  font-size: 14px;
  color: #333;
}

.main-content {
  background: #F7F8F9;
  padding: 0;
  overflow-y: auto;
}
</style>
