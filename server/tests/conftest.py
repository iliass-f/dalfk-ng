import os

# Settings must validate before `app.main` is imported. These are test-only
# values; production configuration lives in the environment (see .env.example).
os.environ.setdefault("DALFK_ENVIRONMENT", "test")
os.environ.setdefault("DALFK_DATABASE_URL", "sqlite://")
os.environ.setdefault("DALFK_SECRET_KEY", "test-only-secret-key")
os.environ.setdefault("DALFK_OTEL_ENABLED", "false")
