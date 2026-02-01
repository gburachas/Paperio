import { useState } from 'react'
import {
  ExternalLink,
  CheckCircle,
  XCircle,
  Download,
  Loader2,
  Star,
} from 'lucide-react'
import { useReferences, useStartIngestion } from '../hooks/usePapers'
import type { Reference } from '../types'

interface ReferenceTableProps {
  paperId: number
}

export default function ReferenceTable({ paperId }: ReferenceTableProps) {
  const { data: references, isLoading, error } = useReferences(paperId)
  const startIngestionMutation = useStartIngestion()
  const [showIngestionModal, setShowIngestionModal] = useState(false)
  const [ingestionOptions, setIngestionOptions] = useState({
    max_depth: 3,
    importance_threshold: 7,
    max_refs: 5,
  })

  if (isLoading) {
    return (
      <div className="flex items-center justify-center py-8">
        <Loader2 className="w-6 h-6 text-blue-500 animate-spin" />
      </div>
    )
  }

  if (error) {
    return (
      <div className="text-center py-8 text-red-500">
        Failed to load references
      </div>
    )
  }

  if (!references || references.length === 0) {
    return (
      <div className="text-center py-8 text-gray-500">
        No references extracted yet. Click "Extract References" to start.
      </div>
    )
  }

  const handleStartIngestion = () => {
    startIngestionMutation.mutate({
      paperId,
      options: ingestionOptions,
    })
    setShowIngestionModal(false)
  }

  const sortedRefs = [...references].sort((a, b) => {
    if (a.importance_score !== null && b.importance_score !== null) {
      return b.importance_score - a.importance_score
    }
    return (a.citation_number || 0) - (b.citation_number || 0)
  })

  const importantRefs = sortedRefs.filter(
    r => r.importance_score !== null && r.importance_score >= 7
  )

  return (
    <div className="space-y-4">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div className="text-sm text-gray-500">
          {references.length} references
          {importantRefs.length > 0 && (
            <span className="ml-2 text-green-600">
              ({importantRefs.length} high importance)
            </span>
          )}
        </div>

        <button
          onClick={() => setShowIngestionModal(true)}
          disabled={importantRefs.length === 0 || startIngestionMutation.isPending}
          className="flex items-center gap-2 px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:opacity-50 text-sm"
        >
          {startIngestionMutation.isPending ? (
            <Loader2 className="w-4 h-4 animate-spin" />
          ) : (
            <Download className="w-4 h-4" />
          )}
          Start Recursive Ingestion
        </button>
      </div>

      {/* Table */}
      <div className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b border-gray-200">
              <th className="text-left py-3 px-2 font-medium text-gray-600">#</th>
              <th className="text-left py-3 px-2 font-medium text-gray-600">Title</th>
              <th className="text-left py-3 px-2 font-medium text-gray-600">Year</th>
              <th className="text-left py-3 px-2 font-medium text-gray-600">arXiv</th>
              <th className="text-left py-3 px-2 font-medium text-gray-600">Importance</th>
              <th className="text-left py-3 px-2 font-medium text-gray-600">Status</th>
            </tr>
          </thead>
          <tbody>
            {sortedRefs.map((ref) => (
              <ReferenceRow key={ref.id} reference={ref} />
            ))}
          </tbody>
        </table>
      </div>

      {/* Ingestion Modal */}
      {showIngestionModal && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50">
          <div className="bg-white rounded-xl p-6 max-w-md w-full mx-4">
            <h3 className="text-lg font-semibold mb-4">Recursive Ingestion Settings</h3>

            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Maximum Depth
                </label>
                <input
                  type="number"
                  min={1}
                  max={5}
                  value={ingestionOptions.max_depth}
                  onChange={(e) =>
                    setIngestionOptions({
                      ...ingestionOptions,
                      max_depth: parseInt(e.target.value, 10),
                    })
                  }
                  className="w-full px-3 py-2 border rounded-lg"
                />
                <p className="text-xs text-gray-500 mt-1">
                  How many levels deep to follow references
                </p>
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Importance Threshold (0-10)
                </label>
                <input
                  type="number"
                  min={0}
                  max={10}
                  step={0.5}
                  value={ingestionOptions.importance_threshold}
                  onChange={(e) =>
                    setIngestionOptions({
                      ...ingestionOptions,
                      importance_threshold: parseFloat(e.target.value),
                    })
                  }
                  className="w-full px-3 py-2 border rounded-lg"
                />
                <p className="text-xs text-gray-500 mt-1">
                  Only ingest references with importance score above this
                </p>
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Max References per Paper
                </label>
                <input
                  type="number"
                  min={1}
                  max={20}
                  value={ingestionOptions.max_refs}
                  onChange={(e) =>
                    setIngestionOptions({
                      ...ingestionOptions,
                      max_refs: parseInt(e.target.value, 10),
                    })
                  }
                  className="w-full px-3 py-2 border rounded-lg"
                />
              </div>
            </div>

            <div className="flex justify-end gap-3 mt-6">
              <button
                onClick={() => setShowIngestionModal(false)}
                className="px-4 py-2 text-gray-600 hover:bg-gray-100 rounded-lg"
              >
                Cancel
              </button>
              <button
                onClick={handleStartIngestion}
                className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700"
              >
                Start Ingestion
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

function ReferenceRow({ reference }: { reference: Reference }) {
  const isImportant = reference.importance_score !== null && reference.importance_score >= 7

  return (
    <tr className={`border-b border-gray-100 hover:bg-gray-50 ${isImportant ? 'bg-green-50' : ''}`}>
      <td className="py-3 px-2 text-gray-500">
        {reference.citation_number || '-'}
      </td>
      <td className="py-3 px-2">
        <div className="max-w-md">
          <p className="font-medium text-gray-900 truncate" title={reference.parsed_title || reference.raw_citation}>
            {reference.parsed_title || reference.raw_citation.slice(0, 100)}
          </p>
          {reference.parsed_authors && (
            <p className="text-xs text-gray-500 truncate">
              {reference.parsed_authors}
            </p>
          )}
        </div>
      </td>
      <td className="py-3 px-2 text-gray-600">
        {reference.parsed_year || '-'}
      </td>
      <td className="py-3 px-2">
        {reference.arxiv_url ? (
          <a
            href={reference.arxiv_url}
            target="_blank"
            rel="noopener noreferrer"
            className="flex items-center gap-1 text-blue-600 hover:underline"
          >
            <CheckCircle className="w-4 h-4 text-green-500" />
            <span className="text-xs">
              {reference.confidence_score
                ? `${(reference.confidence_score * 100).toFixed(0)}%`
                : 'Found'}
            </span>
            <ExternalLink className="w-3 h-3" />
          </a>
        ) : (
          <span className="flex items-center gap-1 text-gray-400">
            <XCircle className="w-4 h-4" />
            <span className="text-xs">Not found</span>
          </span>
        )}
      </td>
      <td className="py-3 px-2">
        {reference.importance_score !== null ? (
          <div className="flex items-center gap-1">
            <Star
              className={`w-4 h-4 ${isImportant ? 'text-yellow-500 fill-yellow-500' : 'text-gray-300'}`}
            />
            <span className={isImportant ? 'font-medium text-green-700' : 'text-gray-600'}>
              {reference.importance_score.toFixed(1)}
            </span>
          </div>
        ) : (
          <span className="text-gray-400">-</span>
        )}
      </td>
      <td className="py-3 px-2">
        {reference.ingested ? (
          <span className="inline-flex items-center gap-1 px-2 py-0.5 bg-green-100 text-green-700 rounded text-xs">
            <CheckCircle className="w-3 h-3" />
            Ingested
          </span>
        ) : (
          <span className="text-gray-400 text-xs">-</span>
        )}
      </td>
    </tr>
  )
}
