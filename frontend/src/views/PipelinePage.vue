<template>
  <section>
    <div style="display:flex;align-items:center;gap:12px;margin-bottom:4px">
      <a class="back-link" @click="router.push('/pipelines')">← Pipelines</a>
      <h2 style="margin:0">{{ pipelineId ? pipelineName : 'Pipeline Flow Editor' }}</h2>
      <span v-if="pipelineId" class="muted" style="font-size:0.85em;font-family:monospace">{{ pipelineId }}</span>
    </div>
    <p class="muted">支持节点模板、边 mapping 编辑、DSL 导入回显。</p>

    <div class="toolbar">
      <input v-model="pipelineName" placeholder="Pipeline name" />
      <button @click="handleCreatePipeline" :disabled="saving || !!pipelineId">创建 Pipeline</button>
      <select v-model="selectedTemplateType">
        <option v-for="item in templateOptions" :key="item.value" :value="item.value">{{ item.label }}</option>
      </select>
      <button @click="addNode(selectedTemplateType)" :disabled="!lf">添加模板节点</button>
      <button @click="handleSaveDraft" :disabled="!pipelineId || saving">保存草稿</button>
      <button @click="handlePublish" :disabled="!pipelineId || saving">发布版本</button>
      <button @click="handleRun" :disabled="!pipelineId || !publishedVersion || saving">触发运行</button>
      <button @click="exportDslDownload" :disabled="saving">导出 DSL</button>
    </div>

    <div class="editor-layout">
      <div>
        <div ref="flowContainer" class="flow-wrapper"></div>
      </div>
      <aside class="panel prop-panel">
        <strong>属性面板</strong>

        <div class="panel" style="margin-top: 10px">
          <div style="display:flex;align-items:center;gap:8px;margin-bottom:6px">
            <strong>节点属性</strong>
            <span v-if="selectedNodeType" :class="['node-badge', `node-badge--${selectedNodeType}`]">{{ selectedNodeType }}</span>
          </div>
          <div v-if="!selectedNodeId" class="muted" style="margin-top: 8px">点击画布中的节点以查看详情</div>
          <div v-else-if="selectedNodeState" class="prop-form">
            <!-- Basic -->
            <label>
              <span>Node ID</span>
              <input :value="selectedNodeId" disabled class="input-mono" />
            </label>
            <label>
              <span>名称</span>
              <input v-model="selectedNodeState.name" @input="syncNodeLabel" />
            </label>

            <!-- http_skill -->
            <template v-if="selectedNodeType === 'http_skill'">
              <div class="section-divider">HTTP Skill 配置</div>
              <label>
                <span>URL</span>
                <input :value="String(selectedNodeConfig.url ?? '')" @input="setConfigField('url', ($event.target as HTMLInputElement).value)" placeholder="https://..." />
              </label>
              <label>
                <span>Method</span>
                <select :value="String(selectedNodeConfig.method ?? 'POST')" @change="setConfigField('method', ($event.target as HTMLSelectElement).value)">
                  <option>POST</option><option>GET</option><option>PUT</option><option>PATCH</option>
                </select>
              </label>
              <label>
                <span>Headers (JSON)</span>
                <textarea :value="JSON.stringify(selectedNodeConfig.headers ?? {}, null, 2)" @input="setConfigFieldJson('headers', ($event.target as HTMLTextAreaElement).value)" rows="3" />
              </label>
              <label>
                <span>Body Template (JSON)</span>
                <textarea :value="JSON.stringify(selectedNodeConfig.bodyTemplate ?? {}, null, 2)" @input="setConfigFieldJson('bodyTemplate', ($event.target as HTMLTextAreaElement).value)" rows="3" />
              </label>
            </template>

            <!-- python_skill -->
            <template v-else-if="selectedNodeType === 'python_skill'">
              <div class="section-divider">Python Skill 配置</div>
              <label>
                <span>Handler (module:function)</span>
                <input :value="String(selectedNodeConfig.handler ?? '')" @input="setConfigField('handler', ($event.target as HTMLInputElement).value)" placeholder="skills.demo:run" />
              </label>
              <label>
                <span>Requirements (JSON 数组)</span>
                <textarea :value="JSON.stringify(selectedNodeConfig.requirements ?? [], null, 2)" @input="setConfigFieldJson('requirements', ($event.target as HTMLTextAreaElement).value)" rows="3" />
              </label>
              <label>
                <span>Env Variables (JSON)</span>
                <textarea :value="JSON.stringify(selectedNodeConfig.env ?? {}, null, 2)" @input="setConfigFieldJson('env', ($event.target as HTMLTextAreaElement).value)" rows="3" />
              </label>
            </template>

            <!-- embedding -->
            <template v-else-if="selectedNodeType === 'embedding'">
              <div class="section-divider">Embedding 配置</div>
              <label>
                <span>Model</span>
                <input :value="String(selectedNodeConfig.model ?? '')" @input="setConfigField('model', ($event.target as HTMLInputElement).value)" placeholder="text-embedding-3-small" />
              </label>
              <label>
                <span>Input Field</span>
                <input :value="String(selectedNodeConfig.inputField ?? 'text')" @input="setConfigField('inputField', ($event.target as HTMLInputElement).value)" />
              </label>
              <label v-if="selectedNodeConfig.provider !== undefined || selectedNodeConfig.deploymentName !== undefined">
                <span>Provider / Deployment</span>
                <input :value="String(selectedNodeConfig.provider ?? selectedNodeConfig.deploymentName ?? '')" @input="setConfigField('provider', ($event.target as HTMLInputElement).value)" />
              </label>
            </template>

            <!-- transform -->
            <template v-else-if="selectedNodeType === 'transform'">
              <div class="section-divider">Transform 配置</div>
              <label>
                <span>Mode</span>
                <select :value="String(selectedNodeConfig.mode ?? 'json_map')" @change="setConfigField('mode', ($event.target as HTMLSelectElement).value)">
                  <option value="json_map">json_map</option>
                  <option value="template">template</option>
                  <option value="jinja2">jinja2</option>
                </select>
              </label>
              <label>
                <span>Mapping (JSON)</span>
                <textarea :value="JSON.stringify(selectedNodeConfig.mapping ?? {}, null, 2)" @input="setConfigFieldJson('mapping', ($event.target as HTMLTextAreaElement).value)" rows="4" />
              </label>
            </template>

            <!-- input / output: show schema -->
            <template v-else-if="selectedNodeType === 'input' || selectedNodeType === 'output'">
              <div class="section-divider">{{ selectedNodeType === 'input' ? '输入节点' : '输出节点' }}</div>
              <div class="muted" style="font-size:0.85em">
                {{ selectedNodeType === 'input' ? '流程起点，无特殊配置。通过 Output Schema 定义向下游传递的字段。' : '流程终点，无特殊配置。通过 Input Schema 定义接收的字段。' }}
              </div>
            </template>

            <!-- Runtime -->
            <div class="section-divider">运行时 / 重试</div>
            <label>
              <span>Timeout (ms)</span>
              <input v-model.number="selectedNodeState.timeoutMs" type="number" min="100" />
            </label>
            <div style="display:grid;grid-template-columns:1fr 1fr;gap:8px">
              <label>
                <span>Max Attempts</span>
                <input v-model.number="selectedNodeState.maxAttempts" type="number" min="0" />
              </label>
              <label>
                <span>Backoff (ms)</span>
                <input v-model.number="selectedNodeState.backoffMs" type="number" min="0" />
              </label>
            </div>

            <!-- Schema summary -->
            <div class="section-divider" style="cursor:pointer;user-select:none" @click="showSchemas = !showSchemas">
              Schema {{ showSchemas ? '▲' : '▼' }}
            </div>
            <template v-if="showSchemas">
              <label>
                <span>Input Schema (JSON)</span>
                <textarea v-model="selectedNodeState.inputSchemaText" rows="4" />
              </label>
              <label>
                <span>Output Schema (JSON)</span>
                <textarea v-model="selectedNodeState.outputSchemaText" rows="4" />
              </label>
            </template>

            <!-- Raw JSON toggle -->
            <div class="section-divider" style="cursor:pointer;user-select:none" @click="showRawConfig = !showRawConfig">
              Raw Config JSON {{ showRawConfig ? '▲' : '▼' }}
            </div>
            <template v-if="showRawConfig">
              <textarea v-model="selectedNodeState.configText" rows="6" />
            </template>
          </div>
        </div>

        <div class="panel" style="margin-top: 10px">
          <strong>边属性（Mapping）</strong>
          <div v-if="!selectedEdgeId" class="muted" style="margin-top: 8px">请选择边</div>
          <div v-else-if="selectedEdgeState" class="prop-form">
            <label>
              <span>Edge ID</span>
              <input :value="selectedEdgeId" disabled />
            </label>
            <label>
              <span>Mapping (JSON, sourcePath -> targetPath)</span>
              <textarea v-model="selectedEdgeState.mappingText" rows="5" />
            </label>
            <div>
              <span class="muted">Mapping 快捷编辑（key/value）</span>
              <div class="kv-grid" style="margin-top: 6px">
                <div class="kv-row" v-for="row in edgeMappingPairs" :key="row.id">
                  <input v-model="row.source" placeholder="source path" />
                  <input v-model="row.target" placeholder="target path" />
                  <button @click="removeMappingPair(row.id)">删除</button>
                </div>
              </div>
              <div class="toolbar" style="margin-top: 8px; margin-bottom: 0">
                <button @click="addMappingPair">添加映射</button>
                <button @click="loadPairsFromMappingJson">JSON -> 表单</button>
                <button @click="applyPairsToMappingJson">表单 -> JSON</button>
              </div>
            </div>
            <label>
              <span>Condition (JSON / null)</span>
              <textarea v-model="selectedEdgeState.conditionText" rows="3" />
            </label>
          </div>
        </div>

        <div class="panel" style="margin-top: 10px">
          <strong>DSL 导入</strong>
          <div class="prop-form">
            <textarea v-model="dslImportText" rows="8" placeholder="粘贴完整 DSL JSON" />
            <button @click="applyDslImport">导入并回显</button>
            <ul v-if="importErrors.length" class="import-errors">
              <li v-for="item in importErrors" :key="item">{{ item }}</li>
            </ul>
          </div>
        </div>

        <button style="margin-top: 10px" @click="refreshDslPreview">刷新 DSL 预览</button>
      </aside>
    </div>

    <div class="panel">
      <div><strong>Pipeline ID:</strong> {{ pipelineId || '-' }}</div>
      <div><strong>Published Version:</strong> {{ publishedVersion || '-' }}</div>
      <div><strong>Last Run:</strong> {{ lastRunId || '-' }}</div>
      <div><strong>Status:</strong> {{ message || '-' }}</div>
    </div>

    <div class="panel">
      <strong>Current DSL Preview</strong>
      <pre>{{ dslPreview }}</pre>
    </div>
  </section>
