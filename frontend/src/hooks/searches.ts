import { useEffect, useRef } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useNavigate } from 'react-router-dom';
import { api, queryKeys } from '../api/endpoints';
import type { Search, SearchListItem, SearchStatus } from '../api/types';

/** The pipeline runs in a background task; the API only exposes its status, so we poll. */
export const polling = { intervalMs: 3000 };

export function useSearchHistory() {
  return useQuery({
    queryKey: queryKeys.searches,
    queryFn: api.listSearches,
    refetchInterval: (query) =>
      query.state.data?.some((s) => s.status === 'pending') ? polling.intervalMs * 2 : false,
  });
}

export function useSearch(id: number) {
  const queryClient = useQueryClient();
  const query = useQuery({
    queryKey: queryKeys.search(id),
    queryFn: () => api.getSearch(id),
    enabled: Number.isFinite(id),
    refetchInterval: (q) => (q.state.data?.status === 'pending' ? polling.intervalMs : false),
    refetchIntervalInBackground: true,
  });

  // When a search settles, refresh the history so its status dot updates too.
  const previous = useRef<SearchStatus | undefined>(undefined);
  const status = query.data?.status;
  useEffect(() => {
    if (previous.current === 'pending' && status && status !== 'pending') {
      void queryClient.invalidateQueries({ queryKey: queryKeys.searches });
    }
    previous.current = status;
  }, [status, queryClient]);

  return query;
}

export function useCreateSearch() {
  const queryClient = useQueryClient();
  const navigate = useNavigate();
  return useMutation({
    mutationFn: (query: string) => api.createSearch(query.trim()),
    onSuccess: ({ id, status }, query) => {
      const now = new Date().toISOString();
      // Show the new search immediately, before the first poll comes back.
      queryClient.setQueryData<SearchListItem[]>(queryKeys.searches, (old) => [
        { id, status, query: query.trim(), created_at: now },
        ...(old ?? []).filter((s) => s.id !== id),
      ]);
      queryClient.setQueryData<Search>(queryKeys.search(id), {
        id,
        user_id: 0,
        query: query.trim(),
        status,
        response: null,
        sources: null,
        error: null,
        created_at: now,
        subreddits: [],
        posts: [],
        comments: [],
      });
      void queryClient.invalidateQueries({ queryKey: queryKeys.searches });
      void queryClient.invalidateQueries({ queryKey: queryKeys.search(id) });
      navigate(`/search/${id}`);
    },
  });
}

export function useDeleteSearch() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (id: number) => api.deleteSearch(id),
    onSuccess: (_data, id) => {
      queryClient.setQueryData<SearchListItem[]>(queryKeys.searches, (old) =>
        (old ?? []).filter((s) => s.id !== id),
      );
      queryClient.removeQueries({ queryKey: queryKeys.search(id) });
      void queryClient.invalidateQueries({ queryKey: queryKeys.searches });
    },
  });
}
