<template>
  <div :style="{ marginLeft: depth * 24 + 'px' }" class="tree-node">
    <div class="tree-node-content">
      <span class="tree-toggle" @click="expanded = !expanded" v-if="node.children?.length">
        <el-icon>
          <ArrowRight v-if="!expanded" />
          <ArrowDown v-else />
        </el-icon>
      </span>
      <span v-else style="width: 20px; display: inline-block;" />

      <el-tag :type="statusType(node.status)" size="small" style="margin-right: 8px">
        {{ statusLabel(node.status) }}
      </el-tag>
      <el-tag :type="priorityType(node.priority)" size="small" effect="plain" style="margin-right: 8px">
        {{ priorityLabel(node.priority) }}
      </el-tag>

      <span class="tree-title clickable" @click="$emit('open', node.id)">{{ node.title }}</span>

      <span class="tree-meta">
        <el-tag size="small" type="info">L{{ node.level }}</el-tag>
        <span v-if="node.creator" style="color: #999; font-size: 12px; margin-left: 8px">
          {{ node.creator.username }}
        </span>
        <span v-if="node.assignee" style="font-size: 12px; margin-left: 4px; color: #409eff">
          → {{ node.assignee.username }}
        </span>
      </span>

      <span class="tree-actions">
        <el-button size="small" text type="primary" @click="$emit('add-child', node.id)"
          :disabled="node.level >= 5" title="添加子任务">
          <el-icon><Plus /></el-icon>
        </el-button>
        <el-button size="small" text type="primary" @click="$emit('edit', node)" title="编辑">
          <el-icon><Edit /></el-icon>
        </el-button>
        <el-popconfirm title="确定删除？含子任务" @confirm="$emit('delete', node.id)">
          <template #reference>
            <el-button size="small" text type="danger" title="删除">
              <el-icon><Delete /></el-icon>
            </el-button>
          </template>
        </el-popconfirm>
      </span>
    </div>

    <div v-if="expanded && node.children?.length">
      <TaskTreeNode v-for="child in node.children" :key="child.id" :node="child" :depth="depth + 1"
        @add-child="(id) => $emit('add-child', id)"
        @edit="(t) => $emit('edit', t)"
        @delete="(id) => $emit('delete', id)" />
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'

defineProps({
  node: { type: Object, required: true },
  depth: { type: Number, default: 0 },
})
defineEmits(['add-child', 'edit', 'delete', 'open'])

const expanded = ref(true)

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
.tree-node {
  border-bottom: 1px solid #f0f0f0;
}
.tree-node-content {
  display: flex;
  align-items: center;
  padding: 8px 4px;
  gap: 4px;
}
.tree-node-content:hover {
  background: #f5f7fa;
}
.tree-toggle {
  cursor: pointer;
  width: 20px;
  display: inline-flex;
  align-items: center;
}
.tree-title {
  flex: 1;
  font-weight: 500;
}
.clickable { cursor: pointer; color: #0052cc; }
.clickable:hover { text-decoration: underline; }
.tree-meta {
  display: flex;
  align-items: center;
  gap: 4px;
  margin-right: 8px;
}
.tree-actions {
  display: flex;
  gap: 2px;
}
</style>
