#!/usr/bin/env python3
"""
Audio Recording Configuration for LiveKit Egress.
"""

import os
from typing import Optional, Dict, Any


class RecordingConfig:
    """Configuration for audio recording settings."""
    
    # Recording settings
    AUDIO_ONLY = True
    FILE_TYPE = "OGG"  # OGG, MP4, etc.
    FILE_PREFIX = "/out/livekit/calls"  # Local path for Docker volume mount
    
    # Cloud storage settings (optional)
    ENABLE_CLOUD_STORAGE = False  # Set to True to enable cloud storage
    
    # AWS S3 Configuration
    S3_BUCKET = os.getenv("S3_BUCKET", "")
    S3_REGION = os.getenv("S3_REGION", "us-east-1")
    S3_ACCESS_KEY = os.getenv("S3_ACCESS_KEY", "")
    S3_SECRET_KEY = os.getenv("S3_SECRET_KEY", "")
    
    # Google Cloud Storage Configuration
    GCS_BUCKET = os.getenv("GCS_BUCKET", "")
    GCS_CREDENTIALS_FILE = os.getenv("GCS_CREDENTIALS_FILE", "")
    
    # Azure Blob Storage Configuration
    AZURE_ACCOUNT_NAME = os.getenv("AZURE_ACCOUNT_NAME", "")
    AZURE_ACCOUNT_KEY = os.getenv("AZURE_ACCOUNT_KEY", "")
    AZURE_CONTAINER = os.getenv("AZURE_CONTAINER", "")
    
    @classmethod
    def get_storage_config(cls) -> Optional[Dict[str, Any]]:
        """Get cloud storage configuration based on environment."""
        if not cls.ENABLE_CLOUD_STORAGE:
            return None
            
        # Check for S3 configuration
        if cls.S3_BUCKET and cls.S3_ACCESS_KEY and cls.S3_SECRET_KEY:
            return {
                "type": "s3",
                "bucket": cls.S3_BUCKET,
                "region": cls.S3_REGION,
                "access_key": cls.S3_ACCESS_KEY,
                "secret_key": cls.S3_SECRET_KEY,
            }
        
        # Check for GCS configuration
        if cls.GCS_BUCKET and cls.GCS_CREDENTIALS_FILE:
            return {
                "type": "gcs",
                "bucket": cls.GCS_BUCKET,
                "credentials_file": cls.GCS_CREDENTIALS_FILE,
            }
        
        # Check for Azure configuration
        if cls.AZURE_ACCOUNT_NAME and cls.AZURE_ACCOUNT_KEY and cls.AZURE_CONTAINER:
            return {
                "type": "azure",
                "account_name": cls.AZURE_ACCOUNT_NAME,
                "account_key": cls.AZURE_ACCOUNT_KEY,
                "container": cls.AZURE_CONTAINER,
            }
        
        return None
    
    @classmethod
    def is_configured(cls) -> bool:
        """Check if recording is properly configured."""
        if cls.ENABLE_CLOUD_STORAGE:
            return cls.get_storage_config() is not None
        return True  # Local recording is always available


# Example usage:
if __name__ == "__main__":
    print("🎙️ Audio Recording Configuration")
    print("=" * 40)
    print(f"Audio Only: {RecordingConfig.AUDIO_ONLY}")
    print(f"File Type: {RecordingConfig.FILE_TYPE}")
    print(f"File Prefix: {RecordingConfig.FILE_PREFIX}")
    print(f"Cloud Storage Enabled: {RecordingConfig.ENABLE_CLOUD_STORAGE}")
    
    if RecordingConfig.ENABLE_CLOUD_STORAGE:
        storage_config = RecordingConfig.get_storage_config()
        if storage_config:
            print(f"Storage Type: {storage_config['type']}")
        else:
            print("❌ Cloud storage not properly configured")
    
    print(f"Recording Configured: {RecordingConfig.is_configured()}")

