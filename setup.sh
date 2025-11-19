#!/bin/bash

echo "========================================"
echo "NBA Game Predictor - Setup Script"
echo "========================================"
echo ""

echo "[1/5] Setting up Python virtual environment..."
cd backend
python3 -m venv venv
source venv/bin/activate

echo ""
echo "[2/5] Installing Python dependencies..."
pip install -r requirements.txt

echo ""
echo "[3/5] Initializing database..."
python -m app.models

echo ""
echo "[4/5] Setting up frontend..."
cd ../frontend
npm install

echo ""
echo "[5/5] Setup complete!"
echo ""
echo "========================================"
echo "Next steps:"
echo "========================================"
echo "1. Collect NBA data:"
echo "   cd backend"
echo "   source venv/bin/activate"
echo "   python -m app.collect_data"
echo ""
echo "2. Train the model:"
echo "   python -m app.train_model"
echo ""
echo "3. Start the backend:"
echo "   uvicorn app.main:app --reload"
echo ""
echo "4. In a new terminal, start the frontend:"
echo "   cd frontend"
echo "   npm run dev"
echo ""
echo "See QUICKSTART.md for detailed instructions!"
echo "========================================"
