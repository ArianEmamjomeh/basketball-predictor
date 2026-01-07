import { useState, useEffect } from 'react'
import axios from 'axios'
import './App.css'

function App() {
  const [predictions, setPredictions] = useState([])
  const [results, setResults] = useState([])
  const [resultsAccuracy, setResultsAccuracy] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [modelStats, setModelStats] = useState(null)
  const [view, setView] = useState('today') // 'today', 'upcoming', or 'results'

  useEffect(() => {
    // Clear previous data when switching views to prevent showing wrong data
    if (view === 'results') {
      setPredictions([]) // Clear predictions when showing results
      fetchResults()
    } else {
      setResults([]) // Clear results when showing predictions
      fetchPredictions()
    }
    fetchModelStats()
  }, [view])

  const fetchPredictions = async () => {
    setLoading(true)
    setError(null)
    try {
      const endpoint = view === 'today' ? '/api/predictions/today' : '/api/predictions/upcoming'
      const response = await axios.get(endpoint)
      setPredictions(response.data.predictions || [])
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to fetch predictions')
      console.error('Error fetching predictions:', err)
    } finally {
      setLoading(false)
    }
  }

  const fetchResults = async () => {
    setLoading(true)
    setError(null)
    try {
      const response = await axios.get('/api/predictions/results?limit=50')
      setResults(response.data.results || [])
      setResultsAccuracy(response.data.accuracy)
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to fetch results')
      console.error('Error fetching results:', err)
    } finally {
      setLoading(false)
    }
  }

  const fetchModelStats = async () => {
    try {
      const response = await axios.get('/api/model/stats')
      setModelStats(response.data)
    } catch (err) {
      console.error('Error fetching model stats:', err)
    }
  }

  const formatProbability = (prob) => {
    return (prob * 100).toFixed(1) + '%'
  }

  const formatDate = (dateStr) => {
    const date = new Date(dateStr)
    return date.toLocaleDateString('en-US', {
      weekday: 'short',
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    })
  }

  return (
    <div className="app">
      <header className="header">
        <h1>NBA Game Predictor</h1>
        <p>AI-powered predictions for NBA games</p>
      </header>

      {modelStats && (
        <div className="model-stats">
          <div className="stat">
            <span className="stat-label">Model:</span>
            <span className="stat-value">{modelStats.model.model_name}</span>
          </div>
          <div className="stat">
            <span className="stat-label">Accuracy:</span>
            <span className="stat-value">{formatProbability(modelStats.model.accuracy)}</span>
          </div>
        </div>
      )}

      <div className="view-toggle">
        <button
          className={view === 'today' ? 'active' : ''}
          onClick={() => setView('today')}
        >
          Today's Games
        </button>
        <button
          className={view === 'upcoming' ? 'active' : ''}
          onClick={() => setView('upcoming')}
        >
          Upcoming Games
        </button>
        <button
          className={view === 'results' ? 'active' : ''}
          onClick={() => setView('results')}
        >
          Past Results
        </button>
      </div>

      <div className="predictions-container">
        {loading && <div className="loading">Loading predictions...</div>}

        {error && (
          <div className="error">
            <p>{error}</p>
            <p className="error-hint">
              Make sure the backend is running and the model is trained.
            </p>
          </div>
        )}

        {!loading && !error && view !== 'results' && predictions.length === 0 && (
          <div className="no-games">
            <p>🏀 No games scheduled for this period.</p>
            <div className="info">
              <p>The database contains historical games from previous seasons.</p>
              <p>To see predictions for upcoming games, you'll need to:</p>
              <p>1. Update the data collection script to fetch future games</p>
              <p>2. Or wait for the NBA season to start</p>
            </div>
          </div>
        )}

        {!loading && !error && view !== 'results' && predictions.length > 0 && (
          <div className="predictions-grid">
            {predictions.map((pred, index) => (
              <div key={index} className="game-card">
                <div className="game-date">{formatDate(pred.game_date)}</div>

                <div className="matchup">
                  <div className="team away-team">
                    <div className="team-name">{pred.away_team.abbrev}</div>
                    <div className="team-full-name">{pred.away_team.name}</div>
                    <div className="probability">
                      {formatProbability(pred.prediction.away_win_probability)}
                    </div>
                  </div>

                  <div className="vs">@</div>

                  <div className="team home-team">
                    <div className="team-name">{pred.home_team.abbrev}</div>
                    <div className="team-full-name">{pred.home_team.name}</div>
                    <div className="probability">
                      {formatProbability(pred.prediction.home_win_probability)}
                    </div>
                  </div>
                </div>

                <div className="prediction-result">
                  <div className="predicted-winner">
                    Predicted Winner: <strong>{pred.prediction.predicted_winner}</strong>
                  </div>
                  <div className="confidence">
                    Confidence: {formatProbability(pred.prediction.confidence)}
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}

        {!loading && !error && view === 'results' && resultsAccuracy !== null && (
          <div className="results-summary">
            <h2>Model Performance on Past Games</h2>
            <div className="accuracy-display">
              Accuracy: <strong>{formatProbability(resultsAccuracy)}</strong>
              <span className="accuracy-detail"> ({results.filter(r => r.is_correct).length} correct out of {results.length})</span>
            </div>
          </div>
        )}

        {!loading && !error && view === 'results' && results.length > 0 && (
          <div className="predictions-grid">
            {results.map((result, index) => (
              <div key={index} className={`game-card result-card ${result.is_correct ? 'correct' : 'incorrect'}`}>
                <div className="game-date">{formatDate(result.game_date)}</div>

                <div className="matchup">
                  <div className="team away-team">
                    <div className="team-name">{result.away_team.abbrev}</div>
                    <div className="team-full-name">{result.away_team.name}</div>
                    <div className="score">{result.away_team.score}</div>
                  </div>

                  <div className="vs">@</div>

                  <div className="team home-team">
                    <div className="team-name">{result.home_team.abbrev}</div>
                    <div className="team-full-name">{result.home_team.name}</div>
                    <div className="score">{result.home_team.score}</div>
                  </div>
                </div>

                <div className="prediction-result">
                  <div className="actual-winner">
                    Actual Winner: <strong>{result.actual_winner}</strong>
                  </div>
                  <div className="predicted-winner">
                    Predicted: <strong>{result.predicted_winner}</strong> ({formatProbability(result.confidence)})
                  </div>
                  <div className={`result-badge ${result.is_correct ? 'correct-badge' : 'incorrect-badge'}`}>
                    {result.is_correct ? '✓ Correct' : '✗ Incorrect'}
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      <footer className="footer">
        <p>Predictions are for entertainment purposes only</p>
      </footer>
    </div>
  )
}

export default App
