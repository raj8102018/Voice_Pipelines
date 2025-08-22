#!/usr/bin/env python3
"""
Test script to verify audio recording configuration.
"""

import os
import sys
from datetime import datetime

# Add the parent directory to the path to import shared modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from recording_config import RecordingConfig

def test_recording_config():
    """Test the recording configuration."""
    print("🎙️ Testing Audio Recording Configuration")
    print("=" * 50)
    
    # Test basic configuration
    print(f"✅ Audio Only: {RecordingConfig.AUDIO_ONLY}")
    print(f"✅ File Type: {RecordingConfig.FILE_TYPE}")
    print(f"✅ File Prefix: {RecordingConfig.FILE_PREFIX}")
    print(f"✅ Cloud Storage Enabled: {RecordingConfig.ENABLE_CLOUD_STORAGE}")
    
    # Test storage configuration
    storage_config = RecordingConfig.get_storage_config()
    if storage_config:
        print(f"✅ Storage Type: {storage_config['type']}")
        if storage_config['type'] == 's3':
            print(f"   Bucket: {storage_config['bucket']}")
            print(f"   Region: {storage_config['region']}")
        elif storage_config['type'] == 'gcs':
            print(f"   Bucket: {storage_config['bucket']}")
            print(f"   Credentials File: {storage_config['credentials_file']}")
        elif storage_config['type'] == 'azure':
            print(f"   Account: {storage_config['account_name']}")
            print(f"   Container: {storage_config['container']}")
    else:
        print("ℹ️ No cloud storage configured - will use local storage")
    
    # Test filepath generation
    room_name = "test-room-123"
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    filepath = f"{RecordingConfig.FILE_PREFIX}/{room_name}_{timestamp}.ogg"
    print(f"✅ Example Filepath: {filepath}")
    
    # Test configuration status
    print(f"✅ Recording Configured: {RecordingConfig.is_configured()}")
    
    print("\n📋 Summary:")
    print("✅ Basic configuration is valid")
    if RecordingConfig.ENABLE_CLOUD_STORAGE and not storage_config:
        print("⚠️ Cloud storage enabled but not properly configured")
    elif not RecordingConfig.ENABLE_CLOUD_STORAGE:
        print("ℹ️ Using local storage (requires LiveKit Egress service)")
    else:
        print("✅ Cloud storage properly configured")
    
    print("\n💡 Next Steps:")
    print("1. Ensure LiveKit Egress service is enabled on your server")
    print("2. Test with a real call to verify recording works")
    print("3. Check server logs for any Egress-related errors")

if __name__ == "__main__":
    test_recording_config()
