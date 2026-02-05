from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    app_name: str = "Finance Assessment Tool"
    environment: str = "dev"

    # Database (we’ll use this in Phase 2)
    database_url: str = "postgresql+psycopg://postgres@localhost:5432/finance_assessment"

    # LLM (we’ll wire this in Phase 3)
    llm_provider: str = "openai"  # or "claude"
    openai_api_key: str = ""

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()
