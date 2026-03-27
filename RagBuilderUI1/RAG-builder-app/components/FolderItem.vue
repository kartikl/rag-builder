<template>
  <div class="folder-item" :class="folder.status">
    <div class="folder-header">
      <div class="folder-name">{{ folder.folder_name }}</div>
      <div v-if="showProgress" class="progress-percentage">
        {{ progressPercentage }}%
      </div>
    </div>
    
    <!-- Progress bar for processing folders -->
    <div v-if="showProgress" class="progress-bar-container">
      <div class="progress-bar" :style="{ width: progressPercentage + '%' }">
        <span class="progress-text" v-if="progressPercentage > 10">
          {{ folder.last_chunk_uploaded + 1 }} / {{ folder.chunks_count }}
        </span>
      </div>
      <span class="progress-text-outside" v-if="progressPercentage <= 10">
        {{ folder.last_chunk_uploaded + 1 }} / {{ folder.chunks_count }}
      </span>
    </div>

    <div class="folder-details">
      <div class="folder-detail">
        <span class="status-badge" :class="folder.status">
          {{ folder.status }}
        </span>
      </div>
      <div class="folder-detail">
        📦 <strong>{{ folder.chunks_count }}</strong> chunks
      </div>
      <div class="folder-detail">
        📄 <strong>{{ folder.files_count }}</strong> files
      </div>
      <div v-if="folder.started_at" class="folder-detail">
        🕐 Started: <strong>{{ formatDate(folder.started_at) }}</strong>
      </div>
      <div v-if="folder.completed_at" class="folder-detail">
        ✅ Completed: <strong>{{ formatDate(folder.completed_at) }}</strong>
      </div>
    </div>
    <div v-if="folder.error_message" class="folder-error">
      <strong>Error:</strong> {{ folder.error_message }}
    </div>
  </div>
</template>

<script>
export default {
  name: 'FolderItem',
  props: {
    folder: {
      type: Object,
      required: true
    }
  },
  computed: {
    showProgress() {
      // Show progress bar if folder is processing and has chunks
      return this.folder.status === 'processing' && 
             this.folder.chunks_count > 0 &&
             this.folder.last_chunk_uploaded !== null
    },
    progressPercentage() {
      if (!this.folder.chunks_count || this.folder.chunks_count === 0) {
        return 0
      }
      // last_chunk_uploaded is 0-indexed, so we add 1 to get the count of uploaded chunks
      const uploadedChunks = (this.folder.last_chunk_uploaded ?? -1) + 1
      const percentage = (uploadedChunks / this.folder.chunks_count) * 100
      return Math.min(100, Math.max(0, Math.round(percentage)))
    }
  },
  methods: {
    formatDate(dateString) {
      if (!dateString) return 'N/A'
      const date = new Date(dateString)
      return date.toLocaleString('en-US', {
        month: 'short',
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit'
      })
    }
  }
}
</script>

<style scoped>
.folder-item {
  padding: 16px;
  border-radius: 8px;
  margin-bottom: 12px;
  background: white;
  border: 2px solid #e0e0e0;
  transition: all 0.3s ease;
}

.folder-item:hover {
  border-color: #2196f3;
  box-shadow: 0 2px 8px rgba(0,0,0,0.1);
}

.folder-item.processing {
  border-left: 4px solid #ffc107;
  background: #fffbf0;
}

.folder-item.completed {
  border-left: 4px solid #28a745;
  background: #f0fff4;
}

.folder-item.failed {
  border-left: 4px solid #dc3545;
  background: #fff5f5;
}

.folder-item.pending {
  border-left: 4px solid #17a2b8;
  background: #f0f9ff;
}

.folder-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
}

.folder-name {
  font-size: 1.1rem;
  font-weight: 600;
  color: #333;
  flex: 1;
}

.progress-percentage {
  font-size: 1.3rem;
  font-weight: 700;
  color: #2196f3;
  margin-left: 12px;
}

.progress-bar-container {
  position: relative;
  width: 100%;
  height: 32px;
  background: #e9ecef;
  border-radius: 16px;
  overflow: hidden;
  margin: 12px 0;
  box-shadow: inset 0 1px 3px rgba(0,0,0,0.1);
}

.progress-bar {
  height: 100%;
  background: linear-gradient(90deg, #4CAF50 0%, #2196f3 100%);
  border-radius: 16px;
  transition: width 0.5s ease;
  display: flex;
  align-items: center;
  justify-content: center;
  position: relative;
}

.progress-text {
  color: white;
  font-weight: 600;
  font-size: 0.85rem;
  text-shadow: 0 1px 2px rgba(0,0,0,0.2);
}

.progress-text-outside {
  position: absolute;
  left: 12px;
  top: 50%;
  transform: translateY(-50%);
  color: #666;
  font-weight: 600;
  font-size: 0.85rem;
}

.folder-details {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  margin-top: 12px;
}

.folder-detail {
  font-size: 0.9rem;
  color: #666;
  display: flex;
  align-items: center;
  gap: 4px;
}

.status-badge {
  display: inline-block;
  padding: 4px 12px;
  border-radius: 12px;
  font-size: 0.75rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.5px;
}

.status-badge.pending {
  background: #d1ecf1;
  color: #0c5460;
}

.status-badge.processing {
  background: #fff3cd;
  color: #856404;
}

.status-badge.completed {
  background: #d4edda;
  color: #155724;
}

.status-badge.failed {
  background: #f8d7da;
  color: #721c24;
}

.folder-error {
  margin-top: 10px;
  padding: 10px;
  background: #f8d7da;
  color: #721c24;
  border-radius: 6px;
  font-size: 0.85rem;
  border: 1px solid #f5c6cb;
}

.folder-error strong {
  display: block;
  margin-bottom: 4px;
}
</style>
