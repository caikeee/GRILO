from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
import os
from urllib.parse import urlparse

# No Railway, DATABASE_URL vem do painel: pode vir com espaco/aspas ao colar,
# ou vazia (variavel criada sem valor). Normaliza antes de montar a engine.
_raw_db_url = os.getenv("DATABASE_URL", "") or ""
DATABASE_URL = _raw_db_url.strip().strip('"').strip("'") or "sqlite:///./grilo.db"

# O driver instalado e o psycopg2 (requirements.txt). Provedores entregam a URL
# como "postgres://" ou "postgresql+psycopg://" (driver v3), que quebra o boot.
for _prefix in ("postgres://", "postgresql://", "postgresql+psycopg://"):
    if DATABASE_URL.startswith(_prefix):
        DATABASE_URL = "postgresql+psycopg2://" + DATABASE_URL[len(_prefix):]
        break

def _db_target_sanitizado(url: str) -> str:
    """Destino do banco p/ log de deploy: esquema+host+porta+banco. NUNCA a senha."""
    try:
        parsed = urlparse(url)
        if parsed.scheme.startswith("sqlite"):
            return url
        port = f":{parsed.port}" if parsed.port else ""
        db_name = (parsed.path or "").lstrip("/") or "?"
        return f"{parsed.scheme}://{parsed.hostname or '?host?'}{port}/{db_name}"
    except Exception:
        return "(nao foi possivel interpretar a DATABASE_URL)"


print(f"[database] destino do banco: {_db_target_sanitizado(DATABASE_URL)}", flush=True)

_engine_kwargs = {"pool_pre_ping": True} if "sqlite" not in DATABASE_URL else {}
engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False} if "sqlite" in DATABASE_URL else {},
    echo=False,
    **_engine_kwargs
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
