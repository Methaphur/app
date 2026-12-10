import { keepPreviousData, useInfiniteQuery, useQuery, useQueryClient } from '@tanstack/react-query';
import { useEffect, useState } from 'react';
import { ApiError } from '../../api/client';
import {
  getClashes, getClub, getClubs, getEvent, getEvents, getEventsBetween, getPeriods, getVenues, type ClubEvent,
} from '../../api/events';
import type { Filters } from '../../api/posts';
import type { PostQuery } from '../../components/posts/usePosts';
import { useAuthStore } from '../../datastore/authStore';

const useUserId = () => useAuthStore((state) => state.session?.user.id);

const SEARCH_DELAY_MS = 300;

/** The same value, once it has stopped changing for a moment. */
function useSettled<T>(value: T): T {
  const [settled, setSettled] = useState(value);
  const key = JSON.stringify(value);
  useEffect(() => {
    const timer = setTimeout(() => setSettled(value), SEARCH_DELAY_MS);
    return () => clearTimeout(timer);
    // Compared by what's in it, as a new object comes with every render.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key]);
  return settled;
}

/** Upcoming events, or past ones, a page at a time. */
export function useEventList(filters: Filters): PostQuery<ClubEvent> {
  const userId = useUserId();
  const settled = useSettled(filters);
  const { data, error, refetch, hasNextPage, fetchNextPage, isFetchingNextPage } = useInfiniteQuery({
    queryKey: ['events', 'list', userId, settled],
    queryFn: ({ pageParam }) => getEvents(settled, pageParam),
    initialPageParam: 1,
    getNextPageParam: (last, pages) => (last.next ? pages.length + 1 : undefined),
    placeholderData: keepPreviousData,
  });
  const all = data?.pages.flatMap((page) => page.results);
  const posts = all && [...new Map(all.map((event) => [event.id, event])).values()];
  return { posts, error, refetch, hasNextPage, fetchNextPage, isFetchingNextPage };
}

/** Every event between two days, for the calendar. */
export function useEventsBetween(from: string, to: string, filters: Filters) {
  const userId = useUserId();
  const settled = useSettled(filters);
  return useQuery({
    queryKey: ['events', 'between', userId, from, to, settled],
    queryFn: () => getEventsBetween(from, to, settled),
    placeholderData: keepPreviousData,
  });
}

export function useEvent(id: number) {
  const userId = useUserId();
  const { data, error, refetch } = useQuery({
    queryKey: ['events', 'one', userId, id],
    queryFn: () => getEvent(id),
    retry: (count, problem) => count < 1 && !(problem instanceof ApiError && problem.status === 404),
  });
  const notFound = error instanceof ApiError && error.status === 404;
  return { event: data, error: data || !error ? null : notFound ? "That event isn't here any more." : error.message, refetch };
}

/** Call the result after changing an event or a club, so that every page shows the change. */
export function useRefreshEvents() {
  const queryClient = useQueryClient();
  return () => Promise.all([
    queryClient.invalidateQueries({ queryKey: ['events'] }),
    queryClient.invalidateQueries({ queryKey: ['clubs'] }),
  ]);
}

export function useClubs(filters: Filters = {}) {
  const userId = useUserId();
  const settled = useSettled(filters);
  return useQuery({
    queryKey: ['clubs', 'list', userId, settled],
    queryFn: () => getClubs(settled),
    placeholderData: keepPreviousData,
  });
}

/** The clubs you manage, which you can post events for. */
export function useManagedClubs() {
  const userId = useUserId();
  return useQuery({
    queryKey: ['clubs', 'managed', userId],
    queryFn: () => getClubs({ managed: '1' }),
    enabled: userId !== undefined,
  });
}

export function useClub(id: number) {
  const userId = useUserId();
  const { data, error, refetch } = useQuery({
    queryKey: ['clubs', 'one', userId, id],
    queryFn: () => getClub(id),
    retry: (count, problem) => count < 1 && !(problem instanceof ApiError && problem.status === 404),
  });
  const notFound = error instanceof ApiError && error.status === 404;
  return { club: data, error: data || !error ? null : notFound ? "That club isn't here." : error.message, refetch };
}

export const useVenues = () => useQuery({ queryKey: ['venues'], queryFn: getVenues, staleTime: 10 * 60_000 });

export const usePeriods = (from: string, to: string) =>
  useQuery({ queryKey: ['periods', from, to], queryFn: () => getPeriods(from, to), staleTime: 10 * 60_000 });

/** What else is on at a planned time. Nothing until there's a time to ask about. */
export function useClashes(params: Filters | null) {
  const settled = useSettled(params);
  return useQuery({
    queryKey: ['events', 'clashes', settled],
    queryFn: () => getClashes(settled!),
    enabled: settled !== null,
    placeholderData: keepPreviousData,
  });
}
