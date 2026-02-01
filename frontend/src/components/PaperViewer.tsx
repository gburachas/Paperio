import { useState } from 'react'
import { useParams, Link } from 'react-router-dom'
import {
  FileText,
  ArrowLeft,
  BookOpen,
  Image,
  MessageSquare,
  Network,
  Loader2,
  AlertCircle,
  Play,
  RefreshCw,
} from 'lucide-react'
import { usePaper, useExtractReferences, useFindArxivUrls, useRankImportance } from '../hooks/usePapers'
import ReferenceTable from './ReferenceTable'
import SummaryPanel from './SummaryPanel'
import ProgressTracker from './ProgressTracker'

type Tab = 'content' | 'references' | 'summaries' | 'tree'

export default function PaperViewer() {
  const { id } = useParams<{ id: string }>()
  const paperId = parseInt(id || '0', 10)
  const [activeTab, setActiveTab] = useState<Tab>('content')

  const { data: paper, isLoading, error } = usePaper(paperId)
  const extractRefsMutation = useExtractReferences()
  const findArxivMutation = useFindArxivUrls()
  const rankImportanceMutation = useRankImportance()

  if (isLoading) {
    return (
      <div className="flex items-center justify-center py-12">
        <Loader2 className="w-8 h-8 text-blue-500 animate-spin" />
      </div>
    )
  }

  if (error || !paper) {
    return (
      <div className="text-center py-12">
        <AlertCircle className="w-12 h-12 text-red-500 mx-auto mb-4" />
        <p className="text-gray-600">Failed to load paper</p>
        <Link to="/papers" className="text-blue-600 hover:underline mt-4 inline-block">
          Back to papers
        </Link>
      </div>
    )
  }

  const tabs = [
    { id: 'content', label: 'Content', icon: BookOpen },
    { id: 'references', label: 'References', icon: FileText, count: paper.reference_count },
    { id: 'summaries', label: 'Summaries', icon: MessageSquare },
    { id: 'tree', label: 'Reference Tree', icon: Network },
  ]

  const handleExtractRefs = () => {
    extractRefsMutation.mutate(paperId)
  }

  const handleFindArxiv = () => {
    findArxivMutation.mutate(paperId)
  }

  const handleRankImportance = () => {
    rankImportanceMutation.mutate(paperId)
  }

  const isProcessing = paper.status !== 'ready' && paper.status !== 'parsed' && paper.status !== 'error'

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-start gap-4">
        <Link
          to="/papers"
          className="p-2 text-gray-400 hover:text-gray-600 rounded-lg hover:bg-gray-100"
        >
          <ArrowLeft className="w-5 h-5" />
        </Link>

        <div className="flex-1">
          <h1 className="text-2xl font-bold text-gray-900">
            {paper.title || 'Untitled Paper'}
          </h1>

          <div className="flex items-center gap-4 mt-2 text-sm text-gray-500">
            {paper.arxiv_id && (
              <a
                href={`https://arxiv.org/abs/${paper.arxiv_id}`}
                target="_blank"
                rel="noopener noreferrer"
                className="text-blue-600 hover:underline"
              >
                arXiv:{paper.arxiv_id}
              </a>
            )}

            <span
              className={`px-2 py-0.5 rounded text-xs font-medium ${
                paper.status === 'ready' || paper.status === 'parsed'
                  ? 'bg-green-100 text-green-700'
                  : paper.status === 'error'
                  ? 'bg-red-100 text-red-700'
                  : 'bg-blue-100 text-blue-700'
              }`}
            >
              {paper.status}
            </span>

            {paper.depth > 0 && (
              <span className="text-gray-400">Depth: {paper.depth}</span>
            )}
          </div>

          {paper.error_message && (
            <div className="mt-2 p-3 bg-red-50 border border-red-200 rounded-lg text-red-700 text-sm">
              {paper.error_message}
            </div>
          )}
        </div>
      </div>

      {/* Progress Tracker */}
      {isProcessing && <ProgressTracker paperId={paperId} />}

      {/* Action Buttons */}
      {(paper.status === 'parsed' || paper.status === 'ready') && (
        <div className="flex items-center gap-3 p-4 bg-gray-50 rounded-lg">
          <button
            onClick={handleExtractRefs}
            disabled={extractRefsMutation.isPending}
            className="flex items-center gap-2 px-4 py-2 bg-white border border-gray-200 rounded-lg hover:bg-gray-50 disabled:opacity-50"
          >
            {extractRefsMutation.isPending ? (
              <Loader2 className="w-4 h-4 animate-spin" />
            ) : (
              <Play className="w-4 h-4" />
            )}
            Extract References
          </button>

          <button
            onClick={handleFindArxiv}
            disabled={findArxivMutation.isPending}
            className="flex items-center gap-2 px-4 py-2 bg-white border border-gray-200 rounded-lg hover:bg-gray-50 disabled:opacity-50"
          >
            {findArxivMutation.isPending ? (
              <Loader2 className="w-4 h-4 animate-spin" />
            ) : (
              <RefreshCw className="w-4 h-4" />
            )}
            Find arXiv URLs
          </button>

          <button
            onClick={handleRankImportance}
            disabled={rankImportanceMutation.isPending}
            className="flex items-center gap-2 px-4 py-2 bg-white border border-gray-200 rounded-lg hover:bg-gray-50 disabled:opacity-50"
          >
            {rankImportanceMutation.isPending ? (
              <Loader2 className="w-4 h-4 animate-spin" />
            ) : (
              <Network className="w-4 h-4" />
            )}
            Rank Importance
          </button>
        </div>
      )}

      {/* Tabs */}
      <div className="border-b border-gray-200">
        <nav className="flex gap-4">
          {tabs.map(({ id, label, icon: Icon, count }) => (
            <button
              key={id}
              onClick={() => setActiveTab(id as Tab)}
              className={`flex items-center gap-2 px-4 py-3 border-b-2 font-medium text-sm transition-colors ${
                activeTab === id
                  ? 'border-blue-500 text-blue-600'
                  : 'border-transparent text-gray-500 hover:text-gray-700'
              }`}
            >
              <Icon className="w-4 h-4" />
              {label}
              {count !== undefined && count > 0 && (
                <span className="ml-1 px-2 py-0.5 bg-gray-100 rounded-full text-xs">
                  {count}
                </span>
              )}
            </button>
          ))}
        </nav>
      </div>

      {/* Tab Content */}
      <div className="bg-white rounded-lg border border-gray-200 p-6">
        {activeTab === 'content' && (
          <div className="space-y-6">
            {paper.abstract && (
              <div>
                <h3 className="font-semibold text-gray-900 mb-2">Abstract</h3>
                <p className="text-gray-700 whitespace-pre-wrap">{paper.abstract}</p>
              </div>
            )}

            {paper.parsed_content && (
              <div>
                <h3 className="font-semibold text-gray-900 mb-2">Content</h3>
                <div className="prose max-w-none">
                  <pre className="whitespace-pre-wrap text-sm text-gray-700 font-sans">
                    {paper.parsed_content.slice(0, 10000)}
                    {paper.parsed_content.length > 10000 && '...'}
                  </pre>
                </div>
              </div>
            )}

            {paper.images && (
              <div>
                <h3 className="font-semibold text-gray-900 mb-2 flex items-center gap-2">
                  <Image className="w-4 h-4" />
                  Images
                </h3>
                <p className="text-gray-500 text-sm">
                  {JSON.parse(paper.images || '[]').length} images extracted
                </p>
              </div>
            )}
          </div>
        )}

        {activeTab === 'references' && (
          <ReferenceTable paperId={paperId} />
        )}

        {activeTab === 'summaries' && (
          <SummaryPanel paperId={paperId} />
        )}

        {activeTab === 'tree' && (
          <div className="text-center py-8 text-gray-500">
            Reference tree visualization coming soon
          </div>
        )}
      </div>
    </div>
  )
}
