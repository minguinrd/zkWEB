import { MutationCache, QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { type ReactNode, useState } from 'react'
import { toast } from 'sonner'
import { Toaster } from '@/components/ui/sonner'

export function Providers({ children }: { children: ReactNode }) {
  const [client] = useState(
    () =>
      new QueryClient({
        defaultOptions: { queries: { retry: false } },
        mutationCache: new MutationCache({
          // Forms show their own error next to the fields.
          onError: (error, _variables, _result, mutation) => {
            if (!mutation.meta?.inlineError) toast.error(error.message)
          },
        }),
      }),
  )
  return (
    <QueryClientProvider client={client}>
      {children}
      <Toaster theme="light" />
    </QueryClientProvider>
  )
}
