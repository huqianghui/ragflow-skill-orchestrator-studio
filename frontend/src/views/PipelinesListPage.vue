<template>
  <section>
    <h2>Pipelines</h2>
    <p class="muted">管理所有 Pipeline：创建、编辑、发布、删除。</p>

    <!-- Toolbar -->
    <div class="toolbar">
      <input
        v-model="keyword"
        placeholder="搜索名称..."
        class="search-input"
        @keydown.enter="loadPipelines"
      />
      <button @click="loadPipelines" :disabled="loading">搜索</button>
      <button @click="loadPipelines" :disabled="loading">刷新</button>
      <button class="btn-primary" @click="openCreateModal">+ 新建 Pipeline</button>
      <span class="muted">共 {{ total }} 条</span>
    </div>

    <!-- Table -->
    <table>
      <thead>
        <tr>
          <th>名称</th>
          <th>Pipeline ID</th>
          <th>描述</th>
          <th>最后更新</th>
          <th>操作</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="item in items" :key="item.pipelineId">
          <td>
            <a class="link" @click="goEdit(item.pipelineId)">{{ item.name }}</a>
          </td>
          <td class="mono muted">{{ item.pipelineId }}</td>
          <td class="muted">{{ item.description || '—' }}</td>
          <td class="muted">{{ formatDate(item.updatedAt) }}</td>
          <td>
            <div class="action-btns">
              <button @click="goEdit(item.pipelineId)">编辑</button>
              <button class="btn-danger" @click="confirmDelete(item)">删除</button>
            </div>
          </td>
        </tr>
        <tr v-if="items.length === 0 && !loading">
          <td colspan="5" class="muted center">暂无 Pipeline，点击右上角「新建」开始创建</td>
        </tr>
        <tr v-if="loading">
          <td colspan="5" class="muted center">加载中...</td>
        </tr>
      </tbody>
    </table>

    <!-- Pagination -->
    <div class="pagination" v-if="totalPages > 1">
      <button :disabled="page <= 1" @click="changePage(page - 1)">上一页</button>
      <span>第 {{ page }} / {{ totalPages }} 页</span>
      <button :disabled="page >= totalPages" @click="changePage(page + 1)">下一页</button>
    </div>

    <!-- Create Modal -->
    <div v-if="showCreateModal" class="modal-mask" @click.self="closeCreateModal">
      <div class="modal">
        <h3>新建 Pipeline</h3>
        <label class="modal-field">
          <span>名称 <em>*</em></span>
          <input v-model="newName" placeholder="输入 Pipeline 名称" maxlength="120" autofocus />
        </label>
        <label class="modal-field">
          <span>描述</span>
          <textarea v-model="newDescription" placeholder="（可选）描述用途、链路说明等" rows="3" maxlength="500" />
        </label>
        <p v-if="createError" class="error-msg">{{ createError }}</p>
        <div class="modal-actions">
          <button @click="closeCreateModal" :disabled="creating">取消</button>
          <button class="btn-primary" @click="doCreate" :disabled="creating || !newName.trim()">
            {{ creating ? '创建中...' : '创建并进入编辑' }}
          </button>
        </div>
      </div>
    </div>

    <!-- Delete Confirm Modal -->
    <div v-if="deleteTarget" class="modal-mask" @click.self="deleteTarget = null">
      <div class="modal">
        <h3>确认删除</h3>
        <p>将删除 Pipeline <strong>{{ deleteTarget.name }}</strong>（{{ deleteTarget.pipelineId }}），此操作不可恢复。</p>
        <p v-if="deleteError" class="error-msg">{{ deleteError }}</p>
        <div class="modal-actions">
          <button @click="deleteTarget = null" :disabled="deleting">取消</button>
          <button class="btn-danger" @click="doDelete" :disabled="deleting">
            {{ deleting ? '删除中...' : '确认删除' }}
          </button>
        </div>
      </div>
    </div>
  </section>
</template>

<script setup lang="ts">
import { onMounted, ref, computed } from 'vue'
import { useRouter } from 'vue-router'

import {
  listPipelines,
  createPipeline,
  deletePipeline,
  type PipelineListItem,
} from '../api/client'

const router = useRouter()

