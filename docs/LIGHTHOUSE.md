# Lighthouse: CSR vs SSR

Measurement of the two catalog pages (`/csr` and `/ssr`) served by the Node.js
Express/EJS/Tailwind frontend (`frontend/src/server.js` on port `3010`, backed by
FastAPI on port `8010`) with Lighthouse 12.8.2, mobile form factor, and
simulated "Fast 3G" throttling.

## Exact commands

Environment:
- Chrome: `HeadlessChrome/159.0.0.0` (Windows x64)
- Node `v22.18.0`, `npx` `10.9.3`

Start backend and frontend first (with clean SQLite DB):

```powershell
$env:APP_PORT="8010"
$env:LAB_DB_PATH="backend/data/lab_smoke.db"
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8010

# In a second terminal:
$env:FRONTEND_PORT="3010"
$env:BACKEND_URL="http://127.0.0.1:8010"
node frontend/src/server.js
```

Because `/csr` and `/ssr` require an authenticated session, pass the HttpOnly
`lab_token` cookie via `--extra-headers` (obtained from `POST /login` or
`POST /api/auth/login`):

```powershell
npx -y lighthouse http://127.0.0.1:3010/csr `
  --only-categories=performance `
  --form-factor=mobile `
  --screenEmulation.mobile `
  --throttling-method=simulate `
  --throttling.rttMs=150 `
  --throttling.throughputKbps=1638.4 `
  --throttling.cpuSlowdownMultiplier=4 `
  --extra-headers="C:\Users\Hype\AppData\Local\Temp\opencode\lh_headers.json" `
  --output=json --output-path="C:\Users\Hype\AppData\Local\Temp\opencode\lh_csr.json" `
  --chrome-flags="--headless=new --no-sandbox"
```

And the same with `/ssr` and `lh_ssr.json`:

```powershell
npx -y lighthouse http://127.0.0.1:3010/ssr `
  --only-categories=performance `
  --form-factor=mobile `
  --screenEmulation.mobile `
  --throttling-method=simulate `
  --throttling.rttMs=150 `
  --throttling.throughputKbps=1638.4 `
  --throttling.cpuSlowdownMultiplier=4 `
  --extra-headers="C:\Users\Hype\AppData\Local\Temp\opencode\lh_headers.json" `
  --output=json --output-path="C:\Users\Hype\AppData\Local\Temp\opencode\lh_ssr.json" `
  --chrome-flags="--headless=new --no-sandbox"
```

### Flags actually used

The three `--throttling.*` flags above match the Chrome "Fast 3G" simulated
profile: RTT 150 ms, throughput 1638.4 kbps, 4x CPU slowdown. Lighthouse's
derived `configSettings.throttling` values were `requestLatencyMs: 562.5`,
`downloadThroughputKbps: 1474.56`, `uploadThroughputKbps: 675`. Screen emulation
was mobile at `412x823`, DPR `1.75`. Both runs completed cleanly with 0 console
errors.

## Results

| Metric | `/csr` | `/ssr` |
|---|---|---|
| Performance score | 0.95 | 0.99 |
| FCP (First Contentful Paint) | 1509.56 ms (1.5 s) | 1512.84 ms (1.5 s) |
| LCP (Largest Contentful Paint) | 2034.56 ms (2.0 s) | 1737.84 ms (1.7 s) |
| CLS (Cumulative Layout Shift) | 0.123 | 0 |
| TBT (Total Blocking Time) | 0 ms | 0 ms |
| Speed Index | 1.5 s | 1.5 s |
| Time to Interactive | 2.0 s | 1.7 s |
| Network requests | 15 | 13 |

Raw values from `audits["first-contentful-paint"].numericValue`,
`audits["largest-contentful-paint"].numericValue`,
`audits["cumulative-layout-shift"].numericValue`,
`audits["total-blocking-time"].numericValue`, and
`categories.performance.score` of `lh_csr.json` and `lh_ssr.json`.

## Analysis

Both pages paint their initial shell at ~1.5 s under simulated Fast 3G
(`1509.56 ms` on `/csr` vs `1512.84 ms` on `/ssr`, within run-to-run noise).
The rendering difference shows up immediately after FCP:

- **LCP and TTI**: `/ssr` renders the catalog rows and tool images directly in
  the initial HTML document (`1737.84 ms` / `1.7 s`, 13 requests), whereas
  `/csr` must wait for `frontend/public/js/csr.js` to execute `fetch('/api/alat')`
  and then load the tool images (`2034.56 ms` / `2.0 s`, 15 requests).
- **CLS (Layout Shift)**: `/ssr` achieves `0` CLS because every card/row and
  image is already sized in the initial DOM. `/csr` incurs `0.123` CLS when the
  loading placeholder is replaced by the fetched catalog items.
- **Overall**: `/ssr` scores `0.99` compared to `0.95` on `/csr`, winning on
  LCP (~300 ms faster), visual stability (`0` vs `0.123` CLS), and fewer network
  requests.
