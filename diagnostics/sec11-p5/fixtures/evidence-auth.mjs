// Delegates bearer verification to Supabase Auth /user endpoint. NEVER use service-role key.
export async function verifyWithSupabaseAuth(jwt, {url=process.env.SUPABASE_URL, publishableKey=process.env.SUPABASE_PUBLISHABLE_KEY, fetchImpl=fetch}={}) {
  if (!url || !publishableKey || !/^https:\/\//.test(url)) throw new Error('AUTH_NOT_CONFIGURED');
  const base = new URL(url);
  if (base.protocol !== 'https:' || base.username || base.password || base.search || base.hash || base.pathname !== '/') throw new Error('AUTH_NOT_CONFIGURED');
  const endpoint = new URL('/auth/v1/user', base);
  const r = await fetchImpl(endpoint, {method:'GET',headers:{authorization:`Bearer ${jwt}`,apikey:publishableKey},cache:'no-store',signal:AbortSignal.timeout(5000)});
  if (!r.ok) throw new Error('AUTH_FAILED');
  const body = await r.text();
  if (body.length > 8192) throw new Error('AUTH_RESPONSE_TOO_LARGE');
  const user = JSON.parse(body);
  if (!user || typeof user.id !== 'string') throw new Error('AUTH_INVALID_RESPONSE');
  return {id:user.id};
}