Audio Recording Configuration for LiveKit Egress.
"""

import os
from typing import Optional, Dict, Any


class RecordingConfig:
    """Configuration for audio recording settings."""
    
    # Recording settings
    AUDIO_ONLY = True
    FILE_TYPE = "OGG"  # OGG, MP4, etc.
    FILE_PREFIX = "/out/livekit/calls"  # Local path for Docker volume mount
    
    # Cloud storage settings (optional)
    ENABLE_CLOUD_STORAGE = False  # Set to True to enable cloud storage
    
    # AWS S3 Configuration
    S3_BUCKET = os.getenv("S3_BUCKET", "")
    S3_REGION = os.getenv("S3_REGION", "us-east-1")
    S3_ACCESS_KEY = os.getenv("S3_ACCESS_KEY", "")
    S3_SECRET_KEY = os.getenv("S3_SECRET_KEY", "")
    
    # Google Cloud Storage Configuration
    GCS_BUCKET = os.getenv("GCS_BUCKET", "")
    GCS_CREDENTIALS_FILE = os.getenv("GCS_CREDENTIALS_FILE", "")
    
    # Azure Blob Storage Configuration
    AZURE_ACCOUNT_NAME = os.getenv("AZURE_ACCOUNT_NAME", "")
    AZURE_ACCOUNT_KEY = os.getenv("AZURE_ACCOUNT_KEY", "")
    AZURE_CONTAINER = os.getenv("AZURE_CONTAINER", "")
    
    @classmethod
    def get_storage_config(cls) -> Optional[Dict[str, Any]]:
        """Get cloud storage configuration based on environment."""
        if not cls.ENABLE_CLOUD_STORAGE:
            return None
            
        # Check for S3 configuration
        if cls.S3_BUCKET and cls.S3_ACCESS_KEY and cls.S3_SECRET_KEY:
            return {
                "type": "s3",
                "bucket": cls.S3_BUCKET,
                "region": cls.S3_REGION,
                "access_key": cls.S3_ACCESS_KEY,
                "secret_key": cls.S3_SECRET_KEY,
            }
        
        # Check for GCS configuration
        if cls.GCS_BUCKET and cls.GCS_CREDENTIALS_FILE:
            return {
                "type": "gcs",
                "bucket": cls.GCS_BUCKET,
                "credentials_file": cls.GCS_CREDENTIALS_FILE,
            }
        
        # Check for Azure configuration
        if cls.AZURE_ACCOUNT_NAME and cls.AZURE_ACCOUNT_KEY and cls.AZURE_CONTAINER:
            return {
                "type": "azure",
                "account_name": cls.AZURE_ACCOUNT_NAME,
                "account_key": cls.AZURE_ACCOUNT_KEY,
                "container": cls.AZURE_CONTAINER,
            }
        
        return None
    
    @classmethod
    def is_configured(cls) -> bool:
        """Check if recording is properly configured."""
        if cls.ENABLE_CLOUD_STORAGE:
            return cls.get_storage_config() is not None
        return True  # Local recording is always available


# Example usage:
if __name__ == "__main__":
    print("🎙️ Audio Recording Configuration")
    print("=" * 40)
    print(f"Audio Only: {RecordingConfig.AUDIO_ONLY}")
    print(f"File Type: {RecordingConfig.FILE_TYPE}")
    print(f"File Prefix: {RecordingConfig.FILE_PREFIX}")
    print(f"Cloud Storage Enabled: {RecordingConfig.ENABLE_CLOUD_STORAGE}")
    
    if RecordingConfig.ENABLE_CLOUD_STORAGE:
        storage_config = RecordingConfig.get_storage_config()
        if storage_config:
            print(f"Storage Type: {storage_config['type']}")
        else:
            print("❌ Cloud storage not properly configured")
    
    print(f"Recording Configured: {RecordingConfig.is_configured()}")

