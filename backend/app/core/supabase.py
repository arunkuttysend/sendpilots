from supabase import create_client, AsyncClient
from .config import settings

supabase = create_client(settings.supabase_url, settings.supabase_service_key)
async_supabase = create_client(settings.supabase_url, settings.supabase_anon_key)