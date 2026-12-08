import { useQuery } from '@tanstack/react-query';
import { getListingChoices } from '../../api/posts';

export const useListingChoices = () =>
  useQuery({ queryKey: ['listing-choices'], queryFn: getListingChoices, staleTime: 60 * 60_000 });