// List state
const items = ref<PipelineListItem[]>([])
const total = ref(0)
const loading = ref(false)
const keyword = ref('')
const page = ref(1)
const pageSize = 20
const totalPages = computed(() => Math.max(1, Math.ceil(total.value / pageSize)))

// Create modal
const showCreateModal = ref(false)
const newName = ref('')
const newDescription = ref('')
const creating = ref(false)
const createError = ref('')

// Delete modal
const deleteTarget = ref<PipelineListItem | null>(null)
const deleting = ref(false)
const deleteError = ref('')

async function loadPipelines() {
  loading.value = true
  try {
    const result = await listPipelines({ keyword: keyword.value || undefined, page: page.value, pageSize })
    items.value = result.items
    total.value = result.total
  } finally {
    loading.value = false
  }
}

function changePage(p: number) {
  page.value = p
  loadPipelines()
}

function goEdit(pipelineId: string) {
  router.push(`/pipeline?id=${pipelineId}`)
}

function openCreateModal() {
  newName.value = ''
  newDescription.value = ''
  createError.value = ''
  showCreateModal.value = true
}

function closeCreateModal() {
  showCreateModal.value = false
}

async function doCreate() {
  if (!newName.value.trim()) return
  creating.value = true
  createError.value = ''
  try {
    const result = await createPipeline(newName.value.trim(), newDescription.value.trim() || undefined)
    showCreateModal.value = false
    router.push(`/pipeline?id=${result.pipelineId}`)
  } catch (err) {
    createError.value = `创建失败: ${String(err)}`
  } finally {
    creating.value = false
  }
}

function confirmDelete(item: PipelineListItem) {
  deleteTarget.value = item
  deleteError.value = ''
}

async function doDelete() {
  if (!deleteTarget.value) return
  deleting.value = true
  deleteError.value = ''
  try {
    await deletePipeline(deleteTarget.value.pipelineId)
    deleteTarget.value = null
    await loadPipelines()
  } catch (err) {
    deleteError.value = `删除失败: ${String(err)}`
  } finally {
    deleting.value = false
  }
}

function formatDate(iso: string) {
  if (!iso) return '—'
  return new Date(iso).toLocaleString('zh-CN', {
    year: 'numeric', month: '2-digit', day: '2-digit',
    hour: '2-digit', minute: '2-digit',
  })
}

onMounted(loadPipelines)
</script>

<style scoped>
.search-input {
  width: 200px;
  min-width: 120px;
}

.mono {
  font-family: monospace;
  font-size: 0.85em;
}

.center {
  text-align: center;
  padding: 24px;
}

.action-btns {
  display: flex;
  gap: 6px;
}

.link {
  color: #2563eb;
  cursor: pointer;
  text-decoration: underline;
}

.btn-primary {
  background: #2563eb;
  color: #fff;
  border: none;
}

.btn-primary:hover:not(:disabled) {
  background: #1d4ed8;
}

.btn-danger {
  background: #dc2626;
  color: #fff;
  border: none;
}

.btn-danger:hover:not(:disabled) {
  background: #b91c1c;
}

.pagination {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-top: 12px;
}

/* Modal */
.modal-mask {
  position: fixed;
  inset: 0;
  background: rgba(0, 0, 0, 0.4);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 100;
}

.modal {
  background: #fff;
  border-radius: 8px;
  padding: 24px;
  width: 480px;
  max-width: 92vw;
  box-shadow: 0 20px 60px rgba(0,0,0,0.2);
}

.modal h3 {
  margin: 0 0 16px;
}

.modal-field {
  display: flex;
  flex-direction: column;
  gap: 4px;
  margin-bottom: 14px;
}

.modal-field span {
  font-weight: 500;
  font-size: 0.9em;
}

.modal-field em {
  color: #dc2626;
  font-style: normal;
}

.modal-field input,
.modal-field textarea {
  border: 1px solid #d1d5db;
  border-radius: 4px;
  padding: 6px 8px;
  font-size: 0.95em;
  width: 100%;
}

.modal-actions {
  display: flex;
  justify-content: flex-end;
  gap: 8px;
  margin-top: 20px;
}

.error-msg {
  color: #dc2626;
  font-size: 0.9em;
  margin: 4px 0;
}
</style>
