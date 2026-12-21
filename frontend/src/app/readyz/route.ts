export async function GET() {
  const apiOrigin = process.env.API_URL || 'http://127.0.0.1:8000';
  try {
    const response = await fetch(new URL('/healthz', apiOrigin), {
      cache: 'no-store',
      signal: AbortSignal.timeout(1500),
    });
    if (response.ok) {
      return new Response(null, { status: 204 });
    }
  } catch (error) {
    if (!(error instanceof TypeError || error instanceof DOMException)) throw error;
  }
  return Response.json({ status: 'api_not_ready' }, { status: 503 });
}
