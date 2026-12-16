# Study Buddy — Frontend

React 19 + Vite app for Hanggangdrawing Study Buddy, also packaged as an Android APK with Capacitor.

**Setup, environment variables, the API, and the APK build are documented in the [main README](../README.md).**

## Quick start

```bash
npm install
npm run dev        # http://localhost:5173
```

The app talks to `http://localhost:8000` by default. To use a different API:

```bash
VITE_API_URL=https://your-api.example.com npm run dev
```

## Scripts

| Command | What it does |
|---|---|
| `npm run dev` | Start the Vite dev server |
| `npm run build` | Production build to `dist/` (also what Capacitor packages) |
| `npm run lint` | Run ESLint |
| `npm run preview` | Serve the built `dist/` locally |

## Where things are

- `src/App.jsx` — routes and auth guards
- `src/screens/` — one folder per screen
- `src/components/` — shared UI and character widgets
- `src/lib/api.js` — API calls
- `src/data/seed.js` — mock data for screens not yet connected to the backend