<template>
  <div class="pie-chart-wrapper">
    <Pie
      v-if="chartData"
      :data="chartData"
      :options="chartOptions"
      @click="handleChartClick"
    />
    <div v-else class="no-data">
      <p>No data available</p>
    </div>
  </div>
</template>

<script>
import { Pie } from 'vue-chartjs'
import {
  Chart as ChartJS,
  ArcElement,
  Tooltip,
  Legend
} from 'chart.js'

ChartJS.register(ArcElement, Tooltip, Legend)

export default {
  name: 'StatusPieChart',
  components: {
    Pie
  },
  props: {
    summary: {
      type: Object,
      default: null
    }
  },
  emits: ['filter-status'],
  computed: {
    chartData() {
      if (!this.summary || !this.summary.statuses) return null

      // Get status counts from the dynamic statuses object
      const statuses = this.summary.statuses
      const pending = statuses.pending || 0
      const processing = statuses.processing || 0
      const completed = statuses.completed || 0
      const failed = statuses.failed || 0

      return {
        labels: ['Pending', 'Processing', 'Completed', 'Failed'],
        datasets: [
          {
            data: [pending, processing, completed, failed],
            backgroundColor: [
              '#17a2b8', // Cyan for pending
              '#ffc107', // Yellow for processing
              '#28a745', // Green for completed
              '#dc3545'  // Red for failed
            ],
            borderColor: [
              '#138496',
              '#ffb300',
              '#218838',
              '#c82333'
            ],
            borderWidth: 2,
            hoverOffset: 10
          }
        ]
      }
    },
    chartOptions() {
      return {
        responsive: true,
        maintainAspectRatio: true,
        plugins: {
          legend: {
            position: 'bottom',
            labels: {
              padding: 20,
              font: {
                size: 14,
                weight: '600'
              },
              generateLabels: (chart) => {
                const data = chart.data
                if (data.labels.length && data.datasets.length) {
                  return data.labels.map((label, i) => {
                    const value = data.datasets[0].data[i]
                    const total = data.datasets[0].data.reduce((a, b) => a + b, 0)
                    const percentage = total > 0 ? ((value / total) * 100).toFixed(1) : 0
                    return {
                      text: `${label}: ${value} (${percentage}%)`,
                      fillStyle: data.datasets[0].backgroundColor[i],
                      hidden: false,
                      index: i
                    }
                  })
                }
                return []
              }
            }
          },
          tooltip: {
            callbacks: {
              label: (context) => {
                const label = context.label || ''
                const value = context.parsed || 0
                const total = context.dataset.data.reduce((a, b) => a + b, 0)
                const percentage = total > 0 ? ((value / total) * 100).toFixed(1) : 0
                return `${label}: ${value} folders (${percentage}%)`
              }
            }
          }
        },
        onClick: (event, activeElements) => {
          if (activeElements.length > 0) {
            const index = activeElements[0].index
            const statusMap = ['pending', 'processing', 'completed', 'failed']
            this.$emit('filter-status', statusMap[index])
          }
        }
      }
    }
  },
  methods: {
    handleChartClick(event) {
      // Click handling is done in chartOptions.onClick
    }
  }
}
</script>

<style scoped>
.pie-chart-wrapper {
  width: 100%;
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
}

.no-data {
  text-align: center;
  color: #6c757d;
  padding: 40px;
}
</style>
