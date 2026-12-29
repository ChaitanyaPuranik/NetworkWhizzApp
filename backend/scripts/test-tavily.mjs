// Quick check of Tavily's event results.
// Run from the project folder: node --env-file=.env scripts/test-tavily.mjs

const KEY = process.env.TAVILY_API_KEY;
if (!KEY) throw new Error('TAVILY_API_KEY is missing. Add it to .env.');

async function tavily(endpoint, body) {
  const res = await fetch(`https://api.tavily.com/${endpoint}`, {
    method: 'POST',
    headers: {
      Authorization: `Bearer ${KEY}`,
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(body),
  });
  if (!res.ok) throw new Error(`${endpoint} failed: ${res.status} ${await res.text()}`);
  return res.json();
}

// 1. Find candidate event pages
const search = await tavily('search', {
  query: 'upcoming fintech networking events in Toronto 2027',
  search_depth: 'basic',
  max_results: 10,
  country: 'canada',
  exclude_domains: ['linkedin.com'],
});

for (const r of search.results) console.log(r.score.toFixed(2), r.title, r.url);

// 2. Get the page text for the top 5
const urls = search.results.slice(0, 5).map((r) => r.url);
if (urls.length) {
  const pages = await tavily('extract', { urls, format: 'markdown' });
  for (const p of pages.results) {
    console.log('\n---', p.url, '---\n', p.raw_content.slice(0, 800));
  }
  console.log('\nFailed:', pages.failed_results);
}
