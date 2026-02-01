export interface Paper {
  id: number
  title: string | null
  authors: string | null
  abstract: string | null
  arxiv_id: string | null
  url: string | null
  file_path: string | null
  parsed_content: string | null
  images: string | null
  status: string
  error_message: string | null
  depth: number
  parent_id: number | null
  importance_score: number | null
  created_at: string
  updated_at: string | null
  reference_count?: number
}

export interface Reference {
  id: number
  raw_citation: string
  citation_number: number | null
  parsed_title: string | null
  parsed_authors: string | null
  parsed_year: number | null
  parsed_venue: string | null
  arxiv_url: string | null
  arxiv_id: string | null
  confidence_score: number | null
  importance_score: number | null
  importance_reason: string | null
  ingested: boolean
  child_paper_id: number | null
}

export interface Summary {
  id: number
  prompt_name: string | null
  prompt_used: string
  content: string
  provider: string
  model_used: string
  created_at: string
}

export interface Prompt {
  name: string
  prompt: string
}

export interface Provider {
  name: string
  display_name: string
  available: boolean
  models: string[]
}

export interface ActiveSettings {
  provider: string
  model: string
}

export interface ServiceStatus {
  name: string
  display_name: string
  configured: boolean
  url: string | null
  status: string
}

export interface ProgressEvent {
  type: string
  paper_id: number
  status?: string
  message?: string
  progress?: number
  details?: Record<string, unknown>
  error?: string
}

export interface ReferenceTree {
  id: number
  title: string | null
  arxiv_id: string | null
  status: string
  depth: number
  importance_score: number | null
  children: ReferenceTree[]
}
