from logging.config import fileConfig

from sqlalchemy import engine_from_config
from sqlalchemy import pool
from dotenv import load_dotenv
from alembic import context
import os
from src.db import Base
from urllib.parse import quote_plus
import src.models  # noqa

load_dotenv()


def get_database_url() -> str:
    DB_DWH_HOST = os.getenv("DB_DWH_HOST")
    DB_DWH_PORT = os.getenv("DB_DWH_PORT")
    DB_DWH_USER = os.getenv("DB_DWH_USER")
    DB_DWH_PASSWORD = os.getenv("DB_DWH_PASSWORD")
    DB_DWH_DB = os.getenv("DB_DWH_DB")

    print(DB_DWH_DB)
    if not all([DB_DWH_HOST, DB_DWH_PORT, DB_DWH_USER, DB_DWH_PASSWORD, DB_DWH_DB]):
        raise ValueError(
            "Database Config variable is not set. Please check your .env file."
        )

    encoded_password = quote_plus(DB_DWH_PASSWORD) if DB_DWH_PASSWORD else ""
    return f"postgresql://{DB_DWH_USER}:{encoded_password}@{DB_DWH_HOST}:{DB_DWH_PORT}/{DB_DWH_DB}"


# this is the Alembic Config object, which provides
# access to the values within the .ini file in use.

config = context.config
# Set database URL dengan proper encoding untuk karakter @ dan %
# Gunakan quote_plus untuk encoding password yang mengandung karakter khusus
db_url = get_database_url()
# Escape % untuk ConfigParser interpolation (tapi jangan double escape)
db_url = db_url.replace("%", "%%")
config.set_main_option("sqlalchemy.url", db_url)
# Interpret the config file for Python logging.
# This line sets up loggers basically.
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# add your model's MetaData object here
# for 'autogenerate' support
# from myapp import mymodel
# target_metadata = mymodel.Base.metadata
target_metadata = Base.metadata

# other values from the config, defined by the needs of env.py,
# can be acquired:
# my_important_option = config.get_main_option("my_important_option")
# ... etc.


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode.

    This configures the context with just a URL
    and not an Engine, though an Engine is acceptable
    here as well.  By skipping the Engine creation
    we don't even need a DBAPI to be available.

    Calls to context.execute() here emit the given string to the
    script output.

    """
    # Pakai URL langsung (bukan dari configparser) agar % tidak di-unescape ganda
    url = get_database_url()
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode.

    In this scenario we need to create an Engine
    and associate a connection with the context.

    """
    # Gunakan URL dari config yang sudah di-encode dengan benar
    # untuk menghindari interpolation issues dengan karakter @ dan %
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
