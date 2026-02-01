import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import {
  MessageSquare,
  Loader2,
  Trash2,
  Plus,
  ChevronDown,
  ChevronUp,
  Sparkles,
} from 'lucide-react'
import { useSummaries, useSummarizePaper, useDeleteSummary } from '../hooks/usePapers'
import * as api from '../api/client'
import type { Prompt, Summary } from '../types'

interface SummaryPanelProps {
  paperId: number
}

export default function SummaryPanel({ paperId }: SummaryPanelProps) {
  const { data: summaries, isLoading: loadingSummaries } = useSummaries(paperId)
  const { data: defaultPrompts } = useQuery({
    queryKey: ['prompts'],
    queryFn: api.getPrompts,
  })
  const { data: customPrompts } = useQuery({
    queryKey: ['customPrompts'],
    queryFn: api.getCustomPrompts,
  })

  const summarizeMutation = useSummarizePaper()
  const deleteMutation = useDeleteSummary()

  const [customPromptText, setCustomPromptText] = useState('')
  const [showCustomInput, setShowCustomInput] = useState(false)
  const [expandedSummaries, setExpandedSummaries] = useState<Set<number>>(new Set())

  const allPrompts = [...(defaultPrompts || []), ...(customPrompts || [])]

  const handleSummarize = (prompt: Prompt) => {
    summarizeMutation.mutate({
      paperId,
      prompt: prompt.prompt,
      promptName: prompt.name,
    })
  }

  const handleCustomSummarize = () => {
    if (!customPromptText.trim()) return
    summarizeMutation.mutate({
      paperId,
      prompt: customPromptText,
      promptName: 'Custom',
    })
    setCustomPromptText('')
    setShowCustomInput(false)
  }

  const handleDelete = (summaryId: number) => {
    if (confirm('Delete this summary?')) {
      deleteMutation.mutate(summaryId)
    }
  }

  const toggleExpanded = (id: number) => {
    const newExpanded = new Set(expandedSummaries)
    if (newExpanded.has(id)) {
      newExpanded.delete(id)
    } else {
      newExpanded.add(id)
    }
    setExpandedSummaries(newExpanded)
  }

  return (
    <div className="space-y-6">
      {/* Prompt Selection */}
      <div className="space-y-4">
        <h3 className="font-medium text-gray-900">Generate Summary</h3>

        <div className="grid gap-3 md:grid-cols-2">
          {allPrompts.map((prompt) => (
            <button
              key={prompt.name}
              onClick={() => handleSummarize(prompt)}
              disabled={summarizeMutation.isPending}
              className="p-4 text-left border border-gray-200 rounded-lg hover:border-blue-300 hover:bg-blue-50 transition-colors disabled:opacity-50"
            >
              <div className="flex items-center gap-2 mb-1">
                <Sparkles className="w-4 h-4 text-blue-500" />
                <span className="font-medium text-gray-900">{prompt.name}</span>
              </div>
              <p className="text-sm text-gray-500 line-clamp-2">{prompt.prompt}</p>
            </button>
          ))}

          {/* Custom Prompt Button */}
          <button
            onClick={() => setShowCustomInput(!showCustomInput)}
            className="p-4 text-left border border-dashed border-gray-300 rounded-lg hover:border-blue-300 hover:bg-gray-50 transition-colors"
          >
            <div className="flex items-center gap-2">
              <Plus className="w-4 h-4 text-gray-400" />
              <span className="font-medium text-gray-600">Custom Prompt</span>
            </div>
          </button>
        </div>

        {/* Custom Prompt Input */}
        {showCustomInput && (
          <div className="p-4 bg-gray-50 rounded-lg space-y-3">
            <textarea
              value={customPromptText}
              onChange={(e) => setCustomPromptText(e.target.value)}
              placeholder="Enter your custom summarization prompt..."
              rows={3}
              className="w-full px-3 py-2 border border-gray-200 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 outline-none resize-none"
            />
            <div className="flex justify-end gap-2">
              <button
                onClick={() => setShowCustomInput(false)}
                className="px-4 py-2 text-gray-600 hover:bg-gray-200 rounded-lg text-sm"
              >
                Cancel
              </button>
              <button
                onClick={handleCustomSummarize}
                disabled={!customPromptText.trim() || summarizeMutation.isPending}
                className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:opacity-50 text-sm flex items-center gap-2"
              >
                {summarizeMutation.isPending && <Loader2 className="w-4 h-4 animate-spin" />}
                Generate
              </button>
            </div>
          </div>
        )}

        {summarizeMutation.isPending && (
          <div className="flex items-center gap-2 text-blue-600 text-sm">
            <Loader2 className="w-4 h-4 animate-spin" />
            Generating summary...
          </div>
        )}
      </div>

      {/* Summaries List */}
      <div className="space-y-4">
        <h3 className="font-medium text-gray-900">
          Summaries {summaries && summaries.length > 0 && `(${summaries.length})`}
        </h3>

        {loadingSummaries ? (
          <div className="flex items-center justify-center py-8">
            <Loader2 className="w-6 h-6 text-blue-500 animate-spin" />
          </div>
        ) : summaries && summaries.length > 0 ? (
          <div className="space-y-3">
            {summaries.map((summary) => (
              <SummaryCard
                key={summary.id}
                summary={summary}
                expanded={expandedSummaries.has(summary.id)}
                onToggle={() => toggleExpanded(summary.id)}
                onDelete={() => handleDelete(summary.id)}
              />
            ))}
          </div>
        ) : (
          <p className="text-gray-500 text-center py-8">
            No summaries yet. Select a prompt above to generate one.
          </p>
        )}
      </div>
    </div>
  )
}

function SummaryCard({
  summary,
  expanded,
  onToggle,
  onDelete,
}: {
  summary: Summary
  expanded: boolean
  onToggle: () => void
  onDelete: () => void
}) {
  return (
    <div className="border border-gray-200 rounded-lg overflow-hidden">
      <div
        className="flex items-center justify-between p-4 bg-gray-50 cursor-pointer hover:bg-gray-100"
        onClick={onToggle}
      >
        <div className="flex items-center gap-3">
          <MessageSquare className="w-5 h-5 text-gray-400" />
          <div>
            <span className="font-medium text-gray-900">
              {summary.prompt_name || 'Summary'}
            </span>
            <span className="ml-2 text-xs text-gray-500">
              {summary.provider} / {summary.model_used}
            </span>
          </div>
        </div>

        <div className="flex items-center gap-2">
          <span className="text-xs text-gray-400">
            {new Date(summary.created_at).toLocaleString()}
          </span>
          <button
            onClick={(e) => {
              e.stopPropagation()
              onDelete()
            }}
            className="p-1.5 text-gray-400 hover:text-red-500 rounded"
          >
            <Trash2 className="w-4 h-4" />
          </button>
          {expanded ? (
            <ChevronUp className="w-5 h-5 text-gray-400" />
          ) : (
            <ChevronDown className="w-5 h-5 text-gray-400" />
          )}
        </div>
      </div>

      {expanded && (
        <div className="p-4 border-t border-gray-200">
          <div className="prose prose-sm max-w-none">
            <div className="whitespace-pre-wrap text-gray-700">
              {summary.content}
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
