# Dashboard scripts

`test-browser.mjs` is an optional end-to-end test. It drives an installed Microsoft Edge with Playwright, blocks external requests, and answers API calls with mocked responses to check the integration.

```bash
cd dashboard
npm ci
npm start            # in one terminal
npm run test:e2e     # in another
```

Screenshots are written to `dashboard/test-results/`.
