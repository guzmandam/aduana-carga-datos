import os
from functools import lru_cache

from dotenv import load_dotenv
from supabase import Client, create_client

load_dotenv()


def _require_env(name: str) -> str:
    value = os.getenv(name)
    if value is None or value.strip() == "":
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value


@lru_cache(maxsize=2)
def _build_client(key_env_var: str) -> Client:
    supabase_url = _require_env("SUPABASE_URL")
    supabase_key = _require_env(key_env_var)
    return create_client(supabase_url, supabase_key)


def get_supabase_client(*, require_service_role: bool = False) -> Client:
    key_env_var = "SUPABASE_SERVICE_ROLE_KEY" if require_service_role else "SUPABASE_PUBLISHABLE_KEY"
    return _build_client(key_env_var)