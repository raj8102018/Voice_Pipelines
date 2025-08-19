"""
Simple test script to verify imports are working correctly.
"""

import sys
import os

sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

def test_imports():
    """Test that all required imports work."""
    print("🧪 Testing imports...")
    
    try:
        # Test shared config import
        from shared.config import config
        print("✅ shared.config imported successfully")
        
        # Test shared models import
        from shared.models import Lead, CallRecord, LeadStatus, CallOutcome
        print("✅ shared.models imported successfully")
        
        # Test shared database import
        from shared.database import lead_manager
        print("✅ shared.database imported successfully")
        
        # Test specific model imports
        from shared.models.lead import Lead, CallRecord, ConversationMessage, LeadContext, LeadStatus, CallOutcome
        print("✅ shared.models.lead imported successfully")
        
        print("\n🎉 All imports successful!")
        return True
        
    except ImportError as e:
        print(f"❌ Import error: {e}")
        return False
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        return False

if __name__ == "__main__":
    success = test_imports()
    if success:
        print("\n🚀 Ready to run database tests!")
    else:
        print("\n❌ Import tests failed. Please check the errors above.")
