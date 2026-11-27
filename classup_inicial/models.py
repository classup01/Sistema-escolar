from typing import Optional, List
from sqlmodel import SQLModel, Field, Relationship

class Usuario(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    nome: str
    email: str = Field(index=True, unique=True)
    senha_hash: str
    papel: str = Field(index=True)  # admin, aluno, professor

class Turma(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    nome: str = Field(index=True, unique=True)
    ano: int
    alunos: List["Aluno"] = Relationship(back_populates="turma")
    disciplinas: List["Disciplina"] = Relationship(back_populates="turma")

class Aluno(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    nome: str = Field(index=True)
    matricula: str = Field(index=True, unique=True)
    email: str = Field(default="")
    turma_id: int = Field(foreign_key="turma.id")
    usuario_id: Optional[int] = Field(default=None, foreign_key="usuario.id", unique=True)
    turma: Optional[Turma] = Relationship(back_populates="alunos")

class Professor(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    nome: str = Field(index=True)
    email: str = Field(default="")
    telefone: str = Field(default="")
    especialidade: str = Field(default="")
    usuario_id: Optional[int] = Field(default=None, foreign_key="usuario.id", unique=True)
    disciplinas: List["Disciplina"] = Relationship(back_populates="professor")

class Disciplina(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    nome: str = Field(index=True)
    carga_horaria: int = Field(default=0, ge=0)
    turma_id: int = Field(foreign_key="turma.id")
    professor_id: int = Field(foreign_key="professor.id")
    turma: Optional[Turma] = Relationship(back_populates="disciplinas")
    professor: Optional[Professor] = Relationship(back_populates="disciplinas")
    atividades: List["Atividade"] = Relationship(back_populates="disciplina")

class Atividade(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    titulo: str
    descricao: str = Field(default="")
    prazo: str = Field(default="")
    disciplina_id: int = Field(foreign_key="disciplina.id")
    disciplina: Optional[Disciplina] = Relationship(back_populates="atividades")
    notas: List["Nota"] = Relationship(back_populates="atividade")

class Nota(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    aluno_id: int = Field(foreign_key="aluno.id")
    atividade_id: int = Field(foreign_key="atividade.id")
    valor: float = Field(ge=0, le=10)
    observacao: str = Field(default="")
    atividade: Optional[Atividade] = Relationship(back_populates="notas")
