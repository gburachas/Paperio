import { useState, useEffect } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Settings, Check, Loader2, AlertCircle } from 'lucide-react'
import * as api from '../api/client'

export default function SettingsPanel() {
  const queryClient = useQueryClient()

  const { data: providers, isLoading: loadingProviders } = useQuery({
    queryKey: ['providers'],
    queryFn: api.getProviders,
  })

  const { data: activeSettings, isLoading: loadingActive } = useQuery({
    queryKey: ['activeSettings'],
    queryFn: api.getActiveSettings,
  })

  const [selectedProvider, setSelectedProvider] = useState('')
  const [selectedModel, setSelectedModel] = useState('')

  useEffect(() => {
    if (activeSettings) {
      setSelectedProvider(activeSettings.provider)
      setSelectedModel(activeSettings.model)
    }
  }, [activeSettings])

  const saveMutation = useMutation({
    mutationFn: () => api.setActiveSettings(selectedProvider, selectedModel),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['activeSettings'] })
    },
  })

  const currentProvider = providers?.find((p) => p.name === selectedProvider)
  const availableModels = currentProvider?.models || []

  const handleProviderChange = (providerName: string) => {
    setSelectedProvider(providerName)
    const provider = providers?.find((p) => p.name === providerName)
    if (provider && provider.models.length > 0) {
      setSelectedModel(provider.models[0])
    }
  }

  const handleSave = () => {
    saveMutation.mutate()
  }

  const hasChanges =
    selectedProvider !== activeSettings?.provider ||
    selectedModel !== activeSettings?.model

  if (loadingProviders || loadingActive) {
    return (
      <div className="flex items-center justify-center py-12">
        <Loader2 className="w-8 h-8 text-blue-500 animate-spin" />
      </div>
    )
  }

  return (
    <div className="max-w-2xl mx-auto space-y-8">
      <div className="flex items-center gap-3">
        <Settings className="w-8 h-8 text-gray-400" />
        <h1 className="text-2xl font-bold text-gray-900">Settings</h1>
      </div>

      {/* AI Provider Selection */}
      <div className="bg-white rounded-lg border border-gray-200 p-6">
        <h2 className="text-lg font-semibold text-gray-900 mb-4">AI Provider</h2>

        <div className="space-y-4">
          {/* Provider Selection */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Select Provider
            </label>
            <div className="grid gap-3 md:grid-cols-2">
              {providers?.map((provider) => (
                <button
                  key={provider.name}
                  onClick={() => handleProviderChange(provider.name)}
                  disabled={!provider.available}
                  className={`p-4 rounded-lg border-2 text-left transition-colors ${
                    selectedProvider === provider.name
                      ? 'border-blue-500 bg-blue-50'
                      : provider.available
                      ? 'border-gray-200 hover:border-gray-300'
                      : 'border-gray-100 bg-gray-50 opacity-50 cursor-not-allowed'
                  }`}
                >
                  <div className="flex items-center justify-between">
                    <span className="font-medium">{provider.display_name}</span>
                    {selectedProvider === provider.name && (
                      <Check className="w-5 h-5 text-blue-500" />
                    )}
                  </div>
                  {!provider.available && (
                    <p className="text-xs text-red-500 mt-1">
                      API key not configured
                    </p>
                  )}
                  <p className="text-xs text-gray-500 mt-1">
                    {provider.models.length} models available
                  </p>
                </button>
              ))}
            </div>
          </div>

          {/* Model Selection */}
          {currentProvider && (
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Select Model
              </label>
              <select
                value={selectedModel}
                onChange={(e) => setSelectedModel(e.target.value)}
                className="w-full px-4 py-2 border border-gray-200 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 outline-none"
              >
                {availableModels.map((model) => (
                  <option key={model} value={model}>
                    {model}
                  </option>
                ))}
              </select>
            </div>
          )}

          {/* Save Button */}
          <div className="flex items-center justify-between pt-4 border-t border-gray-200">
            <div className="text-sm text-gray-500">
              {hasChanges ? (
                <span className="text-yellow-600">Unsaved changes</span>
              ) : (
                <span className="text-green-600">Settings saved</span>
              )}
            </div>

            <button
              onClick={handleSave}
              disabled={!hasChanges || saveMutation.isPending}
              className="flex items-center gap-2 px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:opacity-50"
            >
              {saveMutation.isPending ? (
                <Loader2 className="w-4 h-4 animate-spin" />
              ) : (
                <Check className="w-4 h-4" />
              )}
              Save Changes
            </button>
          </div>

          {saveMutation.isError && (
            <div className="flex items-center gap-2 text-red-600 text-sm">
              <AlertCircle className="w-4 h-4" />
              Failed to save settings
            </div>
          )}
        </div>
      </div>

      {/* API Keys Info */}
      <div className="bg-gray-50 rounded-lg p-6">
        <h3 className="font-medium text-gray-900 mb-2">API Keys</h3>
        <p className="text-sm text-gray-600 mb-4">
          API keys are configured via environment variables. Set the following in your{' '}
          <code className="px-1 py-0.5 bg-gray-200 rounded text-xs">.env</code> file:
        </p>
        <ul className="text-sm text-gray-600 space-y-1 font-mono">
          <li>OPENAI_API_KEY=your_key</li>
          <li>ANTHROPIC_API_KEY=your_key</li>
          <li>GOOGLE_AI_API_KEY=your_key</li>
        </ul>
      </div>

      {/* Ingestion Settings */}
      <div className="bg-white rounded-lg border border-gray-200 p-6">
        <h2 className="text-lg font-semibold text-gray-900 mb-4">
          Default Ingestion Settings
        </h2>

        <div className="grid gap-4 md:grid-cols-3">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Max Depth
            </label>
            <input
              type="number"
              min={1}
              max={5}
              defaultValue={3}
              className="w-full px-3 py-2 border border-gray-200 rounded-lg"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Importance Threshold
            </label>
            <input
              type="number"
              min={0}
              max={10}
              step={0.5}
              defaultValue={7}
              className="w-full px-3 py-2 border border-gray-200 rounded-lg"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Max Refs per Paper
            </label>
            <input
              type="number"
              min={1}
              max={20}
              defaultValue={5}
              className="w-full px-3 py-2 border border-gray-200 rounded-lg"
            />
          </div>
        </div>
      </div>
    </div>
  )
}
