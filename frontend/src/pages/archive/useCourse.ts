import { useQuery } from '@tanstack/react-query';
import { useParams } from 'react-router-dom';
import { getCourse } from '../../api/archive';
import { ApiError } from '../../api/client';

/** The course in the page's address. */
export function useCourse() {
  const { code = '' } = useParams();
  const { data, error, refetch } = useQuery({
    queryKey: ['archive', 'course', code.toUpperCase()],
    queryFn: () => getCourse(code),
    retry: (count, problem) => count < 1 && !(problem instanceof ApiError && problem.status === 404),
  });
  const notFound = error instanceof ApiError && error.status === 404;
  return {
    course: data,
    // Its current code, even if the address has the one it had before NISER renumbered its courses.
    path: `/archive/${encodeURIComponent(data?.code ?? code)}`,
    error: data || !error ? null : notFound ? "That course isn't in the archive." : error.message,
    refetch,
  };
}
