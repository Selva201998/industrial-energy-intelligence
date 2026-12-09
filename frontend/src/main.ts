import '../style.css'
import Chart from 'chart.js/auto';

// DOM Elements
const chatForm = document.getElementById('chatForm') as HTMLFormElement;
const messageInput = document.getElementById('messageInput') as HTMLInputElement;
const chatHistory = document.getElementById('chatHistory') as HTMLDivElement;
const typingIndicator = document.getElementById('typingIndicator') as HTMLDivElement;

// API Configuration
// Points to the FastAPI server running locally
const API_URL = 'http://localhost:8000/api/chat';

// Render a new message bubble to the DOM
function appendMessage(text: string, sender: 'user' | 'ai') {
  const messageDiv = document.createElement('div');
  messageDiv.className = `message ${sender}-message`;
  
  const avatar = document.createElement('div');
  avatar.className = 'avatar';
  avatar.textContent = sender === 'user' ? 'U' : 'E';
  
  const bubble = document.createElement('div');
  bubble.className = 'bubble';
  bubble.textContent = text;
  
  messageDiv.appendChild(avatar);
  messageDiv.appendChild(bubble);
  chatHistory.appendChild(messageDiv);
  
  // Auto-scroll to bottom
  chatHistory.scrollTop = chatHistory.scrollHeight;
}

// Handle form submission
chatForm.addEventListener('submit', async (e) => {
  e.preventDefault();
  
  const message = messageInput.value.trim();
  if (!message) return;
  
  // 1. Add user message to UI
  appendMessage(message, 'user');
  messageInput.value = '';
  
  // 2. Show loading state
  typingIndicator.classList.remove('hidden');
  
  // 3. Send to Python Backend
  try {
    const response = await fetch(API_URL, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ message })
    });
    
    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`);
    }
    
    const data = await response.json();
    
    // 4. Hide loading and show AI response
    typingIndicator.classList.add('hidden');
    appendMessage(data.response, 'ai');
    
  } catch (error) {
    typingIndicator.classList.add('hidden');
    console.error("Error communicating with backend:", error);
    appendMessage("Sorry, I couldn't reach the backend server. Make sure the FastAPI python server is running on port 8000.", 'ai');
  }
});


// --- Dashboard & Navigation Logic ---

const chatViewMenu = document.getElementById('chatViewMenu') as HTMLAnchorElement;
const dashboardMenu = document.getElementById('dashboardMenu') as HTMLAnchorElement;
const chatView = document.getElementById('chatView') as HTMLDivElement;
const dashboardView = document.getElementById('dashboardView') as HTMLDivElement;
const periodSelector = document.getElementById('periodSelector') as HTMLDivElement;

let consumptionChart: Chart | null = null;
let currentDays = 30; // Default to 1M (full dataset)

// Handle Navigation Clicks
chatViewMenu?.addEventListener('click', (e) => {
  e.preventDefault();
  chatViewMenu.classList.add('active');
  dashboardMenu.classList.remove('active');
  
  chatView.classList.remove('hidden');
  dashboardView.classList.add('hidden');
});

dashboardMenu?.addEventListener('click', async (e) => {
  e.preventDefault();
  dashboardMenu.classList.add('active');
  chatViewMenu.classList.remove('active');
  
  chatView.classList.add('hidden');
  dashboardView.classList.remove('hidden');
  
  // Render chart if it hasn't been rendered yet
  if (!consumptionChart) {
    await renderChart(currentDays);
  }
});

// Handle Period Button Clicks (7D / 14D / 1M / All)
periodSelector?.addEventListener('click', async (e) => {
  const btn = (e.target as HTMLElement).closest('.period-btn') as HTMLButtonElement;
  if (!btn) return;
  
  // Update active state
  periodSelector.querySelectorAll('.period-btn').forEach(b => b.classList.remove('active'));
  btn.classList.add('active');
  
  // Parse the new day value (0 = All data)
  const days = parseInt(btn.dataset.days ?? '30', 10);
  currentDays = days;
  
  // Destroy old chart and redraw with new period
  if (consumptionChart) {
    consumptionChart.destroy();
    consumptionChart = null;
  }
  await renderChart(days);
});

async function renderChart(days: number = 30) {
  console.log('renderChart called with days:', days);
  try {
    // days=0 means "All" — use a large number to get everything from the backend
    const daysParam = days === 0 ? 9999 : days;
    const response = await fetch(`http://localhost:8000/api/data?days=${daysParam}`);
    const data = await response.json();
    console.log('Data loaded:', data.values?.length, 'points');
    
    if (data.error) {
      console.error("Error fetching chart data:", data.error);
      return;
    }
    
    const ctx = document.getElementById('consumptionChart') as HTMLCanvasElement;
    
    Chart.defaults.color = '#94a3b8';
    Chart.defaults.font.family = 'Inter';
    
    consumptionChart = new Chart(ctx, {
      type: 'line',
      data: {
        labels: data.labels,
        datasets: [{
          label: 'Power Consumption (kW)',
          data: data.values,
          borderColor: '#3b82f6',
          backgroundColor: 'rgba(59, 130, 246, 0.1)',
          borderWidth: 2,
          pointRadius: 0,
          pointHitRadius: 10,
          fill: true,
          tension: 0.4
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: {
            display: false
          },
          tooltip: {
            mode: 'index',
            intersect: false,
            backgroundColor: 'rgba(19, 27, 43, 0.9)',
            titleColor: '#f8fafc',
            bodyColor: '#60a5fa',
            borderColor: 'rgba(255, 255, 255, 0.1)',
            borderWidth: 1,
            padding: 10
          }
        },
        scales: {
          x: {
            grid: {
              color: 'rgba(255, 255, 255, 0.05)'
            },
            ticks: {
              maxTicksLimit: 10
            }
          },
          y: {
            grid: {
              color: 'rgba(255, 255, 255, 0.05)'
            },
            beginAtZero: true
          }
        }
      }
    });
  } catch (error) {
    console.error("Failed to render chart:", error);
  }
}

