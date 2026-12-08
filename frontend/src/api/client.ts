import { useAuthStore } from '../datastore/authStore';

// The website and the server share an address. The Android app is told it.
const SERVER = (import.meta.env.VITE_SERVER_URL ?? '').replace(/\/+$/, '');

const TIMEOUT_MS = 20_000;

const UNREACHABLE = "Can't reach the server. Are you on the NISER network?";

export class ApiError extends Error {
  /** 0 if the server couldn't be reached. */
  readonly status: number;
  /** What's wrong with each field of a form. */
  readonly fields: Record<string, string>;

  constructor(status: number, message: string, fields: Record<string, string> = {}) {
    super(message);
    this.status = status;
    this.fields = fields;
  }
}

/** Turns an error from Django REST Framework into something to show people. */
export function toApiError(status: number, body: unknown): ApiError {
  if (status === 429) {
    return new ApiError(status, 'Too many tries. Please wait a while and try again.');
  }
  if (typeof body !== 'object' || body === null) {
    return new ApiError(status, 'Something went wrong. Please try again.');
  }
  const fields: Record<string, string> = {};
  for (const [name, problems] of Object.entries(body)) {
    fields[name] = Array.isArray(problems) ? problems.join(' ') : String(problems);
  }
  const { detail, non_field_errors, ...rest } = fields;
  return new ApiError(
    status,
    detail ?? non_field_errors ?? 'Please check the highlighted fields.',
    rest,
  );
}

export async function api<T = void>(method: string, path: string, data?: unknown): Promise<T> {
  const token = useAuthStore.getState().session?.token;
  const headers: Record<string, string> = {};
  if (token) headers.Authorization = `Token ${token}`;
  if (data !== undefined) headers['Content-Type'] = 'application/json';

  let response: Response;
  try {
    response = await fetch(`${SERVER}/api/${path}`, {
      method,
      headers,
      body: data === undefined ? undefined : JSON.stringify(data),
      signal: AbortSignal.timeout(TIMEOUT_MS),
    });
  } catch {
    throw new ApiError(0, UNREACHABLE);
  }

  if (response.ok) {
    if (response.status === 204) return undefined as T;
    try {
      return await response.json();
    } catch {
      // Something else answered, such as a Wi-Fi login page.
      throw new ApiError(0, UNREACHABLE);
    }
  }
  // The token has expired. Unless someone has logged in again meanwhile.
  if (response.status === 401 && token === useAuthStore.getState().session?.token) {
    useAuthStore.getState().setSession(null);
  }
  throw toApiError(response.status, await response.json().catch(() => null));
}
