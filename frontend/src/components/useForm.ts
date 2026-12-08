import { useMutation } from '@tanstack/react-query';
import { ApiError } from '../api/client';

/** Runs a request for a form, and sorts out what to show if it fails. */
export function useForm(action: () => Promise<unknown>, onDone: () => void) {
  const { mutate, isPending, error, reset } = useMutation({ mutationFn: action, onSuccess: onDone });
  return {
    submit: () => mutate(),
    busy: isPending,
    error: error?.message,
    fields: error instanceof ApiError ? error.fields : {},
    clear: reset,
  };
}
