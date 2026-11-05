from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Optional

class Config(BaseSettings):
    model_config = SettingsConfigDict(
        env_file='.env',
        env_file_encoding='utf-8'
    )
    db_host: str = Field(alias='DB_HOST')
    db_port: str = Field(alias='DB_PORT')
    db_user: str = Field(alias='DB_USER')
    db_pass: str = Field(alias='DB_PASS')
    db_name: str = Field(alias='DB_NAME')

    secret_key: str = Field(alias='SECRET_KEY')
    secret_key_refresh: str = Field(alias='SECRET_KEY_REFRESH')

    grafana_host: Optional[str] = Field(alias='GRAFANA_HOST', default=None)
    grafana_port: Optional[int] = Field(alias='GRAFANA_PORT', default=None)
    grafana_token: Optional[str] = Field(alias='GRAFANA_TOKEN', default=None)

    s3_access_key: Optional[str] = Field(alias='S3_ACCESS_KEY', default=None)
    s3_secret_key: Optional[str] = Field(alias='S3_SECRET_KEY', default=None)

environment_configuration = Config()
