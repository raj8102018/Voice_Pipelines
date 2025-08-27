# GCP Setup Guide for LiveKit Egress Recording

## Overview
This guide will help you set up Google Cloud Platform (GCP) storage for LiveKit Egress audio recording. Since local file recording isn't supported, we'll use Google Cloud Storage (GCS) to store the recordings.

## Prerequisites
1. Google Cloud Platform account
2. Google Cloud SDK installed (optional, for testing)
3. Docker and Docker Compose running

## Step 1: Create a GCP Project and Enable APIs

1. **Go to [Google Cloud Console](https://console.cloud.google.com/)**
2. **Create a new project** or select an existing one
3. **Enable the following APIs**:
   - Cloud Storage API
   - Cloud Storage JSON API

## Step 2: Create a GCS Bucket

1. **Navigate to Cloud Storage > Buckets**
2. **Click "Create Bucket"**
3. **Choose settings**:
   - Name: `livekit-recordings-[your-project-id]` (must be globally unique)
   - Location: Choose a region close to your users
   - Storage class: Standard
   - Access control: Fine-grained
   - Protection tools: None (for now)

## Step 3: Create a Service Account

1. **Go to IAM & Admin > Service Accounts**
2. **Click "Create Service Account"**
3. **Fill in details**:
   - Name: `livekit-egress-recorder`
   - Description: `Service account for LiveKit Egress recording`
4. **Click "Create and Continue"**

## Step 4: Grant Permissions

1. **Add these roles**:
   - Storage Object Admin (for writing recordings)
   - Storage Object Viewer (for reading recordings)
2. **Click "Continue"**
3. **Click "Done"**

## Step 5: Create and Download JSON Key

1. **Click on the service account** you just created
2. **Go to "Keys" tab**
3. **Click "Add Key" > "Create new key"**
4. **Choose JSON format**
5. **Click "Create"**
6. **Download the JSON file** and save it as `gcp-credentials.json` in this directory

## Step 6: Set Environment Variables

1. **Copy the environment file**:
   ```bash
   cp env.egress .env
   ```

2. **Edit `.env` and add**:
   ```bash
   # GCP Configuration
   GCP_BUCKET_NAME=your-bucket-name-here
   GCP_CREDENTIALS_FILE=gcp-credentials.json
   ```

3. **Replace `your-bucket-name-here`** with your actual bucket name

## Step 7: Test the Setup

1. **Start the Egress service**:
   ```bash
   docker-compose -f docker-compose.egress.yml up -d
   ```

2. **Check the logs**:
   ```bash
   docker-compose -f docker-compose.egress.yml logs -f livekit-egress
   ```

3. **Make a test call** to verify recording works

## File Structure After Setup

```
tier1_livekit_agent/
├── .env                          # Environment variables
├── gcp-credentials.json         # GCP service account key
├── docker-compose.egress.yml    # Egress service configuration
├── call_agent.py               # Updated for GCP recording
└── GCP_SETUP_GUIDE.md          # This guide
```

## Security Notes

⚠️ **Important**: 
- Never commit `gcp-credentials.json` to version control
- Add it to `.gitignore`
- Use IAM roles with minimal required permissions
- Consider using Workload Identity for production

## Troubleshooting

### Common Issues:

1. **"Permission denied" errors**:
   - Check service account permissions
   - Verify bucket name is correct
   - Ensure credentials file is readable

2. **"Bucket not found" errors**:
   - Verify bucket name in environment variables
   - Check bucket exists in correct GCP project

3. **"Invalid credentials" errors**:
   - Verify JSON key file is valid
   - Check service account hasn't been deleted
   - Ensure key hasn't expired

### Testing GCP Connection:

```bash
# Test with gsutil (if you have Google Cloud SDK)
gsutil ls gs://your-bucket-name

# Or test with Python
python -c "
import json
from google.cloud import storage
client = storage.Client.from_service_account_json('gcp-credentials.json')
bucket = client.bucket('your-bucket-name')
print(f'Bucket exists: {bucket.exists()}')
"
```

## Next Steps

After setup:
1. ✅ Test recording with a call
2. ✅ Verify files appear in GCS bucket
3. ✅ Check file permissions and access
4. ✅ Monitor Egress service logs for any issues

## Support

If you encounter issues:
1. Check Egress service logs
2. Verify GCP credentials and permissions
3. Test GCP connection independently
4. Check LiveKit documentation for latest updates

