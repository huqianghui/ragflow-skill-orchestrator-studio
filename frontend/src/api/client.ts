import axios from 'axios'

const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE || '/api/v1',
  timeout: 10000,
})

type Envelope<T> = {
  requestId: string
  traceId: string
  data: T
  error?: {
    code: string
    message: string
    details: unknown[]
  }
}

export type PipelineCreateResponse = {
  pipelineId: string
  name: string
  status: string
}

export type PublishVersionResponse = {
  version: string
  status: string
  publishedAt: string
}

export type RunTriggerResponse = {
  runId: string
  status: string
  pipelineId: string
  version: string
  createdAt: string
}

export type RunListItem = {
  runId: string
  pipelineId: string
  version: string
  status: string
  createdAt: string
}

export async function createPipeline(name: string, description?: string) {
  const { data } = await api.post<Envelope<PipelineCreateResponse>>('/pipelines', { name, description })
  return data.data
}

export async function updatePipelineDraft(pipelineId: string, dsl: Record<string, unknown>) {
  const { data } = await api.put<Envelope<{ pipelineId: string; status: string; updatedAt: string }>>(
    `/pipelines/${pipelineId}/draft`,
    { dsl },
  )
  return data
}

export async function publishPipelineVersion(pipelineId: string, publishMessage?: string) {
  const { data } = await api.post<Envelope<PublishVersionResponse>>(`/pipelines/${pipelineId}/versions`, {
    publishMessage,
  })
  return data.data
}

export async function triggerRun(pipelineId: string, version: string, input: Record<string, unknown>) {
  const executionId = `exec_${Date.now()}`
  const { data } = await api.post<Envelope<RunTriggerResponse>>('/runs', {
    pipelineId,
    version,
    input,
    executionId,
  })
  return data.data
}

export async function listRuns() {
  const { data } = await api.get<Envelope<{ items: RunListItem[]; page: number; pageSize: number; total: number }>>('/runs')
  return data.data
}

export type PipelineListItem = {
  pipelineId: string
  name: string
  description: string | null
  updatedAt: string
}

export type PipelineDetail = {
  pipelineId: string
  name: string
  description: string | null
  dsl: Record<string, unknown>
  status: string
  createdAt: string
  updatedAt: string
}

export async function listPipelines(params?: { keyword?: string; page?: number; pageSize?: number }) {
  const { data } = await api.get<Envelope<{ items: PipelineListItem[]; page: number; pageSize: number; total: number }>>(
    '/pipelines',
    { params },
  )
  return data.data
}

export async function getPipeline(pipelineId: string) {
  const { data } = await api.get<Envelope<PipelineDetail>>(`/pipelines/${pipelineId}`)
  return data.data
}

export async function deletePipeline(pipelineId: string) {
  const { data } = await api.delete<Envelope<{ pipelineId: string; deleted: boolean }>>(`/pipelines/${pipelineId}`)
  return data.data
}
