># 🎙️ LiveKit Egress Setup Guide

## Overview

LiveKit Egress is a separate service that enables audio/video recording and streaming from your LiveKit server. This guide will help you set up Egress to enable audio recording for your voice agent.

## Prerequisites

- **LiveKit Server:** Your LiveKit server must be running
- **Redis:** Egress needs access to the same Redis instance as your LiveKit server
- **Docker:** For containerized deployment
- **4+ CPUs & 4+ GB RAM:** Recommended for Egress instances

## Step 1: Get Your LiveKit Server Details

You need these details from your LiveKit server:

1. **API Key & Secret:** Used for authentication
2. **WebSocket URL:** Connection to your LiveKit server
3. **Redis Address:** Must be the same Redis used by your LiveKit server

## Step 2: Configure Egress

### Option A: Docker Deployment (Recommended)

1. **Update Configuration:**
   ```bash
   # Edit the egress-config.yaml file
   nano egress-config.yaml
   ```

2. **Replace placeholder values:**
   ```yaml
   api_key: "your-actual-livekit-api-key"
   api_secret: "your-actual-livekit-api-secret"
   ws_url: "ws://your-livekit-server:7880"
   redis:
     address: "your-redis-server:6379"
   ```

3. **Deploy with Docker:**
   ```bash
   # Make script executable
   chmod +x deploy_egress_docker.sh
   
   # Run deployment
   ./deploy_egress_docker.sh
   ```

### Option B: Kubernetes Deployment

1. **Add Helm repository:**
   ```bash
   helm repo add livekit https://helm.livekit.io
   helm repo update
   ```

2. **Create values.yaml:**
   ```yaml
   egress:
     api_key: "your-livekit-api-key"
     api_secret: "your-livekit-api-secret"
     ws_url: "ws://your-livekit-server:7880"
     redis:
       address: "your-redis-server:6379"
     s3:
       access_key: "your-s3-access-key"
       secret: "your-s3-secret"
       region: "us-west-2"
       bucket: "your-egress-bucket"
   ```

3. **Install Egress:**
   ```bash
   helm install egress livekit/egress --namespace livekit --values values.yaml
   ```

## Step 3: Verify Egress is Running

### Check Docker Container:
```bash
# Check if container is running
docker ps | grep livekit-egress

# Check logs
docker logs livekit-egress

# Health check
curl http://localhost:8080/health
```

### Check Kubernetes:
```bash
# Check pods
kubectl get pods -n livekit

# Check logs
kubectl logs -n livekit deployment/egress

# Port forward for health check
kubectl port-forward -n livekit svc/egress 8080:8080
```

## Step 4: Test Audio Recording

Once Egress is running, test your voice agent:

1. **Start your agent:**
   ```bash
   python call_agent.py start
   ```

2. **Make a test call:**
   ```bash
   python make_call.py <lead-id>
   ```

3. **Check for recording success:**
   - Look for `✅ Audio recording started successfully` in logs
   - Check your storage location for recorded files

## Storage Configuration

### Local Storage (Default)
Files are saved locally on the Egress server:
```
/path/to/egress/storage/livekit/calls/
```

### Cloud Storage Options

#### AWS S3:
```yaml
s3:
  access_key: "your-access-key"
  secret: "your-secret-key"
  region: "us-west-2"
  bucket: "your-egress-bucket"
```

#### Google Cloud Storage:
```yaml
gcp:
  credentials_json: "path/to/credentials.json"
  bucket: "your-gcs-bucket"
```

#### Azure Blob Storage:
```yaml
azure:
  account_name: "your-account"
  account_key: "your-key"
  container_name: "your-container"
```

## Troubleshooting

### Common Issues:

1. **"Egress service not found"**
   - Ensure Egress is running and connected to Redis
   - Check API credentials match your LiveKit server

2. **"Redis connection failed"**
   - Verify Redis address and credentials
   - Ensure Redis is accessible from Egress container

3. **"Chrome failed to start"**
   - Add `--cap-add SYS_ADMIN` to Docker run command
   - Or set `enable_chrome_sandbox: false` in config

4. **"Storage upload failed"**
   - Check cloud storage credentials
   - Verify bucket/container permissions

### Debug Commands:
```bash
# Check Egress logs
docker logs livekit-egress -f

# Check LiveKit server logs
docker logs your-livekit-server

# Test Redis connection
redis-cli -h your-redis-host ping

# Check Egress health
curl http://localhost:8080/health
```

## Performance Tuning

### Resource Requirements:
- **Minimum:** 2 CPUs, 2 GB RAM
- **Recommended:** 4+ CPUs, 4+ GB RAM
- **High Load:** 8+ CPUs, 8+ GB RAM

### Autoscaling (Kubernetes):
```yaml
autoscaling:
  enabled: true
  minReplicas: 2
  maxReplicas: 10
  targetCPUUtilizationPercentage: 60
```

## Security Considerations

1. **API Credentials:** Store securely, use environment variables
2. **Network Access:** Limit Egress access to required services only
3. **Storage Permissions:** Use least-privilege access for cloud storage
4. **Chrome Sandboxing:** Enable for production deployments

## Monitoring

### Health Checks:
- **Endpoint:** `http://localhost:8080/health`
- **Expected:** 200 OK response

### Metrics (Prometheus):
- **Endpoint:** `http://localhost:9090/metrics`
- **Key Metrics:**
  - `livekit_egress_available`: Available capacity
  - `livekit_egress_cpu_usage`: CPU utilization
  - `livekit_egress_memory_usage`: Memory usage

## Next Steps

After setting up Egress:

1. **Test recording functionality** with your voice agent
2. **Configure cloud storage** for production use
3. **Set up monitoring** and alerting
4. **Implement autoscaling** for high availability
5. **Review security** and access controls

---

*For more information, see the [LiveKit Egress Documentation](https://docs.livekit.io/home/self-hosting/egress.md)*
