# RAG Builder UI

Vue.js 3 application for monitoring RAG Builder folder processing states.

## Features

- 📊 **Real-time Status Dashboard** - Pie chart visualization of folder processing states
- ⚙️ **Processing Monitor** - Live view of folders currently being processed
- 🔍 **Interactive Filtering** - Click on pie chart segments to filter folders by status
- 🔄 **Auto-refresh** - Automatically updates every 10 seconds
- 📱 **Responsive Design** - Works on desktop, tablet, and mobile devices

## Prerequisites

- Node.js (v16 or higher)
- npm or yarn
- RAG Builder API running on `http://localhost:8080`

## Installation

1. Navigate to the UI directory:
```bash
cd RagBuilderUI
```

2. Install dependencies:
```bash
npm install
```

## Development

Start the development server:
```bash
npm run dev
```

The application will be available at `http://localhost:3000`

## Build for Production

Build the application:
```bash
npm run build
```

Preview the production build:
```bash
npm run preview
```

## Project Structure

```
RagBuilderUI/
├── RAG-builder-app/
│   ├── components/
│   │   ├── FolderItem.vue        # Folder list item component
│   │   └── StatusPieChart.vue    # Pie chart component
│   ├── services/
│   │   └── api.js                # API client service
│   ├── App.vue                   # Main application component
│   ├── main.js                   # Application entry point
│   └── style.css                 # Global styles
├── index.html
├── vite.config.js
└── package.json
```

## API Endpoints Used

- `GET /folders/summary` - Get status summary (total, processing, completed, failed)
- `GET /folders?status={status}` - Get folders filtered by status
- `GET /folders/{folder_name}` - Get specific folder details

## Features Overview

### Status Distribution Widget
- Displays a pie chart showing the distribution of folders by status
- Click on any segment to filter and view folders with that status
- Shows percentage and count for each status

### Processing Folders Widget
- Shows real-time list of folders currently being processed
- Displays chunk count, file count, and progress information
- Updates automatically every 10 seconds

### Filtered Results
- Appears when you click on a pie chart segment
- Shows all folders matching the selected status
- Provides a "Clear Filter" button to reset the view

## Customization

### Change API URL
Edit `vite.config.js` to change the API proxy target:
```javascript
proxy: {
  '/api': {
    target: 'http://your-api-url:port',
    changeOrigin: true,
    rewrite: (path) => path.replace(/^\/api/, '')
  }
}
```

### Change Auto-refresh Interval
Edit `RAG-builder-app/App.vue` and modify the interval (in milliseconds):
```javascript
// Auto-refresh every 10 seconds
refreshInterval = setInterval(loadData, 10000)
```

### Customize Colors
Edit `RAG-builder-app/style.css` to change color schemes and styling.

## Technologies Used

- **Vue.js 3** - Progressive JavaScript framework
- **Vite** - Next generation frontend tooling
- **Chart.js** - Simple yet flexible JavaScript charting
- **vue-chartjs** - Vue.js wrapper for Chart.js
- **Axios** - Promise-based HTTP client

## Troubleshooting

### API Connection Issues
- Ensure the RAG Builder API is running on `http://localhost:8080`
- Check browser console for CORS errors
- Verify the proxy configuration in `vite.config.js`

### Chart Not Displaying
- Check if data is being fetched correctly in browser DevTools
- Verify the API response format matches expected structure
- Clear browser cache and reload

## License

This project is part of the RAG Builder application suite.