</template>

<script setup lang="ts">
import { computed, nextTick, onMounted, ref, shallowRef } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import LogicFlow, { RectNode, RectNodeModel } from '@logicflow/core'
import '@logicflow/core/es/index.css'

import { createPipeline, getPipeline, publishPipelineVersion, triggerRun, updatePipelineDraft } from '../api/client'

type NodeTemplate = {
  config: Record<string, unknown>
  inputSchema: Record<string, unknown>
  outputSchema: Record<string, unknown>
  runtime: { timeoutMs: number; maxAttempts: number; backoffMs: number }
}

type NodeState = {
  name: string
  nodeType: string
  configText: string
  inputSchemaText: string
  outputSchemaText: string
  timeoutMs: number
  maxAttempts: number
  backoffMs: number
}

type EdgeState = {
  mappingText: string
  conditionText: string
}

const route = useRoute()
const router = useRouter()

const flowContainer = ref<HTMLDivElement | null>(null)
const lf = shallowRef<LogicFlow | null>(null)
const pipelineName = ref('demo-pipeline')
const pipelineId = ref('')
const publishedVersion = ref('')
const lastRunId = ref('')
const message = ref('')
const saving = ref(false)

const dslPreview = ref('{}')
const dslImportText = ref('')
const importErrors = ref<string[]>([])
const edgeMappingPairs = ref<Array<{ id: number; source: string; target: string }>>([])
let mappingPairSeq = 0

