<template>
  <section>
    <h2>Runs</h2>
    <p class="muted">查看当前运行实例列表（MVP 简版）。</p>

    <div class="toolbar">
      <button @click="loadRuns" :disabled="loading">刷新</button>
      <span class="muted">Total: {{ total }}</span>
    </div>

    <table>
      <thead>
        <tr>
          <th>Run ID</th>
          <th>Pipeline</th>
          <th>Version</th>
          <th>Status</th>
          <th>Created At</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="item in items" :key="item.runId">
          <td>{{ item.runId }}</td>
          <td>{{ item.pipelineId }}</td>
          <td>{{ item.version }}</td>
          <td>{{ item.status }}</td>
          <td>{{ item.createdAt }}</td>
        </tr>
        <tr v-if="items.length === 0">
          <td colspan="5" class="muted">暂无运行记录</td>
        </tr>
      </tbody>
    </table>
  </section>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue'

import { listRuns, type RunListItem } from '../api/client'

const items = ref<RunListItem[]>([])
const total = ref(0)
const loading = ref(false)

async function loadRuns() {
  loading.value = true
  try {
    const result = await listRuns()
    items.value = result.items
    total.value = result.total
  } finally {
    loading.value = false
  }
}

onMounted(loadRuns)
</script>
