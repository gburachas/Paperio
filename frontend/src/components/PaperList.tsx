import { Link } from 'react-router-dom'
import {
  FileText,
  Clock,
  CheckCircle,
  AlertCircle,
  Loader2,
  Trash2,
  ExternalLink,
  ChevronRight,
} from 'lucide-react'
import { usePapers, useDeletePaper } from '../hooks/usePapers'
import type { Paper } from '../types'

function StatusBadge({ status }: { status: string }) {
  const config: Record<string, { icon: typeof CheckCircle; color: string; label: string }> = {
    pending: { icon: Clock, color: 'text-yellow-600 bg-yellow-50', label: 'Pending' },
    downloading: { icon: Loader2, color: 'text-blue-600 bg-blue-50', label: 'Downloading' },
    parsing: { icon: Loader2, color: 'text-blue-600 bg-blue-50', label: 'Parsing' },
    parsed: { icon: CheckCircle, color: 'text-green-600 bg-green-50', label: 'Parsed' },
    extracting_refs: { icon: Loader2, color: 'text-purple-600 bg-purple-50', label: 'Extracting Refs' },
    ready: { icon: CheckCircle, color: 'text-green-600 bg-green-50', label: 'Ready' },
    error: { icon: AlertCircle, color: 'text-red-600 bg-red-50', label: 'Error' },
  }

  const { icon: Icon, color, label } = config[status] || config.pending

  return (
    <span className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium ${color}`}>
      <Icon className={`w-3.5 h-3.5 ${status === 'downloading' || status === 'parsing' || status === 'extracting_refs' ? 'animate-spin' : ''}`} />
      {label}
    </span>
  )
}

function PaperCard({ paper }: { paper: Paper }) {
  const deleteMutation = useDeletePaper()

  const handleDelete = (e: React.MouseEvent) => {
    e.preventDefault()
    e.stopPropagation()
    if (confirm('Are you sure you want to delete this paper?')) {
      deleteMutation.mutate(paper.id)
    }
  }

  return (
    <Link
      to={`/papers/${paper.id}`}
      className="block bg-white rounded-lg border border-gray-200 hover:border-blue-300 hover:shadow-md transition-all"
    >
      <div className="p-4">
        <div className="flex items-start justify-between gap-4">
          <div className="flex-1 min-w-0">
            <div className="flex items-center gap-2 mb-2">
              <FileText className="w-5 h-5 text-gray-400 flex-shrink-0" />
              <h3 className="font-medium text-gray-900 truncate">
                {paper.title || 'Untitled Paper'}
              </h3>
            </div>

            {paper.arxiv_id && (
              <p className="text-sm text-gray-500 mb-2">
                arXiv: {paper.arxiv_id}
              </p>
            )}

            <div className="flex items-center gap-4 text-sm text-gray-500">
              <StatusBadge status={paper.status} />

              {paper.depth > 0 && (
                <span className="text-xs text-gray-400">
                  Depth: {paper.depth}
                </span>
              )}

              {paper.importance_score !== null && (
                <span className="text-xs text-gray-400">
                  Importance: {paper.importance_score.toFixed(1)}
                </span>
              )}

              <span className="text-xs text-gray-400">
                {new Date(paper.created_at).toLocaleDateString()}
              </span>
            </div>
          </div>

          <div className="flex items-center gap-2">
            {paper.url && (
              <a
                href={paper.url}
                target="_blank"
                rel="noopener noreferrer"
                onClick={(e) => e.stopPropagation()}
                className="p-2 text-gray-400 hover:text-blue-600 rounded-lg hover:bg-gray-100"
              >
                <ExternalLink className="w-4 h-4" />
              </a>
            )}

            <button
              onClick={handleDelete}
              disabled={deleteMutation.isPending}
              className="p-2 text-gray-400 hover:text-red-600 rounded-lg hover:bg-gray-100 disabled:opacity-50"
            >
              <Trash2 className="w-4 h-4" />
            </button>

            <ChevronRight className="w-5 h-5 text-gray-400" />
          </div>
        </div>
      </div>
    </Link>
  )
}

export default function PaperList() {
  const { data: papers, isLoading, error } = usePapers()

  if (isLoading) {
    return (
      <div className="flex items-center justify-center py-12">
        <Loader2 className="w-8 h-8 text-blue-500 animate-spin" />
      </div>
    )
  }

  if (error) {
    return (
      <div className="text-center py-12">
        <AlertCircle className="w-12 h-12 text-red-500 mx-auto mb-4" />
        <p className="text-gray-600">Failed to load papers</p>
      </div>
    )
  }

  if (!papers || papers.length === 0) {
    return (
      <div className="text-center py-12">
        <FileText className="w-12 h-12 text-gray-300 mx-auto mb-4" />
        <p className="text-gray-600 mb-4">No papers yet</p>
        <Link
          to="/"
          className="inline-flex items-center gap-2 px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700"
        >
          Upload your first paper
        </Link>
      </div>
    )
  }

  // Group papers by depth
  const rootPapers = papers.filter(p => p.depth === 0)
  const childPapers = papers.filter(p => p.depth > 0)

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold text-gray-900">Papers</h1>
        <Link
          to="/"
          className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 text-sm font-medium"
        >
          Upload New
        </Link>
      </div>

      <div className="space-y-3">
        {rootPapers.map((paper) => (
          <PaperCard key={paper.id} paper={paper} />
        ))}
      </div>

      {childPapers.length > 0 && (
        <div className="mt-8">
          <h2 className="text-lg font-semibold text-gray-700 mb-4">
            Referenced Papers ({childPapers.length})
          </h2>
          <div className="space-y-3">
            {childPapers.map((paper) => (
              <PaperCard key={paper.id} paper={paper} />
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
