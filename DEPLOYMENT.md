# Deployment Guide

This guide explains how to deploy the NBA Game Predictor application to production.

## Prerequisites

- Git repository pushed to GitHub
- Trained ML model (run `python -m app.train_model` locally first)
- Historical data collected (run `python -m app.collect_data` locally first)

## Backend Deployment (Render)

### Option 1: Using Render Dashboard

1. Go to [https://render.com](https://render.com) and sign up/login
2. Click "New +" and select "Web Service"
3. Connect your GitHub repository
4. Configure the service:
   - **Name**: nba-predictor-api
   - **Region**: Choose closest to your users
   - **Branch**: main
   - **Root Directory**: backend
   - **Runtime**: Python 3
   - **Build Command**: `pip install -r requirements.txt && python -m app.models`
   - **Start Command**: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
   - **Instance Type**: Free (or paid for better performance)

5. Add environment variables (if needed):
   - `PYTHON_VERSION`: 3.11.0

6. Click "Create Web Service"

### Option 2: Using render.yaml

1. Push `render.yaml` to your repository
2. In Render dashboard, select "New +" → "Blueprint"
3. Connect your repository
4. Render will automatically detect and deploy using the configuration

### Important Notes for Backend

- You need to upload your trained model and database to Render:
  - Option 1: Include them in your git repository (if small enough)
  - Option 2: Use Render Disk storage (paid feature)
  - Option 3: Store model in cloud storage (S3, Google Cloud Storage)

- For production, you'll need to:
  - Set up automatic data collection (cron job or scheduled task)
  - Implement model retraining pipeline
  - Use PostgreSQL instead of SQLite for better performance

## Frontend Deployment (Vercel)

### Steps:

1. Go to [https://vercel.com](https://vercel.com) and sign up/login
2. Click "Add New Project"
3. Import your GitHub repository
4. Configure the project:
   - **Framework Preset**: Vite
   - **Root Directory**: frontend
   - **Build Command**: `npm run build`
   - **Output Directory**: dist
   - **Install Command**: `npm install`

5. Add environment variable:
   - **Name**: `VITE_API_URL`
   - **Value**: Your Render backend URL (e.g., `https://nba-predictor-api.onrender.com`)

6. Click "Deploy"

### Update Frontend to Use Environment Variable

In `frontend/src/App.jsx`, update axios calls to use:

```javascript
const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'

// Then in your fetch functions:
axios.get(`${API_URL}/api/predictions/today`)
```

## Alternative Deployment Options

### Backend Alternatives:
- **Railway**: Similar to Render, easy Python deployment
- **Heroku**: Classic PaaS (requires paid plan now)
- **AWS EC2**: More control, requires more setup
- **Google Cloud Run**: Serverless container deployment
- **DigitalOcean App Platform**: Similar to Render

### Frontend Alternatives:
- **Netlify**: Similar to Vercel
- **GitHub Pages**: Free for static sites
- **AWS S3 + CloudFront**: Highly scalable
- **Firebase Hosting**: Google's hosting solution

## Post-Deployment

### 1. Update CORS Settings

In `backend/app/main.py`, update CORS origins to your frontend URL:

```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://your-app.vercel.app",
        "http://localhost:5173"  # Keep for local development
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

### 2. Set Up Data Collection

Create a scheduled task to collect new data daily:
- Render: Use Render Cron Jobs
- Heroku: Use Heroku Scheduler
- Railway: Use Railway Cron
- Or use external services like GitHub Actions

### 3. Model Retraining

Set up weekly/monthly model retraining:
- Store training logs
- Monitor model performance
- Automatically deploy updated models

### 4. Monitoring

Set up monitoring for:
- API uptime
- Prediction accuracy
- Error rates
- Response times

Recommended tools:
- Sentry (error tracking)
- Datadog (performance monitoring)
- Better Uptime (uptime monitoring)

## Troubleshooting

### Backend Issues:

**Model not found error:**
- Make sure you've uploaded the trained model file
- Check that the model path is correct in production

**Database errors:**
- SQLite may have issues on some platforms
- Consider upgrading to PostgreSQL for production

**API rate limiting:**
- NBA API may rate limit requests
- Implement caching and request throttling

### Frontend Issues:

**Can't connect to backend:**
- Verify CORS settings
- Check that API_URL environment variable is set correctly
- Ensure backend is running and accessible

**Build failures:**
- Check Node version compatibility
- Verify all dependencies are listed in package.json

## Cost Estimates

### Free Tier Deployment:
- **Backend (Render Free)**: $0/month
  - 512MB RAM, spins down after inactivity
- **Frontend (Vercel Free)**: $0/month
  - Unlimited bandwidth with fair use

### Paid Options (for better performance):
- **Render Starter**: $7/month (always on, 512MB RAM)
- **Render Standard**: $25/month (2GB RAM)
- **Vercel Pro**: $20/month (enhanced features)

## Security Considerations

1. Never commit API keys or secrets to git
2. Use environment variables for sensitive data
3. Implement rate limiting on API endpoints
4. Add authentication for admin endpoints
5. Keep dependencies updated for security patches

## Next Steps

After deployment:
1. Test all functionality in production
2. Monitor performance and errors
3. Set up automated data collection
4. Implement analytics tracking
5. Consider adding user authentication
6. Add more features (score predictions, player props, etc.)
