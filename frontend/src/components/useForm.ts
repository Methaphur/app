import { useMutation } from '@tanstack/react-query';
import { ApiError } from '../api/client';

/** Runs a request for a form, and sorts out what to show if it fails. */
export function useForm<T>(action: () => Promise<T>, onDone: (result: T) => void) {
  const { mutate, isPending, error, reset } = useMutation({ mutationFn: action, onSuccess: (result) => onDone(result) });
  return {
    submit: () => mutate(),
    busy: isPending,
    error: error?.message,
    fields: error instanceof ApiError ? error.fields : {},
    clear: reset,
  };
}
