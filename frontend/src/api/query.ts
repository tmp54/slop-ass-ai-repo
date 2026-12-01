import { MutationCache, QueryClient } from '@tanstack/vue-query'

import { ApiError } from './client'

// These mean the UI acted on stale state, so refetch to bring the buttons back in line with the server.
const RESYNC_CODES = new Set(['invalid_transition', 'forbidden_role', 'already_answered'])

export const queryClient = new QueryClient({
  defaultOptions: { queries: { retry: false } }, // polling already retries every 5 s
  mutationCache: new MutationCache({
    onError: (error) => {
      if (error instanceof ApiError && RESYNC_CODES.has(error.code)) {
        void queryClient.invalidateQueries()
      }
    },
  }),
})