const selectedNodeId = ref('')
const selectedEdgeId = ref('')

const selectedTemplateType = ref<'input' | 'transform' | 'http_skill' | 'python_skill' | 'embedding' | 'output'>('transform')

const templateOptions = [
  { label: 'Input', value: 'input' },
  { label: 'Transform', value: 'transform' },
  { label: 'HTTP Skill', value: 'http_skill' },
  { label: 'Python Skill', value: 'python_skill' },
  { label: 'Embedding', value: 'embedding' },
  { label: 'Output', value: 'output' },
] as const

const nodeStateMap = ref<Record<string, NodeState>>({})
const edgeStateMap = ref<Record<string, EdgeState>>({})

const nodeTemplates: Record<string, NodeTemplate> = {
  input: {
    config: {},
    inputSchema: { type: 'object' },
    outputSchema: { type: 'object' },
    runtime: { timeoutMs: 1000, maxAttempts: 0, backoffMs: 0 },
  },
  transform: {
    config: { mode: 'json_map', mapping: { text: '$.query' } },
    inputSchema: { type: 'object' },
    outputSchema: { type: 'object' },
    runtime: { timeoutMs: 5000, maxAttempts: 1, backoffMs: 300 },
  },
  http_skill: {
    config: { method: 'POST', url: '', headers: {}, bodyTemplate: {} },
    inputSchema: { type: 'object' },
    outputSchema: { type: 'object' },
    runtime: { timeoutMs: 8000, maxAttempts: 1, backoffMs: 500 },
  },
  python_skill: {
    config: { handler: 'skills.demo:run', requirements: [], env: {} },
    inputSchema: { type: 'object' },
    outputSchema: { type: 'object' },
    runtime: { timeoutMs: 8000, maxAttempts: 1, backoffMs: 500 },
  },
  embedding: {
    config: { model: 'text-embedding-3-small', inputField: 'text' },
    inputSchema: { type: 'object' },
    outputSchema: { type: 'object' },
    runtime: { timeoutMs: 6000, maxAttempts: 1, backoffMs: 400 },
  },
  output: {
    config: {},
    inputSchema: { type: 'object' },
    outputSchema: { type: 'object' },
    runtime: { timeoutMs: 1000, maxAttempts: 0, backoffMs: 0 },
  },
}

