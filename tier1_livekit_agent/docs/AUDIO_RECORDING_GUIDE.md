# 🎙️ Audio Recording Guide

## Overview

This guide explains how to set up and configure audio recording for LiveKit voice agent calls using LiveKit Egress.

## Features

- ✅ **Automatic Audio Recording**: Every call is automatically recorded
- ✅ **Cloud Storage Support**: AWS S3, Google Cloud Storage, Azure Blob Storage
- ✅ **Local Storage**: Fallback to local storage if cloud not configured
- ✅ **Automatic Cleanup**: Recordings are automatically stopped when calls end
- ✅ **High Quality**: OGG format for optimal audio quality
- ✅ **Configurable**: Easy configuration through environment variables

## Configuration

### Basic Configuration

The recording configuration is managed through `recording_config.py`:

```python
# Recording settings
AUDIO_ONLY = True
FILE_TYPE = "OGG"
FILE_PREFIX = "livekit/calls"
ENABLE_CLOUD_STORAGE = False  # Set to True for cloud storage
```

### Cloud Storage Setup

#### AWS S3 Configuration

Set these environment variables:

```bash
export ENABLE_CLOUD_STORAGE=true
export S3_BUCKET="your-bucket-name"
export S3_REGION="us-east-1"
export S3_ACCESS_KEY="your-access-key"
export S3_SECRET_KEY="your-secret-key"
```

#### Google Cloud Storage Configuration

Set these environment variables:

```bash
export ENABLE_CLOUD_STORAGE=true
export GCS_BUCKET="your-bucket-name"
export GCS_CREDENTIALS_FILE="/path/to/credentials.json"
```

#### Azure Blob Storage Configuration

Set these environment variables:

```bash
export ENABLE_CLOUD_STORAGE=true
export AZURE_ACCOUNT_NAME="your-account-name"
export AZURE_ACCOUNT_KEY="your-account-key"
export AZURE_CONTAINER="your-container-name"
```

## Implementation Details

### Recording Setup

The recording is set up in `call_agent.py` during the entrypoint function:

```python
# Set up audio recording using LiveKit Egress
recording_req = api.RoomCompositeEgressRequest(
    room_name=ctx.room.name,
    audio_only=True,
    file_outputs=[file_output],
)

# Start recording
recording_response = await lkapi.egress.start_room_composite_egress(recording_req)
```

### Automatic Cleanup

Recordings are automatically stopped when the call ends:

```python
async def stop_recording():
    """Stop the audio recording when session ends."""
    await lkapi.egress.stop_egress(api.StopEgressRequest(egress_id=egress_id))

# Register cleanup callback
ctx.add_shutdown_callback(stop_recording)
```

## File Structure

Recordings are saved with the following naming convention:

```
livekit/calls/{room_name}_{timestamp}.ogg
```

Example: `livekit/calls/outbound-call-ABC123_20250821_143022.ogg`

## Testing

### Test Configuration

Run the configuration test:

```bash
python recording_config.py
```

Expected output:
```
🎙️ Audio Recording Configuration
========================================
Audio Only: True
File Type: OGG
File Prefix: livekit/calls
Cloud Storage Enabled: False
Recording Configured: True
```

### Test Recording

1. Start the agent:
   ```bash
   python call_agent.py start
   ```

2. Make a test call:
   ```bash
   python make_call.py {lead_id}
   ```

3. Check for recording logs in the agent output:
   ```
   🎙️ Setting up audio recording for room: outbound-call-ABC123
   ✅ Audio recording started successfully. Egress ID: EG_xyz123
   ✅ Audio recording stopped successfully. Egress ID: EG_xyz123
   ```

## Production Deployment

### Environment Variables

For production deployment, set up the required environment variables:

```bash
# Required LiveKit variables
export LIVEKIT_URL="your-livekit-url"
export LIVEKIT_API_KEY="your-api-key"
export LIVEKIT_API_SECRET="your-api-secret"

# Optional cloud storage variables
export ENABLE_CLOUD_STORAGE=true
export S3_BUCKET="your-production-bucket"
export S3_REGION="us-east-1"
export S3_ACCESS_KEY="your-production-access-key"
export S3_SECRET_KEY="your-production-secret-key"
```

### Security Considerations

1. **Access Keys**: Use IAM roles instead of access keys when possible
2. **Bucket Permissions**: Ensure proper bucket permissions for write access
3. **File Retention**: Implement file retention policies for compliance
4. **Encryption**: Enable server-side encryption for stored recordings

### Monitoring

Monitor recording success through logs:

- ✅ `Audio recording started successfully`
- ✅ `Audio recording stopped successfully`
- ❌ `Failed to start audio recording`
- ⚠️ `Could not stop recording (may have already ended)`

## Troubleshooting

### Common Issues

1. **Recording fails to start**
   - Check LiveKit API credentials
   - Verify Egress service is enabled
   - Check network connectivity

2. **Cloud storage upload fails**
   - Verify cloud storage credentials
   - Check bucket permissions
   - Ensure bucket exists and is accessible

3. **Recording doesn't stop**
   - This is usually harmless (LiveKit auto-cleans)
   - Check for network issues
   - Verify egress ID is valid

### Debug Mode

Enable debug logging by setting the log level:

```python
logger.setLevel(logging.DEBUG)
```

## Integration with Database

The recording system integrates with the existing database:

- **Call Records**: Include recording file paths
- **Sessions**: Track recording status
- **Analytics**: Link recordings to conversation data

## Future Enhancements

- [ ] **Video Recording**: Support for video calls
- [ ] **Streaming**: Real-time streaming capabilities
- [ ] **Transcription**: Automatic transcription of recordings
- [ ] **Analytics**: Call quality metrics and analysis
- [ ] **Compression**: Advanced audio compression options

## Support

For issues with audio recording:

1. Check the logs for error messages
2. Verify configuration settings
3. Test with a simple call
4. Contact LiveKit support if needed

---

**Note**: Audio recording is automatically enabled for all calls. To disable recording, modify the `call_agent.py` file and comment out the recording setup section.
