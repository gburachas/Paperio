import axios from 'axios'
import type {
  Paper,
  Reference,
  Summary,
  Prompt,
  Provider,
  ActiveSettings,
  ServiceStatus,
  ReferenceTree,
} from '../types'

const API_BASE = '/api'

const api = axios.create({
  baseURL: API_BASE,
})

// Papers
export async function uploadPaper(file: File): Promise<{ id: number; status: string }> {
  const formData = new FormData()
  formData.append('file', file)
  const { data } = await api.post('/papers/upload', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
  return data
}

export async function submitPaperUrl(url: string): Promise<{ id: number; status: string }> {
  const { data } = await api.post('/papers/url', { url })
  return data
}

export async function listPapers(): Promise<Paper[]> {
  const { data } = await api.get('/papers')
  return data
}

export async function getPaper(id: number): Promise<Paper> {
  const { data } = await api.get(`/papers/${id}`)
  return data
}

export async function deletePaper(id: number): Promise<void> {
  await api.delete(`/papers/${id}`)
}

// References
export async function extractReferences(paperId: number): Promise<void> {
  await api.post(`/papers/${paperId}/extract-references`)
}

export async function getReferences(paperId: number): Promise<Reference[]> {
  const { data } = await api.get(`/papers/${paperId}/references`)
  return data
}

export async function findArxivUrls(paperId: number): Promise<void> {
  await api.post(`/papers/${paperId}/references/find-arxiv`)
}

export async function rankImportance(paperId: number): Promise<void> {
  await api.post(`/papers/${paperId}/references/rank-importance`)
}

export async function startIngestion(
  paperId: number,
  options?: {
    max_depth?: number
    importance_threshold?: number
    max_refs?: number
  }
): Promise<void> {
  await api.post(`/papers/${paperId}/references/ingest`, options || {})
}

export async function getReferenceTree(paperId: number): Promise<ReferenceTree> {
  const { data } = await api.get(`/papers/${paperId}/reference-tree`)
  return data
}

// Summaries
export async function getPrompts(): Promise<Prompt[]> {
  const { data } = await api.get('/prompts')
  return data
}

export async function getCustomPrompts(): Promise<Prompt[]> {
  const { data } = await api.get('/prompts/custom')
  return data
}

export async function addPrompt(name: string, prompt: string): Promise<void> {
  await api.post('/prompts', { name, prompt })
}

export async function summarizePaper(
  paperId: number,
  prompt: string,
  promptName?: string
): Promise<void> {
  await api.post(`/papers/${paperId}/summarize`, {
    prompt,
    prompt_name: promptName,
  })
}

export async function getSummaries(paperId: number): Promise<Summary[]> {
  const { data } = await api.get(`/papers/${paperId}/summaries`)
  return data
}

export async function deleteSummary(summaryId: number): Promise<void> {
  await api.delete(`/summaries/${summaryId}`)
}

// Settings
export async function getProviders(): Promise<Provider[]> {
  const { data } = await api.get('/settings/providers')
  return data
}

export async function getModels(provider: string): Promise<{ models: string[] }> {
  const { data } = await api.get(`/settings/models/${provider}`)
  return data
}

export async function getActiveSettings(): Promise<ActiveSettings> {
  const { data } = await api.get('/settings/active')
  return data
}

export async function setActiveSettings(
  provider: string,
  model: string
): Promise<void> {
  await api.put('/settings/active', { provider, model })
}

// Services
export async function getServices(): Promise<ServiceStatus[]> {
  const { data } = await api.get('/services')
  return data
}

export async function configureVectorstore(config: {
  url: string
  api_key?: string
  collection_name?: string
}): Promise<void> {
  await api.post('/services/vectorstore', config)
}

export async function configureEmbeddings(config: {
  url: string
  api_key?: string
  model?: string
}): Promise<void> {
  await api.post('/services/embeddings', config)
}

export async function configureOllama(url: string): Promise<{ available_models: string[] }> {
  const { data } = await api.post('/services/ollama', { url })
  return data
}

export async function removeVectorstore(): Promise<void> {
  await api.delete('/services/vectorstore')
}

export async function removeEmbeddings(): Promise<void> {
  await api.delete('/services/embeddings')
}