const showSchemas = ref(false)
const showRawConfig = ref(false)

const selectedNodeState = computed(() => {
  if (!selectedNodeId.value) return null
  return nodeStateMap.value[selectedNodeId.value] ?? null
})

const selectedNodeType = computed(() => selectedNodeState.value?.nodeType ?? '')

const selectedNodeConfig = computed<Record<string, unknown>>(() => {
  if (!selectedNodeState.value) return {}
  try { return JSON.parse(selectedNodeState.value.configText || '{}') } catch { return {} }
})

const selectedInputSchema = computed<Record<string, unknown>>(() => {
  if (!selectedNodeState.value) return {}
  try { return JSON.parse(selectedNodeState.value.inputSchemaText || '{}') } catch { return {} }
})

const selectedOutputSchema = computed<Record<string, unknown>>(() => {
  if (!selectedNodeState.value) return {}
  try { return JSON.parse(selectedNodeState.value.outputSchemaText || '{}') } catch { return {} }
})

/** Update one top-level key in selectedNodeState.configText (string value) */
function setConfigField(key: string, value: unknown) {
  if (!selectedNodeState.value) return
  try {
    const cfg = JSON.parse(selectedNodeState.value.configText || '{}')
    cfg[key] = value
    selectedNodeState.value.configText = JSON.stringify(cfg, null, 2)
  } catch { /* ignore parse error */ }
}

/** Update one top-level key in selectedNodeState.configText (JSON-parsed value) */
function setConfigFieldJson(key: string, rawJson: string) {
  if (!selectedNodeState.value) return
  try {
    const parsed = JSON.parse(rawJson)
    setConfigField(key, parsed)
  } catch { /* wait for valid JSON */ }
}

const selectedEdgeState = computed(() => {
  if (!selectedEdgeId.value) return null
  return edgeStateMap.value[selectedEdgeId.value] ?? null
})

function parseJsonField(text: string, fieldName: string, ownerId: string): Record<string, unknown> {
  try {
    return JSON.parse(text || '{}')
  } catch {
    throw new Error(`${ownerId} 的 ${fieldName} 不是合法 JSON`)
  }
}

function parseConditionField(text: string, ownerId: string): unknown {
  if (!text.trim() || text.trim() === 'null') {
    return null
  }
  try {
    return JSON.parse(text)
  } catch {
    throw new Error(`${ownerId} 的 condition 不是合法 JSON`)
  }
}

function ensureNodeState(node: { id: string; type: string; name: string }) {
  const existing = nodeStateMap.value[node.id]
  if (existing) return existing
  const template = nodeTemplates[node.type] ?? nodeTemplates.transform
  const next: NodeState = {
    name: node.name,
    nodeType: node.type,
    configText: JSON.stringify(template.config, null, 2),
    inputSchemaText: JSON.stringify(template.inputSchema, null, 2),
    outputSchemaText: JSON.stringify(template.outputSchema, null, 2),
    timeoutMs: template.runtime.timeoutMs,
    maxAttempts: template.runtime.maxAttempts,
    backoffMs: template.runtime.backoffMs,
  }
  nodeStateMap.value[node.id] = next
  return next
}

function ensureEdgeState(edge: { id: string }) {
  const existing = edgeStateMap.value[edge.id]
  if (existing) return existing
  const next: EdgeState = {
    mappingText: JSON.stringify({ output: 'input' }, null, 2),
    conditionText: 'null',
  }
  edgeStateMap.value[edge.id] = next
  return next
}

function loadPairsFromMappingJson() {
  if (!selectedEdgeState.value) {
    edgeMappingPairs.value = []
    return
  }
  try {
    const mapping = parseJsonField(selectedEdgeState.value.mappingText, 'mapping', selectedEdgeId.value)
    edgeMappingPairs.value = Object.entries(mapping).map(([source, target]) => {
      mappingPairSeq += 1
      return { id: mappingPairSeq, source, target: String(target) }
    })
  } catch (error) {
    message.value = String(error)
  }
}

function addMappingPair() {
  mappingPairSeq += 1
  edgeMappingPairs.value.push({ id: mappingPairSeq, source: '', target: '' })
}

function removeMappingPair(id: number) {
  edgeMappingPairs.value = edgeMappingPairs.value.filter((item) => item.id !== id)
}

function applyPairsToMappingJson() {
  if (!selectedEdgeState.value) return
  const mapping: Record<string, string> = {}
  for (const row of edgeMappingPairs.value) {
    const source = row.source.trim()
    const target = row.target.trim()
    if (!source || !target) {
      continue
    }
    mapping[source] = target
  }
  selectedEdgeState.value.mappingText = JSON.stringify(mapping, null, 2)
  refreshDslPreview()
}

