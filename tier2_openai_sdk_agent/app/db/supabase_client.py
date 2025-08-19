""" This module contains the functionality to connect to the Supabase database.
    It handles all database operations related to leads, consent, and other entities.
    It uses the shared Supabase client with connection pooling."""
import os
import sys

sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
from shared.database import db_manager

# Use the shared database manager
async def get_supabase_client():
    """Get the shared Supabase client."""
    await db_manager.initialize()
    return db_manager.supabase_client

# Example usage (commented out to avoid execution at import time)
# async def example_query():
#     client = await get_supabase_client()
#     response = client.client.table("agents").select("*").execute()
#     return response.data  