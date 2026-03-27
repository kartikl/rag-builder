<template>
  <div id="app">
    <!-- Header -->
    <header class="header">
      <h1>📊 RAG Builder - Folder Processing Monitor</h1>
      <p>Real-time monitoring of folder processing states</p>
    </header>

    <!-- Main Dashboard -->
    <div class="dashboard">
      <!-- Pie Chart Widget -->
      <div class="widget">
        <h2 class="widget-title">
          <span class="widget-icon">📈</span>
          Status Distribution
        </h2>
        <div v-if="loading" class="loading">
          <div class="loading-spinner"></div>
          <p>Loading data...</p>
        </div>
        <div v-else-if="error" class="error">
          <strong>Error:</strong> {{ error }}
        </div>
        <div v-else class="chart-container">
          <StatusPieChart 
            :summary="summary" 
            @filter-status="handleFilterStatus"
          />
        </div>
      </div>

      <!-- Processing Folders Widget -->
      <div class="widget">
        <h2 class="widget-title">
          <span class="widget-icon">⚙️</span>
          Processing Folders ({{ processingFolders.length }})
        </h2>
        <div v-if="loading" class="loading">
          <div class="loading-spinner"></div>
          <p>Loading folders...</p>
        </div>
        <div v-else-if="processingFolders.length === 0" class="empty-state">
          <div class="empty-state-icon">📁</div>
          <p>No folders currently processing</p>
        </div>
        <div v-else class="folder-list">
          <FolderItem 
            v-for="folder in processingFolders" 
            :key="folder.id" 
            :folder="folder" 
          />
        </div>
      </div>
    </div>

    <!-- Filtered Results (shown when pie chart is clicked) -->
    <div v-if="filteredStatus" class="widget filtered-results">
      <div class="filter-header">
        <h2 class="widget-title">
          <span class="widget-icon">🔍</span>
          {{ filteredStatus.charAt(0).toUpperCase() + filteredStatus.slice(1) }} Folders ({{ filteredFolders.length }})
        </h2>
        <button class="clear-filter-btn" @click="clearFilter">
          Clear Filter
        </button>
      </div>
      <div v-if="filteredFolders.length === 0" class="empty-state">
        <div class="empty-state-icon">📁</div>
        <p>No folders found with status: {{ filteredStatus }}</p>
      </div>
      <div v-else class="folder-list">
        <FolderItem 
          v-for="folder in filteredFolders" 
          :key="folder.id" 
          :folder="folder" 
        />
      </div>
    </div>

    <!-- Auto-refresh Indicator -->
    <div class="refresh-indicator">
      <div class="refresh-dot"></div>
      <span>Auto-refreshing every 30s</span>
    </div>
  </div>
</template>

<script>
import { ref, onMounted, onUnmounted } from 'vue'
import StatusPieChart from './components/StatusPieChart.vue'
import FolderItem from './components/FolderItem.vue'
import { fetchSummary, fetchFolders } from './services/api'

export default {
  name: 'App',
  components: {
    StatusPieChart,
    FolderItem
  },
  setup() {
    const summary = ref(null)
    const processingFolders = ref([])
    const filteredFolders = ref([])
    const filteredStatus = ref(null)
    const loading = ref(true)
    const error = ref(null)
    let refreshInterval = null

    const loadData = async () => {
      try {
        loading.value = true
        error.value = null

        // Fetch summary data
        const summaryData = await fetchSummary()
        summary.value = summaryData

        // Fetch processing folders
        const processingData = await fetchFolders('processing')
        processingFolders.value = processingData.states

        // If there's a filter active, refresh filtered data
        if (filteredStatus.value) {
          const filteredData = await fetchFolders(filteredStatus.value)
          filteredFolders.value = filteredData.states
        }

        loading.value = false
      } catch (err) {
        const errorMsg = err.message || 'Failed to load data'
        error.value = `${errorMsg}. Please ensure the API server is running on http://localhost:8080`
        loading.value = false
        console.error('Error loading data:', err)
        console.error('Error details:', {
          message: err.message,
          stack: err.stack,
          response: err.response
        })
      }
    }

    const handleFilterStatus = async (status) => {
      filteredStatus.value = status
      try {
        const data = await fetchFolders(status)
        filteredFolders.value = data.states
      } catch (err) {
        error.value = err.message || 'Failed to load filtered data'
        console.error('Error loading filtered data:', err)
      }
    }

    const clearFilter = () => {
      filteredStatus.value = null
      filteredFolders.value = []
    }

    onMounted(() => {
      loadData()
      // Auto-refresh every 30 seconds
      refreshInterval = setInterval(loadData, 30000)
    })

    onUnmounted(() => {
      if (refreshInterval) {
        clearInterval(refreshInterval)
      }
    })

    return {
      summary,
      processingFolders,
      filteredFolders,
      filteredStatus,
      loading,
      error,
      handleFilterStatus,
      clearFilter
    }
  }
}
</script>
