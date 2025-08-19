"""
User data models for the voice agent platform.
"""

from datetime import datetime
from typing import Optional, Dict, Any
from pydantic import BaseModel, Field, EmailStr, ConfigDict


class UserPreferences(BaseModel):
    """User preferences for voice interactions."""
    
    preferred_voice: Optional[str] = Field(None, description="Preferred voice ID or name")
    preferred_language: str = Field(default="en", description="Preferred language code")
    conversation_style: str = Field(default="professional", description="Preferred conversation style")
    notification_preferences: Dict[str, bool] = Field(default_factory=dict, description="Notification preferences")
    custom_settings: Dict[str, Any] = Field(default_factory=dict, description="Custom user settings")


class User(BaseModel):
    """A user in the voice agent platform."""
    
    model_config = ConfigDict(
        json_encoders={
            datetime: lambda v: v.isoformat()
        }
    )
    
    id: str = Field(..., description="Unique user ID")
    email: Optional[EmailStr] = Field(None, description="User email address")
    phone_number: Optional[str] = Field(None, description="User phone number")
    name: Optional[str] = Field(None, description="User display name")
    created_at: datetime = Field(default_factory=datetime.utcnow, description="User creation timestamp")
    updated_at: datetime = Field(default_factory=datetime.utcnow, description="Last update timestamp")
    is_active: bool = Field(default=True, description="Whether the user account is active")
    preferences: UserPreferences = Field(default_factory=UserPreferences, description="User preferences")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional user metadata")
    
    def update_preferences(self, **kwargs) -> None:
        """Update user preferences."""
        for key, value in kwargs.items():
            if hasattr(self.preferences, key):
                setattr(self.preferences, key, value)
        self.updated_at = datetime.utcnow()
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert user to dictionary."""
        return {
            "id": self.id,
            "email": self.email,
            "phone_number": self.phone_number,
            "name": self.name,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "is_active": self.is_active,
            "preferences": self.preferences.dict(),
            "metadata": self.metadata
        }






