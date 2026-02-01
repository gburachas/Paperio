import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import * as api from '../api/client'

export function usePapers() {
  return useQuery({
    queryKey: ['papers'],
    queryFn: api.listPapers,
    refetchInterval: 5000, // Refetch every 5 seconds for status updates
  })
}

export function usePaper(id: number) {
  return useQuery({
    queryKey: ['paper', id],
    queryFn: () => api.getPaper(id),
    refetchInterval: 3000,
    enabled: id > 0,
  })
}

export function useReferences(paperId: number) {
  return useQuery({
    queryKey: ['references', paperId],
    queryFn: () => api.getReferences(paperId),
    enabled: paperId > 0,
    refetchInterval: 5000,
  })
}

export function useSummaries(paperId: number) {
  return useQuery({
    queryKey: ['summaries', paperId],
    queryFn: () => api.getSummaries(paperId),
    enabled: paperId > 0,
    refetchInterval: 5000,
  })
}

export function useReferenceTree(paperId: number) {
  return useQuery({
    queryKey: ['referenceTree', paperId],
    queryFn: () => api.getReferenceTree(paperId),
    enabled: paperId > 0,
    refetchInterval: 10000,
  })
}

export function useUploadPaper() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: api.uploadPaper,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['papers'] })
    },
  })
}

export function useSubmitUrl() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: api.submitPaperUrl,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['papers'] })
    },
  })
}

export function useDeletePaper() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: api.deletePaper,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['papers'] })
    },
  })
}

export function useExtractReferences() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: api.extractReferences,
    onSuccess: (_, paperId) => {
      queryClient.invalidateQueries({ queryKey: ['paper', paperId] })
      queryClient.invalidateQueries({ queryKey: ['references', paperId] })
    },
  })
}

export function useFindArxivUrls() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: api.findArxivUrls,
    onSuccess: (_, paperId) => {
      queryClient.invalidateQueries({ queryKey: ['references', paperId] })
    },
  })
}

export function useRankImportance() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: api.rankImportance,
    onSuccess: (_, paperId) => {
      queryClient.invalidateQueries({ queryKey: ['references', paperId] })
    },
  })
}

export function useStartIngestion() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: ({ paperId, options }: {
      paperId: number
      options?: { max_depth?: number; importance_threshold?: number; max_refs?: number }
    }) => api.startIngestion(paperId, options),
    onSuccess: (_, { paperId }) => {
      queryClient.invalidateQueries({ queryKey: ['papers'] })
      queryClient.invalidateQueries({ queryKey: ['referenceTree', paperId] })
    },
  })
}

export function useSummarizePaper() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: ({ paperId, prompt, promptName }: {
      paperId: number
      prompt: string
      promptName?: string
    }) => api.summarizePaper(paperId, prompt, promptName),
    onSuccess: (_, { paperId }) => {
      queryClient.invalidateQueries({ queryKey: ['summaries', paperId] })
    },
  })
}

export function useDeleteSummary() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: api.deleteSummary,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['summaries'] })
    },
  })
}
