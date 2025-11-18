#!/bin/bash
# Quick deployment script for RapidOCR service

set -e

echo "🚀 RapidOCR Service - Quick Deployment"
echo "======================================"
echo ""

# Check if we're in the right directory
if [ ! -f "docker-compose.yml" ]; then
    echo "❌ Error: docker-compose.yml not found"
    echo "Please run this script from the rapidocr-deployment directory"
    exit 1
fi

# Step 1: Create .env if it doesn't exist
if [ ! -f ".env" ]; then
    echo "📝 Creating .env file from .env.example..."
    cp .env.example .env
    
    # Generate a random API key
    if command -v openssl &> /dev/null; then
        RANDOM_KEY=$(openssl rand -hex 16)
        echo "🔑 Generated random API key: $RANDOM_KEY"
        
        # Replace the default API key in .env
        if [[ "$OSTYPE" == "darwin"* ]]; then
            # macOS
            sed -i '' "s|API_KEY=your-secret-api-key-here|API_KEY=$RANDOM_KEY|g" .env
        else
            # Linux
            sed -i "s|API_KEY=your-secret-api-key-here|API_KEY=$RANDOM_KEY|g" .env
        fi
        echo "✅ API key set in .env file"
    else
        echo "⚠️  Please edit .env and set your API_KEY"
    fi
    echo ""
else
    echo "✅ .env file already exists"
    echo ""
fi

# Step 2: Stop any existing containers
echo "🛑 Stopping any existing containers..."
docker-compose down 2>/dev/null || true
echo ""

# Step 3: Build the image
echo "🔨 Building Docker image..."
docker-compose build
echo "✅ Image built successfully"
echo ""

# Step 4: Start the service
echo "🚀 Starting RapidOCR service..."
docker-compose up -d
echo "✅ Service started"
echo ""

# Step 5: Wait for service to be healthy
echo "⏳ Waiting for service to be healthy..."
max_attempts=30
attempt=0

while [ $attempt -lt $max_attempts ]; do
    if curl -s http://localhost:8080/health > /dev/null 2>&1; then
        echo "✅ Service is healthy!"
        break
    fi
    
    attempt=$((attempt + 1))
    if [ $attempt -eq $max_attempts ]; then
        echo "❌ Service failed to become healthy"
        echo "Checking logs:"
        docker-compose logs --tail 50
        exit 1
    fi
    
    echo "Waiting... (attempt $attempt/$max_attempts)"
    sleep 2
done
echo ""

# Step 6: Display service info
echo "🎉 Deployment Complete!"
echo "======================"
echo ""
echo "📊 Service Status:"
docker-compose ps
echo ""

echo "🔗 Service URLs:"
echo "   Health Check: http://localhost:8080/health"
echo "   API Docs:     http://localhost:8080/docs"
echo "   ReDoc:        http://localhost:8080/redoc"
echo ""

echo "🔑 Authentication:"
if [ -f ".env" ]; then
    API_KEY=$(grep "^API_KEY=" .env | cut -d'=' -f2)
    echo "   API Key: $API_KEY"
    echo "   Header:  API-KEY: $API_KEY"
fi
echo ""

echo "📝 Useful Commands:"
echo "   View logs:    docker-compose logs -f"
echo "   Stop service: docker-compose down"
echo "   Restart:      docker-compose restart"
echo "   Run tests:    ./test_service.sh"
echo ""

# Step 7: Ask if user wants to run tests
read -p "🧪 Would you like to run the test suite? (y/n) " -n 1 -r
echo ""
if [[ $REPLY =~ ^[Yy]$ ]]; then
    echo ""
    echo "Running tests..."
    ./test_service.sh
fi

echo ""
echo "✅ All done! Your RapidOCR service is running on http://localhost:8080"