function syncNodeLabel() {
  if (!lf.value || !selectedNodeId.value || !selectedNodeState.value) return
  const instance = lf.value as any
  if (typeof instance.updateText === 'function') {
    instance.updateText(selectedNodeId.value, selectedNodeState.value.name)
  }
}

function buildDsl() {
  if (!lf.value) {
    return { nodes: [], edges: [] }
  }
  const graphData: any = lf.value.getGraphData()

  const nodes = graphData.nodes.map((node: any) => {
    const nodeId = String(node.id)
    const nodeType = String(node.type)
    const nodeName = String(node.text?.value || node.type)
    const nodeState = ensureNodeState({ id: nodeId, type: nodeType, name: nodeName })
    return {
      id: nodeId,
      name: nodeState.name,
      type: nodeType,
      config: parseJsonField(nodeState.configText, 'config', nodeId),
      inputSchema: parseJsonField(nodeState.inputSchemaText, 'inputSchema', nodeId),
      outputSchema: parseJsonField(nodeState.outputSchemaText, 'outputSchema', nodeId),
      runtime: {
        timeoutMs: nodeState.timeoutMs,
        retry: {
          maxAttempts: nodeState.maxAttempts,
          backoffMs: nodeState.backoffMs,
        },
      },
      ui: { x: node.x, y: node.y },
    }
  })

  const edges = graphData.edges.map((edge: any) => {
    const edgeId = String(edge.id)
    const edgeState = ensureEdgeState({ id: edgeId })
    return {
      id: edgeId,
      from: String(edge.sourceNodeId),
      to: String(edge.targetNodeId),
      mapping: parseJsonField(edgeState.mappingText, 'mapping', edgeId),
      condition: parseConditionField(edgeState.conditionText, edgeId),
    }
  })

  return {
    pipelineId: pipelineId.value,
    name: pipelineName.value,
    status: 'draft',
    settings: {
      retryPolicy: { maxAttempts: 1, backoffMs: 500 },
      timeoutMs: 300000,
      failurePolicy: 'fail_fast',
    },
    nodes,
    edges,
  }
}

function refreshDslPreview() {
  try {
    importErrors.value = []
    dslPreview.value = JSON.stringify(buildDsl(), null, 2)
  } catch (error) {
    message.value = String(error)
  }
}

function exportDslDownload() {
  try {
    const dsl = buildDsl()
    const content = JSON.stringify(dsl, null, 2)
    const blob = new Blob([content], { type: 'application/json;charset=utf-8' })
    const link = document.createElement('a')
    const safeName = (pipelineName.value || 'pipeline').replace(/[^a-zA-Z0-9-_]/g, '_')
    link.href = URL.createObjectURL(blob)
    link.download = `${safeName}-${Date.now()}.dsl.json`
    document.body.appendChild(link)
    link.click()
    document.body.removeChild(link)
    URL.revokeObjectURL(link.href)
    message.value = 'DSL 已导出'
  } catch (error) {
    message.value = `DSL 导出失败: ${String(error)}`
  }
}

function validateImportedDsl(parsed: unknown): string[] {
  const issues: string[] = []
  if (typeof parsed !== 'object' || parsed === null || Array.isArray(parsed)) {
    return ['根节点必须是 JSON 对象']
  }
  const root = parsed as Record<string, unknown>
  if (!Array.isArray(root.nodes)) {
    issues.push('nodes: 必须为数组')
  }
  if (!Array.isArray(root.edges)) {
    issues.push('edges: 必须为数组')
  }
  if (Array.isArray(root.nodes)) {
    root.nodes.forEach((node, index) => {
      const path = `nodes[${index}]`
      if (typeof node !== 'object' || node === null) {
        issues.push(`${path}: 必须是对象`)
        return
      }
      const item = node as Record<string, unknown>
      if (typeof item.id !== 'string' || !item.id.trim()) {
        issues.push(`${path}.id: 必须是非空字符串`)
      }
      if (typeof item.type !== 'string' || !item.type.trim()) {
        issues.push(`${path}.type: 必须是非空字符串`)
      }
      if (item.runtime != null && typeof item.runtime !== 'object') {
        issues.push(`${path}.runtime: 必须是对象`)
      }
    })
  }
  if (Array.isArray(root.edges)) {
    root.edges.forEach((edge, index) => {
      const path = `edges[${index}]`
      if (typeof edge !== 'object' || edge === null) {
        issues.push(`${path}: 必须是对象`)
        return
      }
      const item = edge as Record<string, unknown>
      if (typeof item.id !== 'string' || !item.id.trim()) {
        issues.push(`${path}.id: 必须是非空字符串`)
      }
      if (typeof item.from !== 'string' || !item.from.trim()) {
        issues.push(`${path}.from: 必须是非空字符串`)
      }
      if (typeof item.to !== 'string' || !item.to.trim()) {
        issues.push(`${path}.to: 必须是非空字符串`)
      }
      if (item.mapping != null && (typeof item.mapping !== 'object' || Array.isArray(item.mapping))) {
        issues.push(`${path}.mapping: 必须是对象`)
      }
    })
  }
  return issues
}

