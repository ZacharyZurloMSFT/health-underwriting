import type { Metadata } from 'next';
import { Inter } from 'next/font/google';
import './globals.css';
import { PersonaProvider } from '@/lib/PersonaContext';
import { FeatureFlagsProvider } from '@/lib/FeatureFlagsContext';
import { Suspense } from 'react';

const inter = Inter({ subsets: ['latin'] });

export const metadata: Metadata = {
  title: 'InsureAI - Insurance Review Workbench',
  description: 'Document evidence and draft recommendations for insurance reviewers',
  icons: {
    icon: '/favicon.svg',
  },
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body className={inter.className}>
        <p className="bg-amber-50 px-4 py-2 text-sm text-amber-950">
          Synthetic pilot. Do not upload real applicant records. AI output is a draft, not a coverage decision.
        </p>
        <FeatureFlagsProvider>
          <PersonaProvider>
            <Suspense fallback={<main className="p-6">Loading InsureAI…</main>}>
              {children}
            </Suspense>
          </PersonaProvider>
        </FeatureFlagsProvider>
      </body>
    </html>
  );
}
