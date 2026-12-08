import { describe, expect, it } from 'vitest';
import { toApiError } from './client';

describe('toApiError', () => {
  it('separates problems with fields', () => {
    const error = toApiError(400, { email: ['Use your @niser.ac.in address.'], password: ['Too short.', 'Too common.'] });
    expect(error.fields).toEqual({ email: 'Use your @niser.ac.in address.', password: 'Too short. Too common.' });
  });

  it('shows a general message as it is', () => {
    const error = toApiError(400, { detail: 'Wrong email or password.' });
    expect(error.message).toBe('Wrong email or password.');
    expect(error.fields).toEqual({});
  });

  it('copes with an error page that is not JSON', () => {
    expect(toApiError(502, null).message).toBe('Something went wrong. Please try again.');
  });
});