function addNode(type: 'input' | 'transform' | 'http_skill' | 'python_skill' | 'embedding' | 'output') {
  if (!lf.value) return
  const x = 120 + Math.floor(Math.random() * 520)
  const y = 100 + Math.floor(Math.random() * 280)
  const label = `${type}-${Date.now().toString().slice(-4)}`
  lf.value.addNode({ type, x, y, text: label })
  refreshDslPreview()
}

async function applyDslImport() {
  if (!lf.value) return
  try {
    importErrors.value = []
    const parsed = JSON.parse(dslImportText.value || '{}')
    const issues = validateImportedDsl(parsed)
    if (issues.length > 0) {
      importErrors.value = issues
      message.value = 'DSL 导入校验失败'
      return
    }
    const nodes = Array.isArray(parsed.nodes) ? parsed.nodes : []
    const edges = Array.isArray(parsed.edges) ? parsed.edges : []

    nodeStateMap.value = {}
    edgeStateMap.value = {}

    const hasUICoords = nodes.some((n: any) => n.ui?.x != null)
    const autoLayout = hasUICoords
      ? {}
      : computeDagLayout(
          nodes.map((n: any) => String(n.id)),
          edges.map((e: any) => ({ from: String(e.from), to: String(e.to) })),
        )

    const graphData = {
      nodes: nodes.map((node: any, index: number) => {
        const nodeId = String(node.id)
        const nodeType = String(node.type || 'transform')
        const nodeName = String(node.name || nodeType)
        nodeStateMap.value[nodeId] = {
          name: nodeName,
          nodeType: nodeType,
          configText: JSON.stringify(node.config ?? {}, null, 2),
          inputSchemaText: JSON.stringify(node.inputSchema ?? { type: 'object' }, null, 2),
          outputSchemaText: JSON.stringify(node.outputSchema ?? { type: 'object' }, null, 2),
          timeoutMs: Number(node.runtime?.timeoutMs ?? 5000),
          maxAttempts: Number(node.runtime?.retry?.maxAttempts ?? 1),
          backoffMs: Number(node.runtime?.retry?.backoffMs ?? 300),
        }
        const pos = hasUICoords
          ? { x: Number(node.ui?.x ?? 120 + index * 180), y: Number(node.ui?.y ?? 200) }
          : (autoLayout[nodeId] ?? { x: 120 + index * 180, y: 200 })
        return { id: nodeId, type: nodeType, text: nodeName, ...pos }
      }),
      edges: edges.map((edge: any) => {
        const edgeId = String(edge.id)
        edgeStateMap.value[edgeId] = {
          mappingText: JSON.stringify(edge.mapping ?? { output: 'input' }, null, 2),
          conditionText: edge.condition == null ? 'null' : JSON.stringify(edge.condition, null, 2),
        }
        return {
          id: edgeId,
          type: 'polyline',
          sourceNodeId: String(edge.from),
          targetNodeId: String(edge.to),
        }
      }),
    }

    lf.value.render(graphData as any)
    await nextTick()
    ;(lf.value as any).fitView?.(20)
    if (typeof parsed.name === 'string' && parsed.name.trim()) {
      pipelineName.value = parsed.name
    }
    if (typeof parsed.pipelineId === 'string' && parsed.pipelineId.trim()) {
      pipelineId.value = parsed.pipelineId
    }
    selectedNodeId.value = ''
    selectedEdgeId.value = ''
    edgeMappingPairs.value = []
    message.value = 'DSL 导入并回显成功'
    refreshDslPreview()
  } catch (error) {
    const text = String(error)
    importErrors.value = [text]
    message.value = `DSL 导入失败: ${String(error)}`
  }
}

