# ShockLensUI

Frontend for the ShockLens market-impact dashboard.

## Stack

- React
- TypeScript
- Vite
- Custom SVG/HTML data visualizations

## Run

From inside [ShockLensUI](/Users/mohit/Desktop/Datathon_Project/ShockLensUI):

```bash
npm install
npm run dev
```

If your backend is running on a different host or port, set:

```bash
export VITE_API_BASE_URL=http://127.0.0.1:8000
```

## Notes

- The current build uses polished mock data so the product is presentation-ready before wiring live backend data.
- The component structure is modular, so you can later replace the mock data layer with API calls from the backend endpoints.
- Main dashboard source lives in [src/App.tsx](/Users/mohit/Desktop/Datathon_Project/ShockLensUI/src/App.tsx).
