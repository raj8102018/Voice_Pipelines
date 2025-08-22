# 🎙️ Local LiveKit Egress Testing Guide

## Quick Setup for Local Testing

This guide helps you set up LiveKit Egress for local testing without cloud storage.

## Prerequisites

- Docker installed and running
- LiveKit server running
- Redis server running
- Your voice agent working (already confirmed ✅)

## Step 1: Get Your Server Details

You need to find your LiveKit server and Redis IP addresses:

### For Windows/Mac:
```bash
# Find your Docker IP
docker run -it --rm alpine nslookup host.docker.internal
```

### For Linux:
```bash
# Usually this IP works
echo "172.17.0.1"
```

## Step 2: Update Configuration

Edit `egress-config.yaml` and replace the placeholder values:

```yaml
# Replace with your actual LiveKit server credentials
api_key: "your-actual-livekit-api-key"
api_secret: "your-actual-livekit-api-secret"
ws_url: "ws://YOUR_IP:7880"  # Replace YOUR_IP with your server IP
redis:
  address: "YOUR_IP:6379"    # Replace YOUR_IP with your Redis IP
```

## Step 3: Deploy Egress

```bash
# Make script executable (Linux/Mac)
chmod +x deploy_egress_docker.sh

# Run deployment
./deploy_egress_docker.sh
```

## Step 4: Verify Egress is Running

```bash
# Check if container is running
docker ps | grep livekit-egress

# Check logs
docker logs livekit-egress

# Health check
curl http://localhost:8080/health
```

Expected output:
```
✅ LiveKit Egress service started successfully!
📁 Local recordings will be saved to: ~/egress-test/
```

## Step 5: Test Audio Recording

1. **Start your voice agent:**
   ```bash
   python call_agent.py start
   ```

2. **Make a test call:**
   ```bash
   python make_call.py <lead-id>
   ```

3. **Check for recording success:**
   - Look for `✅ Audio recording started successfully` in agent logs
   - Check recordings: `ls -la ~/egress-test/`

## Where Recordings Are Saved

Local recordings will be saved to:
```
~/egress-test/livekit/calls/
```

Example filename:
```
~/egress-test/livekit/calls/outbound-call-V2K9LAIW_20250822_141433.ogg
```

## Troubleshooting

### Common Issues:

1. **"Connection refused"**
   - Check if your LiveKit server and Redis are running
   - Verify IP addresses in `egress-config.yaml`

2. **"Chrome failed to start"**
   - The script already includes `--cap-add SYS_ADMIN`
   - Check Docker logs: `docker logs livekit-egress`

3. **"Redis connection failed"**
   - Ensure Redis is accessible from Docker
   - Check Redis IP address

### Debug Commands:

```bash
# Check Egress logs
docker logs livekit-egress -f

# Check if Egress is healthy
curl http://localhost:8080/health

# List recordings
ls -la ~/egress-test/livekit/calls/

# Restart Egress
docker restart livekit-egress
```

## Expected Results

When working correctly, you should see:

1. **Agent logs:**
   ```
   ✅ Audio recording started successfully. Egress ID: EG_xxxxx
   ```

2. **Recordings in:**
   ```
   ~/egress-test/livekit/calls/outbound-call-XXXXX_YYYYMMDD_HHMMSS.ogg
   ```

3. **Health check:**
   ```
   curl http://localhost:8080/health
   # Should return 200 OK
   ```

## Cleanup

```bash
# Stop Egress
docker stop livekit-egress

# Remove container
docker rm livekit-egress

# Remove recordings (optional)
rm -rf ~/egress-test/
```

## Next Steps

Once local testing works:

1. **Configure cloud storage** for production
2. **Set up monitoring** and alerting
3. **Implement autoscaling** for high availability
4. **Review security** settings

---

*Your voice agent is already working perfectly! This just adds audio recording capability.* 🎉