/** 拓扑排序 DAG 自动布局：返回每个 nodeId 的 {x, y} */
function computeDagLayout(
  nodeIds: string[],
  edges: Array<{ from: string; to: string }>,
): Record<string, { x: number; y: number }> {
  const COL_W = 200  // 列间距
  const ROW_H = 110  // 行间距
  const ORIGIN_X = 140
  const ORIGIN_Y = 180

  // 构建入度 & 邻接表
  const indegree: Record<string, number> = {}
  const children: Record<string, string[]> = {}
  for (const id of nodeIds) { indegree[id] = 0; children[id] = [] }
  for (const e of edges) {
    if (indegree[e.to] !== undefined) indegree[e.to]++
    if (children[e.from] !== undefined) children[e.from].push(e.to)
  }

  // BFS 分配列深度（topo order）
  const depth: Record<string, number> = {}
  const queue: string[] = nodeIds.filter(id => indegree[id] === 0)
  const tempIndegree = { ...indegree }
  for (const id of queue) depth[id] = 0
  let head = 0
  while (head < queue.length) {
    const cur = queue[head++]
    for (const next of children[cur]) {
      depth[next] = Math.max(depth[next] ?? 0, depth[cur] + 1)
      tempIndegree[next]--
      if (tempIndegree[next] === 0) queue.push(next)
    }
  }
  // 未被 BFS 访问的节点（孤立 / 环）按顺序追加
  let maxDepth = Math.max(0, ...Object.values(depth))
  for (const id of nodeIds) {
    if (depth[id] === undefined) { maxDepth++; depth[id] = maxDepth }
  }

  // 同列节点按行排列
  const colNodes: Record<number, string[]> = {}
  for (const id of nodeIds) {
    const col = depth[id]
    if (!colNodes[col]) colNodes[col] = []
    colNodes[col].push(id)
  }

  const pos: Record<string, { x: number; y: number }> = {}
  for (const [col, ids] of Object.entries(colNodes)) {
    const colNum = Number(col)
    ids.forEach((id, row) => {
      const totalRows = ids.length
      pos[id] = {
        x: ORIGIN_X + colNum * COL_W,
        y: ORIGIN_Y + (row - (totalRows - 1) / 2) * ROW_H,
      }
    })
  }
  return pos
}

async function loadPipelineFromId(id: string) {
  message.value = '加载中...'
  try {
    const detail = await getPipeline(id)
    pipelineId.value = detail.pipelineId
    pipelineName.value = detail.name

    const dsl = detail.dsl as any
    const nodes: any[] = Array.isArray(dsl?.nodes) ? dsl.nodes : []
    const edges: any[] = Array.isArray(dsl?.edges) ? dsl.edges : []

    nodeStateMap.value = {}
    edgeStateMap.value = {}

    if (!lf.value) return

    // 计算布局坐标（有 ui 坐标则保留，否则自动 DAG 布局）
    const hasUICoords = nodes.some((n: any) => n.ui?.x != null)
    const autoPos = hasUICoords
      ? {}
      : computeDagLayout(
          nodes.map((n: any) => String(n.id)),
          edges.map((e: any) => ({ from: String(e.from), to: String(e.to) })),
        )

    const graphData = {
      nodes: nodes.map((node: any, index: number) => {
        const nodeId = String(node.id)
        const nodeType = String(node.type || 'transform')
        const nodeName = String(node.name || node.label || nodeType)
        nodeStateMap.value[nodeId] = {
          name: nodeName,
          nodeType: nodeType,
          configText: JSON.stringify(node.config ?? node.properties ?? {}, null, 2),
          inputSchemaText: JSON.stringify(node.inputSchema ?? { type: 'object' }, null, 2),
          outputSchemaText: JSON.stringify(node.outputSchema ?? { type: 'object' }, null, 2),
          timeoutMs: Number(node.runtime?.timeoutMs ?? 5000),
          maxAttempts: Number(node.runtime?.retry?.maxAttempts ?? 1),
          backoffMs: Number(node.runtime?.retry?.backoffMs ?? 300),
        }
        const pos = hasUICoords
          ? { x: Number(node.ui?.x ?? (120 + index * 180)), y: Number(node.ui?.y ?? 200) }
          : autoPos[nodeId] ?? { x: 120 + index * 180, y: 200 }
        return { id: nodeId, type: nodeType, text: nodeName, ...pos }
      }),
      edges: edges.map((edge: any) => {
        const edgeId = String(edge.id)
        edgeStateMap.value[edgeId] = {
          mappingText: JSON.stringify(edge.mapping ?? { output: 'input' }, null, 2),
          conditionText: edge.condition == null ? 'null' : JSON.stringify(edge.condition, null, 2),
        }
        return {
          id: edgeId,
          type: 'polyline',
          sourceNodeId: String(edge.from),
          targetNodeId: String(edge.to),
        }
      }),
    }

    lf.value.render(graphData as any)
    // 自适应缩放让所有节点可见
    await nextTick()
    ;(lf.value as any).fitView?.(20)
    selectedNodeId.value = ''
    selectedEdgeId.value = ''
    edgeMappingPairs.value = []
    message.value = `已加载: ${detail.name}（${nodes.length} 节点，${edges.length} 连线）`
    refreshDslPreview()
  } catch (err) {
    message.value = `加载失败: ${String(err)}`
  }
}

