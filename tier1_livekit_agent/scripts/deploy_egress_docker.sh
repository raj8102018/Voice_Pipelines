#!/bin/bash

# LiveKit Egress Docker Deployment Script for Local Testing
# This script deploys the LiveKit Egress service using Docker for local testing

echo "🚀 Deploying LiveKit Egress Service for Local Testing..."

# Check if config file exists
if [ ! -f "egress-config.yaml" ]; then
    echo "❌ Error: egress-config.yaml not found!"
    echo "Please create the configuration file first."
    exit 1
fi

# Create directory for mounting (local testing)
mkdir -p ~/egress-test
cp egress-config.yaml ~/egress-test/

echo "📁 Configuration copied to ~/egress-test/"

# Stop any existing egress container
echo "🛑 Stopping any existing Egress containers..."
docker stop livekit-egress 2>/dev/null || true
docker rm livekit-egress 2>/dev/null || true

# Start the Egress service for local testing
echo "🎙️ Starting LiveKit Egress service for local testing..."
docker run -d \
    --name livekit-egress \
    --cap-add SYS_ADMIN \
    -e EGRESS_CONFIG_FILE=/out/egress-config.yaml \
    -v ~/egress-test:/out \
    -p 8080:8080 \
    -p 9090:9090 \
    livekit/egress

# Check if container started successfully
if [ $? -eq 0 ]; then
    echo "✅ LiveKit Egress service started successfully!"
    echo "📁 Local recordings will be saved to: ~/egress-test/"
    echo "📊 Health check available at: http://localhost:8080"
    echo "📈 Metrics available at: http://localhost:9090"
    echo ""
    echo "🔍 To check logs: docker logs livekit-egress"
    echo "🛑 To stop: docker stop livekit-egress"
    echo "🗑️ To remove: docker rm livekit-egress"
    echo "📂 To view recordings: ls -la ~/egress-test/"
else
    echo "❌ Failed to start LiveKit Egress service"
    exit 1
fi

echo ""
echo "🎯 Next Steps:"
echo "1. Update your egress-config.yaml with your actual LiveKit server details"
echo "2. Restart the container: docker restart livekit-egress"
echo "3. Test audio recording with your voice agent"
echo "4. Check recordings in: ~/egress-test/"
