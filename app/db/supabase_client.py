""" This module contains the functionality to connect to the Supabase database.
    It handles all database operations related to leads, consent, and other entities.
    It uses the Supabase Python client to interact with the database."""
import os
from dotenv import load_dotenv
from supabase import create_client, Client
load_dotenv()

url: str = os.environ.get("SUPABASE_URL")
key: str = os.environ.get("SUPABASE_KEY")
supabase: Client = create_client(url, key)

response = (
    supabase.table("leads")
      .select("*")
      .execute()v 
)
print(response.data)  