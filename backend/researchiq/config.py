import os
from pathlib import Path

from redis import Redis
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

engine = create_engine(
    os.getenv("DATABASE_URL", "postgresql+psycopg://researchiq:researchiq-local@localhost/researchiq"),
    pool_pre_ping=True,
    connect_args={"connect_timeout": 3},
)
Session = sessionmaker(engine, expire_on_commit=False)
redis = Redis.from_url(
    os.getenv("REDIS_URL", "redis://localhost:6379/0"),
    socket_connect_timeout=2,
    socket_timeout=6,
)
storage = Path(os.getenv("STORAGE_DIR", "./papers"))
