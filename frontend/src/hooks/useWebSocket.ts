import { useEffect, useRef, useState, useCallback } from 'react'
import type { ProgressEvent } from '../types'

interface UseWebSocketOptions {
  onProgress?: (event: ProgressEvent) => void
  onError?: (error: string) => void
  onComplete?: (paperId: number) => void
}

export function useWebSocket(options: UseWebSocketOptions = {}) {
  const [isConnected, setIsConnected] = useState(false)
  const [lastEvent, setLastEvent] = useState<ProgressEvent | null>(null)
  const wsRef = useRef<WebSocket | null>(null)
  const reconnectTimeoutRef = useRef<number | null>(null)

  const connect = useCallback(() => {
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
    const host = window.location.host
    const wsUrl = `${protocol}//${host}/ws/progress`

    try {
      const ws = new WebSocket(wsUrl)

      ws.onopen = () => {
        setIsConnected(true)
        console.log('WebSocket connected')
      }

      ws.onclose = () => {
        setIsConnected(false)
        console.log('WebSocket disconnected')

        // Reconnect after 3 seconds
        reconnectTimeoutRef.current = window.setTimeout(() => {
          connect()
        }, 3000)
      }

      ws.onerror = (error) => {
        console.error('WebSocket error:', error)
      }

      ws.onmessage = (event) => {
        try {
          const data: ProgressEvent = JSON.parse(event.data)
          setLastEvent(data)

          if (data.type === 'progress' && options.onProgress) {
            options.onProgress(data)
          } else if (data.type === 'error' && options.onError) {
            options.onError(data.error || 'Unknown error')
          } else if (data.type === 'complete' && options.onComplete) {
            options.onComplete(data.paper_id)
          }
        } catch (e) {
          // Ignore non-JSON messages (like pong)
        }
      }

      wsRef.current = ws
    } catch (error) {
      console.error('Failed to connect WebSocket:', error)
    }
  }, [options])

  useEffect(() => {
    connect()

    return () => {
      if (reconnectTimeoutRef.current) {
        clearTimeout(reconnectTimeoutRef.current)
      }
      if (wsRef.current) {
        wsRef.current.close()
      }
    }
  }, [connect])

  const sendPing = useCallback(() => {
    if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
      wsRef.current.send('ping')
    }
  }, [])

  return {
    isConnected,
    lastEvent,
    sendPing,
  }
}