async function handleCreatePipeline() {
  if (!pipelineName.value.trim()) {
    message.value = '请输入 pipeline 名称'
    return
  }
  saving.value = true
  try {
    const created = await createPipeline(pipelineName.value.trim())
    pipelineId.value = created.pipelineId
    message.value = `Pipeline 已创建: ${created.pipelineId}`
    refreshDslPreview()
  } catch (error) {
    message.value = `创建失败: ${String(error)}`
  } finally {
    saving.value = false
  }
}

async function handleSaveDraft() {
  if (!pipelineId.value) return
  saving.value = true
  try {
    const dsl = buildDsl()
    const response = await updatePipelineDraft(pipelineId.value, dsl)
    if (response.error) {
      message.value = `校验失败: ${response.error.message}`
      return
    }
    message.value = '草稿已保存'
    refreshDslPreview()
  } catch (error) {
    message.value = `保存失败: ${String(error)}`
  } finally {
    saving.value = false
  }
}

async function handlePublish() {
  if (!pipelineId.value) return
  saving.value = true
  try {
    const published = await publishPipelineVersion(pipelineId.value, 'publish from ui')
    publishedVersion.value = published.version
    message.value = `发布成功: ${published.version}`
  } catch (error) {
    message.value = `发布失败: ${String(error)}`
  } finally {
    saving.value = false
  }
}

async function handleRun() {
  if (!pipelineId.value || !publishedVersion.value) return
  saving.value = true
  try {
    const run = await triggerRun(pipelineId.value, publishedVersion.value, { query: 'hello from flow editor' })
    lastRunId.value = run.runId
    message.value = `Run 已触发: ${run.runId}`
  } catch (error) {
    message.value = `运行失败: ${String(error)}`
  } finally {
    saving.value = false
  }
}

onMounted(() => {
  if (!flowContainer.value) return

  const instance = new LogicFlow({
    container: flowContainer.value,
    grid: { type: 'dot', size: 20 },
    stopScrollGraph: false,
    stopZoomGraph: false,
    stopMoveGraph: false,
    allowRotation: false,
    edgeType: 'polyline',
    adjustEdge: true,
    adjustNodePosition: true,
  })

  // Register custom node types with distinct colors
  const nodeColorMap: Record<string, { fill: string; stroke: string; fontColor?: string }> = {
    input:        { fill: '#dbeafe', stroke: '#2563eb' },
    transform:    { fill: '#d1fae5', stroke: '#059669' },
    http_skill:   { fill: '#fef9c3', stroke: '#ca8a04' },
    python_skill: { fill: '#ffe4e6', stroke: '#e11d48' },
    embedding:    { fill: '#f3e8ff', stroke: '#9333ea' },
    output:       { fill: '#ffedd5', stroke: '#ea580c' },
  }
  for (const [nodeType, colors] of Object.entries(nodeColorMap)) {
    const fill = colors.fill
    const stroke = colors.stroke
    class CustomModel extends RectNodeModel {
      override getNodeStyle() {
        const style = super.getNodeStyle()
        style.fill = fill
        style.stroke = stroke
        style.radius = 6
        return style
      }
    }
    instance.register({ type: nodeType, view: RectNode, model: CustomModel })
  }

  instance.render({ nodes: [], edges: [] })


  instance.on('node:add', ({ data }: any) => {
    ensureNodeState({
      id: String(data.id),
      type: String(data.type),
      name: String(data.text?.value || data.type),
    })
    refreshDslPreview()
  })

  instance.on('edge:add', ({ data }: any) => {
    ensureEdgeState({ id: String(data.id) })
    refreshDslPreview()
  })

  instance.on('node:delete', ({ data }: any) => {
    const nodeId = String(data.id)
    delete nodeStateMap.value[nodeId]
    if (selectedNodeId.value === nodeId) selectedNodeId.value = ''
    refreshDslPreview()
  })

  instance.on('edge:delete', ({ data }: any) => {
    const edgeId = String(data.id)
    delete edgeStateMap.value[edgeId]
    if (selectedEdgeId.value === edgeId) selectedEdgeId.value = ''
    refreshDslPreview()
  })

  instance.on('node:click', ({ data }: any) => {
    const nodeId = String(data.id)
    selectedNodeId.value = nodeId
    selectedEdgeId.value = ''
    showSchemas.value = false
    showRawConfig.value = false
    ensureNodeState({
      id: nodeId,
      type: String(data.type),
      name: String(data.text?.value || data.type),
    })
  })

  instance.on('edge:click', ({ data }: any) => {
    const edgeId = String(data.id)
    selectedEdgeId.value = edgeId
    selectedNodeId.value = ''
    ensureEdgeState({ id: edgeId })
    loadPairsFromMappingJson()
  })

  lf.value = instance
  refreshDslPreview()

  const idFromQuery = route.query.id
  if (typeof idFromQuery === 'string' && idFromQuery.trim()) {
    loadPipelineFromId(idFromQuery.trim())
  }
})
</script>
