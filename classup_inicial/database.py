from pathlib import Path
from typing import Generator
from fastapi import Depends
from sqlmodel import SQLModel, Session, create_engine
import models

BASE_DIR = Path(__file__).resolve().parent
engine = create_engine("sqlite:///" + str(BASE_DIR / "classup.db"), connect_args={"check_same_thread": False})

def criar_banco_tabelas():
    SQLModel.metadata.create_all(engine)

def get_sessao() -> Generator[Session, None, None]:
    with Session(engine) as session:
        yield session

SessionDep = Depends(get_sessao)
