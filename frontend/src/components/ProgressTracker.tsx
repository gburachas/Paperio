import { useState, useEffect } from 'react'
import { Loader2, CheckCircle, AlertCircle, Clock } from 'lucide-react'
import { useWebSocket } from '../hooks/useWebSocket'
import type { ProgressEvent } from '../types'

interface ProgressTrackerProps {
  paperId: number
}

export default function ProgressTracker({ paperId }: ProgressTrackerProps) {
  const [events, setEvents] = useState<ProgressEvent[]>([])
  const [currentProgress, setCurrentProgress] = useState(0)
  const [currentMessage, setCurrentMessage] = useState('Processing...')
  const [isComplete, setIsComplete] = useState(false)
  const [hasError, setHasError] = useState(false)

  const { isConnected, lastEvent } = useWebSocket({
    onProgress: (event) => {
      if (event.paper_id === paperId) {
        setEvents((prev) => [...prev.slice(-10), event])
        setCurrentProgress(event.progress || 0)
        setCurrentMessage(event.message || 'Processing...')
      }
    },
    onError: (error) => {
      setHasError(true)
      setCurrentMessage(error)
    },
    onComplete: (completedPaperId) => {
      if (completedPaperId === paperId) {
        setIsComplete(true)
        setCurrentMessage('Complete!')
        setCurrentProgress(1)
      }
    },
  })

  useEffect(() => {
    if (lastEvent && lastEvent.paper_id === paperId) {
      if (lastEvent.type === 'complete') {
        setIsComplete(true)
      } else if (lastEvent.type === 'error') {
        setHasError(true)
      }
    }
  }, [lastEvent, paperId])

  const getStatusIcon = () => {
    if (hasError) {
      return <AlertCircle className="w-5 h-5 text-red-500" />
    }
    if (isComplete) {
      return <CheckCircle className="w-5 h-5 text-green-500" />
    }
    return <Loader2 className="w-5 h-5 text-blue-500 animate-spin" />
  }

  const getStatusColor = () => {
    if (hasError) return 'bg-red-500'
    if (isComplete) return 'bg-green-500'
    return 'bg-blue-500'
  }

  return (
    <div className="bg-white border border-gray-200 rounded-lg p-4">
      <div className="flex items-center justify-between mb-3">
        <div className="flex items-center gap-2">
          {getStatusIcon()}
          <span className="font-medium text-gray-900">
            {isComplete ? 'Processing Complete' : hasError ? 'Error' : 'Processing'}
          </span>
        </div>

        <div className="flex items-center gap-2 text-sm text-gray-500">
          <div
            className={`w-2 h-2 rounded-full ${isConnected ? 'bg-green-500' : 'bg-red-500'}`}
          />
          {isConnected ? 'Connected' : 'Disconnected'}
        </div>
      </div>

      {/* Progress Bar */}
      <div className="h-2 bg-gray-100 rounded-full overflow-hidden mb-2">
        <div
          className={`h-full transition-all duration-300 ${getStatusColor()}`}
          style={{ width: `${currentProgress * 100}%` }}
        />
      </div>

      {/* Current Message */}
      <p className="text-sm text-gray-600 mb-3">{currentMessage}</p>

      {/* Event Log */}
      {events.length > 0 && (
        <div className="mt-4 border-t border-gray-100 pt-3">
          <h4 className="text-xs font-medium text-gray-500 mb-2">Activity Log</h4>
          <div className="space-y-1 max-h-40 overflow-y-auto">
            {events.map((event, idx) => (
              <div
                key={idx}
                className="flex items-start gap-2 text-xs text-gray-600"
              >
                <Clock className="w-3 h-3 mt-0.5 flex-shrink-0 text-gray-400" />
                <span>
                  <span className="font-medium">{event.status}</span>:{' '}
                  {event.message}
                </span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
