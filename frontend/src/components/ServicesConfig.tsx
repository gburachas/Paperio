import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import {
  Server,
  Database,
  Brain,
  Cpu,
  CheckCircle,
  XCircle,
  Loader2,
  Save,
  Trash2,
} from 'lucide-react'
import * as api from '../api/client'
import type { ServiceStatus } from '../types'

export default function ServicesConfig() {
  const { data: services, isLoading, error } = useQuery({
    queryKey: ['services'],
    queryFn: api.getServices,
    refetchInterval: 10000,
  })

  if (isLoading) {
    return (
      <div className="flex items-center justify-center py-12">
        <Loader2 className="w-8 h-8 text-blue-500 animate-spin" />
      </div>
    )
  }

  if (error) {
    return (
      <div className="text-center py-12 text-red-500">
        Failed to load services configuration
      </div>
    )
  }

  return (
    <div className="max-w-3xl mx-auto space-y-8">
      <div className="flex items-center gap-3">
        <Server className="w-8 h-8 text-gray-400" />
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Remote Services</h1>
          <p className="text-gray-500">Configure optional external services</p>
        </div>
      </div>

      <div className="space-y-6">
        {services?.map((service) => (
          <ServiceCard key={service.name} service={service} />
        ))}
      </div>

      <div className="bg-gray-50 rounded-lg p-6">
        <h3 className="font-medium text-gray-900 mb-2">About Remote Services</h3>
        <ul className="text-sm text-gray-600 space-y-2">
          <li>
            <strong>Vector Store:</strong> Store paper embeddings for semantic search
            (compatible with Qdrant, Chroma, etc.)
          </li>
          <li>
            <strong>Embedding Service:</strong> Generate text embeddings using a
            remote service (OpenAI-compatible API)
          </li>
          <li>
            <strong>Ollama:</strong> Run local LLMs for privacy and offline access
          </li>
        </ul>
      </div>
    </div>
  )
}

function ServiceCard({ service }: { service: ServiceStatus }) {
  const queryClient = useQueryClient()
  const [isEditing, setIsEditing] = useState(false)
  const [url, setUrl] = useState(service.url || '')
  const [apiKey, setApiKey] = useState('')

  const getIcon = () => {
    switch (service.name) {
      case 'vectorstore':
        return Database
      case 'embeddings':
        return Brain
      case 'ollama':
        return Cpu
      default:
        return Server
    }
  }

  const Icon = getIcon()

  const getStatusColor = () => {
    switch (service.status) {
      case 'connected':
        return 'text-green-500'
      case 'disconnected':
        return 'text-red-500'
      case 'not_configured':
        return 'text-gray-400'
      default:
        return 'text-yellow-500'
    }
  }

  const getStatusIcon = () => {
    switch (service.status) {
      case 'connected':
        return <CheckCircle className="w-5 h-5" />
      case 'disconnected':
      case 'error':
        return <XCircle className="w-5 h-5" />
      default:
        return null
    }
  }

  const configureVectorstore = useMutation({
    mutationFn: () => api.configureVectorstore({ url, api_key: apiKey || undefined }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['services'] })
      setIsEditing(false)
    },
  })

  const configureEmbeddings = useMutation({
    mutationFn: () => api.configureEmbeddings({ url, api_key: apiKey || undefined }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['services'] })
      setIsEditing(false)
    },
  })

  const configureOllama = useMutation({
    mutationFn: () => api.configureOllama(url),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['services'] })
      setIsEditing(false)
    },
  })

  const removeVectorstore = useMutation({
    mutationFn: api.removeVectorstore,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['services'] })
    },
  })

  const removeEmbeddings = useMutation({
    mutationFn: api.removeEmbeddings,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['services'] })
    },
  })

  const handleSave = () => {
    switch (service.name) {
      case 'vectorstore':
        configureVectorstore.mutate()
        break
      case 'embeddings':
        configureEmbeddings.mutate()
        break
      case 'ollama':
        configureOllama.mutate()
        break
    }
  }

  const handleRemove = () => {
    if (!confirm('Remove this service configuration?')) return
    switch (service.name) {
      case 'vectorstore':
        removeVectorstore.mutate()
        break
      case 'embeddings':
        removeEmbeddings.mutate()
        break
    }
  }

  const isSaving =
    configureVectorstore.isPending ||
    configureEmbeddings.isPending ||
    configureOllama.isPending

  return (
    <div className="bg-white rounded-lg border border-gray-200 overflow-hidden">
      <div className="p-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="p-2 bg-gray-100 rounded-lg">
              <Icon className="w-6 h-6 text-gray-600" />
            </div>
            <div>
              <h3 className="font-medium text-gray-900">{service.display_name}</h3>
              <div className="flex items-center gap-2 text-sm">
                <span className={getStatusColor()}>{getStatusIcon()}</span>
                <span className="text-gray-500">
                  {service.status === 'connected'
                    ? 'Connected'
                    : service.status === 'disconnected'
                    ? 'Disconnected'
                    : service.status === 'not_configured'
                    ? 'Not configured'
                    : 'Error'}
                </span>
              </div>
            </div>
          </div>

          <div className="flex items-center gap-2">
            {service.configured && service.name !== 'ollama' && (
              <button
                onClick={handleRemove}
                className="p-2 text-gray-400 hover:text-red-500 rounded-lg hover:bg-gray-100"
              >
                <Trash2 className="w-4 h-4" />
              </button>
            )}
            <button
              onClick={() => setIsEditing(!isEditing)}
              className="px-4 py-2 text-sm font-medium text-blue-600 hover:bg-blue-50 rounded-lg"
            >
              {isEditing ? 'Cancel' : 'Configure'}
            </button>
          </div>
        </div>

        {service.url && !isEditing && (
          <p className="mt-2 text-sm text-gray-500 truncate">URL: {service.url}</p>
        )}
      </div>

      {isEditing && (
        <div className="p-4 bg-gray-50 border-t border-gray-200 space-y-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Service URL
            </label>
            <input
              type="url"
              value={url}
              onChange={(e) => setUrl(e.target.value)}
              placeholder={
                service.name === 'ollama'
                  ? 'http://localhost:11434'
                  : 'https://your-service-url.com'
              }
              className="w-full px-3 py-2 border border-gray-200 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 outline-none"
            />
          </div>

          {service.name !== 'ollama' && (
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                API Key (optional)
              </label>
              <input
                type="password"
                value={apiKey}
                onChange={(e) => setApiKey(e.target.value)}
                placeholder="Enter API key if required"
                className="w-full px-3 py-2 border border-gray-200 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 outline-none"
              />
            </div>
          )}

          <div className="flex justify-end">
            <button
              onClick={handleSave}
              disabled={!url.trim() || isSaving}
              className="flex items-center gap-2 px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:opacity-50"
            >
              {isSaving ? (
                <Loader2 className="w-4 h-4 animate-spin" />
              ) : (
                <Save className="w-4 h-4" />
              )}
              Save
            </button>
          </div>
        </div>
      )}
    </div>
  )
}
