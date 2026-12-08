import { keepPreviousData, useInfiniteQuery, useQuery, useQueryClient } from '@tanstack/react-query';
import { useEffect, useState } from 'react';
import { useParams, useSearchParams } from 'react-router-dom';
import { ApiError } from '../../api/client';
import { getPost, getPosts, type Filters, type Post, type Section, type Sections } from '../../api/posts';
import { useAuthStore } from '../../datastore/authStore';

const useUserId = () => useAuthStore((state) => state.session?.user.id);

const SEARCH_DELAY_MS = 300;

/** How often to look for changes to something that people are watching. */
export const LIVE_MS = 10_000;

/** Filters for a list, kept in the page's address so that coming back keeps them. */
export function useFilters(names: string[]) {
  const [params, setParams] = useSearchParams();
  // Not only in the address: the router updates it too slowly for typing.
  const [filters, setFilters] = useState<Filters>(
    () => Object.fromEntries(names.map((name) => [name, params.get(name) ?? ''])),
  );
  const change = (changes: Filters) => {
    const changed = { ...filters, ...changes };
    setFilters(changed);
    setParams(Object.entries(changed).filter(([, value]) => value), { replace: true });
  };
  return [filters, change] as const;
}

export interface PostQuery<T extends Post> {
  posts: T[] | undefined;
  error: Error | null;
  refetch: () => void;
  hasNextPage: boolean;
  fetchNextPage: () => void;
  isFetchingNextPage: boolean;
}

/** A list of posts, which starts again when the filters change. */
export function usePosts<S extends Section>(section: S, filters: Filters): PostQuery<Sections[S]> {
  const userId = useUserId();
  // Wait for people to stop typing.
  const [settled, setSettled] = useState(filters);
  useEffect(() => {
    const timer = setTimeout(() => setSettled(filters), SEARCH_DELAY_MS);
    return () => clearTimeout(timer);
  }, [filters]);

  // The answer depends on who's asking, since it says which are theirs.
  const { data, error, refetch, hasNextPage, fetchNextPage, isFetchingNextPage } = useInfiniteQuery({
    queryKey: ['posts', section, 'list', userId, settled],
    queryFn: ({ pageParam }) => getPosts(section, settled, pageParam),
    initialPageParam: 1,
    getNextPageParam: (last, pages) => (last.next ? pages.length + 1 : undefined),
    placeholderData: keepPreviousData,
  });

  // A post added meanwhile pushes others onto the next page, so some come twice.
  const all = data?.pages.flatMap((page) => page.results);
  const posts = all && [...new Map(all.map((post) => [post.id, post])).values()];
  return { posts, error, refetch, hasNextPage, fetchNextPage, isFetchingNextPage };
}

/** The post in the page's address. Can be kept up to date while it's on screen. */
export function usePost<S extends Section>(section: S, isLive?: (post: Sections[S]) => boolean) {
  const userId = useUserId();
  const id = Number(useParams().id);
  const { data, error, refetch } = useQuery({
    queryKey: ['posts', section, 'one', userId, id],
    queryFn: () => getPost(section, id),
    refetchInterval: ({ state }) => state.data !== undefined && isLive?.(state.data) ? LIVE_MS : false,
    retry: (count, problem) => count < 1 && !(problem instanceof ApiError && problem.status === 404),
  });
  const notFound = error instanceof ApiError && error.status === 404;
  return {
    id,
    post: data,
    error: data || !error ? null : notFound ? "That post isn't here any more." : error.message,
    refetch,
  };
}

/** Call the result after changing a post, so that every page shows the change. */
export function useRefreshPosts(section: Section) {
  const queryClient = useQueryClient();
  return () => queryClient.invalidateQueries({ queryKey: ['posts', section] });
}
