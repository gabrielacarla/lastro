# Lastro | Frontend

Web interface for Lastro, an asset investigation and reconciliation system. The frontend displays findings identified during the analysis of inconsistencies between asset records and data sources.

## Technologies

- React
- TypeScript
- Vite

## Structure

- src/components/: reusable interface components.
- src/i18n/: Brazilian Portuguese and English translations.
- src/App.tsx: main application structure and API integration.
- src/App.css and src/index.css: interface styles.

## Requirements

- Node.js
- npm
- Lastro API available at http://localhost:8000.

## Development

Install dependencies with
`npm install`.

Start the development server with
`npm run dev`.

By default, Vite serves the interface at http://localhost:5173.

## API Integration

The frontend consumes the FastAPI backend through the GET /findings endpoint.

During development, the Vite proxy forwards requests to http://localhost:8000.

The interface handles loading, error, empty, and findings list states based on the API response.

## Validation

Run
`npm run lint` to check the code.

Run
`npm run build` to generate the production build.