from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker

# TCP keepalives catch dead sockets without a per-checkout round trip.
_KEEPALIVE = {"keepalives": 1, "keepalives_idle": 30, "keepalives_interval": 10}


def create_database_engine(url: str) -> Engine:
    # One pool for the process. Supabase caps connections, so the pool is bounded
    # and pre-pinged to survive the pooler closing idle sockets.
    return create_engine(url, pool_pre_ping=True, pool_size=5, max_overflow=5)


def create_read_engine(url: str) -> Engine:
    """Pool for retrieval, which only reads.

    Autocommit drops the BEGIN/ROLLBACK pair around every search, and recycling
    plus keepalives replace the pre-ping, so a query costs one network round trip
    instead of three (~300 ms → ~80 ms against a remote Supabase region).
    """
    return create_engine(
        url,
        isolation_level="AUTOCOMMIT",
        pool_pre_ping=False,
        pool_recycle=300,
        pool_size=5,
        max_overflow=5,
        connect_args=_KEEPALIVE,
    )


def create_session_factory(engine: Engine) -> sessionmaker[Session]:
    return sessionmaker(bind=engine, expire_on_commit=False)
