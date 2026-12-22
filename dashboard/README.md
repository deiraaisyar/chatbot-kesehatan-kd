# Dashboard

Static web dashboard ("Kartu Risiko Pi"): a form for the 12 health values, the result card, a question-and-answer chat about the card, and connection settings for the Raspberry Pi. Plain HTML, CSS and JavaScript with no framework. Fonts, icons and scripts are served locally, so it works offline. The interface text is in Indonesian.

## Folders

| Path | Contents |
|---|---|
| `src/` | Source: `index.html`, `styles.css`, `app.js` (state and screens), `api.js` (API client), `form.js`, `assessment.js`, `result.js`, `dom.js`, `demo.js` (demo mode with example data), `assets/` (fonts and icons) |
| `dist/` | Build output, committed so the API can serve it without Node.js. `build.mjs` copies `src/` to `dist/` |
| `test/` | Contract tests, see [`test/README.md`](test/README.md) |
| `scripts/` | Optional browser test, see [`scripts/README.md`](scripts/README.md) |
| `server.mjs` | Small local server for development (port 4173) |

## Run on a laptop

Needs Node.js 20.3 or newer. No packages have to be installed. From this folder:

```bash
npm run build
npm start
```

Open `http://127.0.0.1:4173/` in Edge or Chrome. Stop the server with `Ctrl+C`. Set `PROTOTYPE_PORT` to use another port. On Windows PowerShell use `npm.cmd` instead of `npm`.

The dashboard opens in **demo mode** with example data that has two optional values left empty. Choose a scenario ("Risiko rendah", "Data opsional kosong" or "Peringatan tekanan darah"), press "Isi contoh" (fill example) and "Hitung risiko" (calculate risk). Demo answers come from the chosen example. For results based on other values, connect the real API.

## Connect to the Raspberry Pi API

1. Open "Pengaturan" (settings), choose **Raspberry Pi**, enter the API address and the bearer token, and press "Tes koneksi" (test connection). When FastAPI serves the dashboard itself on port `8000`, the address defaults to the page origin; `192.168.50.2:8000` is only a fallback for the development server.
2. The dashboard reads `/v1/health` and `/v1/meta` to decide whether assessment and chat are ready. If the chat model is down, the result card still works and the chat shows that it is unavailable.
3. On the result card, pick a suggested question or type your own. The dashboard keeps one chat session per card and sends its `session_id` with each question, up to five replies; "Sesi baru" (new session) starts over. Whether the model sees the earlier turns depends on `CHAT_MULTI_TURN` in the API (see [`../app/README.md`](../app/README.md)).
4. If the dashboard runs on a laptop and the Pi has another address, configure CORS in FastAPI for exactly `http://127.0.0.1:4173`. Allow `GET`, `POST` and the headers `Authorization`, `Content-Type` and `X-Client-Version`, and expose `Retry-After` and `X-Request-ID` if the API uses them.

For a single-origin deployment on an offline network, FastAPI serves `dist/` at `/`, registered after the `/v1/...` routes. Open `http://<Pi-IP>:8000/` and use the same address in the settings. Node.js is needed only to rebuild `dist/` and to run the local development server.

The address and the chosen mode are stored in the browser. The token, the health values, the card and the conversation stay in the memory of the tab, so after a reload the token has to be entered again.

## Tests

```bash
npm test
```

The optional browser test is described in [`scripts/README.md`](scripts/README.md).
