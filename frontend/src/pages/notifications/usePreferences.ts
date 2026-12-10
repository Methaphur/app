import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { changePreferences, getPreferences, type PreferenceChanges, type Preferences } from '../../api/notifications';
import { useAuthStore } from '../../datastore/authStore';

/** What you want to be told about. Changes show at once, while they're being saved. */
export function usePreferences() {
  const userId = useAuthStore((state) => state.session?.user.id);
  const queryClient = useQueryClient();
  const queryKey = ['notifications', 'preferences', userId];
  const { data, error, refetch } = useQuery({ queryKey, queryFn: getPreferences });
  const save = useMutation({
    mutationKey: queryKey,
    mutationFn: changePreferences,
    // One at a time, in order.
    scope: { id: 'preferences' },
    onMutate: async (changes: PreferenceChanges) => {
      await queryClient.cancelQueries({ queryKey });
      queryClient.setQueryData<Preferences>(queryKey, (old) => (
        old && { ...old, ...changes, levels: { ...old.levels, ...changes.levels } }
      ));
    },
    onSettled: () => {
      // Unless there are more changes to come, which this would undo for a moment.
      if (queryClient.isMutating({ mutationKey: queryKey }) === 1) return queryClient.invalidateQueries({ queryKey });
    },
  });
  return { preferences: data, change: save.mutate, error: error?.message, saveError: save.error?.message, refetch };
}
