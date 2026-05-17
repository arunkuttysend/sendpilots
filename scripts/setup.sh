#!/bin/bash

# SendPilots Local Development Setup

set -e

echo "🚀 Setting up SendPilots development environment..."

# Check for required tools
command -v python3 >/dev/null 2>&1 || { echo "Python 3 is required but not installed."; exit 1; }
command -v node >/dev/null 2>&1 || { echo "Node.js is required but not installed."; exit 1; }
command -v docker >/dev/null 2>&1 || { echo "Docker is recommended for Redis."; }

# Create .env files if they don't exist
if [ ! -f "frontend/.env" ]; then
  cp .env.example frontend/.env
  echo "✅ Created frontend/.env from template"
fi

if [ ! -f "backend/.env" ]; then
  cat > backend/.env << 'EOF'
# Supabase
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_ANON_KEY=your-anon-key
SUPABASE_SERVICE_KEY=your-service-role-key

# Auth
SECRET_KEY=your-32-char-secret-key-change-in-production

# OAuth (optional for development)
GOOGLE_CLIENT_ID=
GOOGLE_CLIENT_SECRET=
OUTLOOK_CLIENT_ID=
OUTLOOK_CLIENT_SECRET=

# Redis
REDIS_URL=redis://localhost:6379/0
EOF
  echo "✅ Created backend/.env from template"
fi

# Install frontend dependencies
echo "📦 Installing frontend dependencies..."
cd frontend && pnpm install && cd ..

# Install backend dependencies
echo "📦 Installing backend dependencies..."
cd backend && pip install -r requirements.txt && cd ..

# Install flow-agent dependencies
echo "📦 Installing flow-agent dependencies..."
cd flow-agent && npm install && cd ..

echo ""
echo "✅ Setup complete!"
echo ""
echo "To start development:"
echo ""
echo "  1. Start Redis (optional, for Celery):"
echo "     docker run -d -p 6379:6379 redis:7-alpine"
echo ""
echo "  2. Start Backend (FastAPI):"
echo "     cd backend && uvicorn app.main:app --reload --port 8000"
echo ""
echo "  3. Start FlowGPT Agent (in new terminal):"
echo "     cd flow-agent && npm run dev"
echo ""
echo "  4. Start Frontend (Nuxt):"
echo "     cd frontend && pnpm dev"
echo ""
echo "  Frontend: http://localhost:3000"
echo "  Backend API: http://localhost:8000"
echo "  FlowGPT Agent: http://localhost:3001"
echo ""