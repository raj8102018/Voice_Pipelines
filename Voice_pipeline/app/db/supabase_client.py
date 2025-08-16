""" This module contains the functionality to connect to the Supabase database.
    It handles all database operations related to leads, consent, and other entities.
    It uses the Supabase Python client to interact with the database."""
import os
import sys

sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
from shared.config import config

from supabase import create_client, Client

url: str = config.SUPABASE_URL
key: str = config.SUPABASE_KEY
supabase: Client = create_client(url, key)

response = (
    supabase.table("agents")
      .select("*")
      .execute()v 
)
print(response.data)  