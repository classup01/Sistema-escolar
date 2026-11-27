from contextlib import asynccontextmanager
from hashlib import pbkdf2_hmac
from secrets import token_hex

from fastapi import FastAPI, Form, Request, Depends, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlmodel import Session, select
from starlette.middleware.sessions import SessionMiddleware

from database import engine, criar_banco_tabelas
from models import Usuario, Aluno, Turma, Professor, Disciplina, Atividade, Nota


SECRET_KEY = "troque-esta-chave-antes-de-publicar"
ADMIN_EMAIL = "admin@classup.local"
ADMIN_SENHA = "ClassUp123!"
ROUNDS = 200000


def hash_senha(senha):
    salt = token_hex(16)
    digest = pbkdf2_hmac(
        "sha256",
        senha.encode(),
        salt.encode(),
        ROUNDS,
    ).hex()

    return salt + "$" + digest


def verificar_senha(senha, armazenada):
    try:
        salt, digest = armazenada.split("$", 1)

        tentativa = pbkdf2_hmac(
            "sha256",
            senha.encode(),
            salt.encode(),
            ROUNDS,
        ).hex()

        return tentativa == digest

    except ValueError:
        return False


@asynccontextmanager
async def lifespan(app: FastAPI):
    criar_banco_tabelas()

    with Session(engine) as s:
        administrador = s.exec(
            select(Usuario).where(Usuario.email == ADMIN_EMAIL)
        ).first()

        if not administrador:
            administrador = Usuario(
                nome="Administrador",
                email=ADMIN_EMAIL,
                senha_hash=hash_senha(ADMIN_SENHA),
                papel="admin",
            )

            s.add(administrador)
            s.commit()

    yield


app = FastAPI(title="ClassUp", lifespan=lifespan)

app.add_middleware(
    SessionMiddleware,
    secret_key=SECRET_KEY,
    same_site="lax",
    https_only=False,
)

app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")


def sessao():
    with Session(engine) as s:
        yield s


def usuario_atual(request: Request, s: Session):
    usuario_id = request.session.get("usuario_id")

    if usuario_id:
        return s.get(Usuario, usuario_id)

    return None


def exigir(request: Request, s: Session, papeis):
    usuario = usuario_atual(request, s)

    if not usuario:
        raise HTTPException(
            status_code=303,
            detail="Faça login",
            headers={"Location": "/login"},
        )

    if usuario.papel not in papeis:
        raise HTTPException(
            status_code=403,
            detail="Acesso não permitido",
        )

    return usuario


def render(request: Request, nome: str, **contexto):
    return templates.TemplateResponse(
        request=request,
        name=nome,
        context=contexto,
    )


@app.get("/", response_class=HTMLResponse)
def inicio(request: Request, s: Session = Depends(sessao)):
    usuario = usuario_atual(request, s)

    return render(
        request,
        "index.html",
        usuario=usuario,
    )


@app.get("/login", response_class=HTMLResponse)
def login_page(request: Request):
    return render(
        request,
        "login.html",
        erro="",
    )


@app.post("/login")
def login(
    request: Request,
    email: str = Form(...),
    senha: str = Form(...),
    s: Session = Depends(sessao),
):
    email = email.strip().lower()

    usuario = s.exec(
        select(Usuario).where(Usuario.email == email)
    ).first()

    if not usuario or not verificar_senha(senha, usuario.senha_hash):
        return render(
            request,
            "login.html",
            erro="E-mail ou senha inválidos.",
        )

    request.session["usuario_id"] = usuario.id

    return RedirectResponse(
        "/painel",
        status_code=303,
    )


@app.post("/logout")
def logout(request: Request):
    request.session.clear()

    return RedirectResponse(
        "/",
        status_code=303,
    )


@app.get("/painel", response_class=HTMLResponse)
def painel(request: Request, s: Session = Depends(sessao)):
    usuario = exigir(
        request,
        s,
        ["admin", "aluno", "professor"],
    )

    contexto = {
        "usuario": usuario,
    }

    if usuario.papel == "admin":
        contexto.update(
            turmas=s.exec(select(Turma)).all(),
            alunos=s.exec(select(Aluno)).all(),
            professores=s.exec(select(Professor)).all(),
            disciplinas=s.exec(select(Disciplina)).all(),
        )

        return render(request, "admin.html", **contexto)

    if usuario.papel == "aluno":
        aluno = s.exec(
            select(Aluno).where(Aluno.usuario_id == usuario.id)
        ).first()

        contexto.update(
            aluno=aluno,
            atividades=[],
            notas=[],
        )

        if aluno:
            disciplinas = s.exec(
                select(Disciplina).where(
                    Disciplina.turma_id == aluno.turma_id
                )
            ).all()

            disciplina_ids = [
                disciplina.id for disciplina in disciplinas
            ]

            if disciplina_ids:
                contexto["atividades"] = s.exec(
                    select(Atividade).where(
                        Atividade.disciplina_id.in_(disciplina_ids)
                    )
                ).all()

            contexto["notas"] = s.exec(
                select(Nota).where(Nota.aluno_id == aluno.id)
            ).all()

        return render(request, "aluno.html", **contexto)

    professor = s.exec(
        select(Professor).where(Professor.usuario_id == usuario.id)
    ).first()

    disciplinas = []

    if professor:
        disciplinas = s.exec(
            select(Disciplina).where(
                Disciplina.professor_id == professor.id
            )
        ).all()

    contexto.update(
        professor=professor,
        disciplinas=disciplinas,
        atividades=s.exec(select(Atividade)).all(),
        alunos=s.exec(select(Aluno)).all(),
    )

    return render(request, "professor.html", **contexto)


@app.post("/admin/turma")
def criar_turma(
    request: Request,
    nome: str = Form(...),
    ano: int = Form(...),
    s: Session = Depends(sessao),
):
    exigir(request, s, ["admin"])

    turma = Turma(
        nome=nome.strip(),
        ano=ano,
    )

    s.add(turma)
    s.commit()

    return RedirectResponse("/painel", status_code=303)


@app.post("/admin/aluno")
def criar_aluno(
    request: Request,
    nome: str = Form(...),
    email: str = Form(...),
    senha: str = Form(...),
    matricula: str = Form(...),
    turma_id: int = Form(...),
    s: Session = Depends(sessao),
):
    exigir(request, s, ["admin"])

    nome = nome.strip()
    email = email.strip().lower()
    matricula = matricula.strip()

    if s.exec(select(Usuario).where(Usuario.email == email)).first():
        raise HTTPException(
            status_code=400,
            detail="Este e-mail já está cadastrado.",
        )

    if s.exec(select(Aluno).where(Aluno.matricula == matricula)).first():
        raise HTTPException(
            status_code=400,
            detail="Esta matrícula já está cadastrada.",
        )

    turma = s.get(Turma, turma_id)

    if not turma:
        raise HTTPException(
            status_code=400,
            detail="Selecione uma turma válida para o aluno.",
        )

    try:
        usuario = Usuario(
            nome=nome,
            email=email,
            senha_hash=hash_senha(senha),
            papel="aluno",
        )

        s.add(usuario)
        s.flush()

        aluno = Aluno(
            nome=nome,
            matricula=matricula,
            email=email,
            turma_id=turma.id,
            usuario_id=usuario.id,
        )

        s.add(aluno)
        s.commit()

    except Exception:
        s.rollback()
        raise

    return RedirectResponse("/painel", status_code=303)


@app.post("/admin/professor")
def criar_professor(
    request: Request,
    nome: str = Form(...),
    email: str = Form(...),
    senha: str = Form(...),
    telefone: str = Form(""),
    especialidade: str = Form(""),
    s: Session = Depends(sessao),
):
    exigir(request, s, ["admin"])

    nome = nome.strip()
    email = email.strip().lower()
    telefone = telefone.strip()
    especialidade = especialidade.strip()

    if s.exec(select(Usuario).where(Usuario.email == email)).first():
        raise HTTPException(
            status_code=400,
            detail="Este e-mail já está cadastrado.",
        )

    try:
        usuario = Usuario(
            nome=nome,
            email=email,
            senha_hash=hash_senha(senha),
            papel="professor",
        )

        s.add(usuario)
        s.flush()

        professor = Professor(
            nome=nome,
            email=email,
            telefone=telefone,
            especialidade=especialidade,
            usuario_id=usuario.id,
        )

        s.add(professor)
        s.commit()

    except Exception:
        s.rollback()
        raise

    return RedirectResponse("/painel", status_code=303)


@app.post("/admin/disciplina")
def criar_disciplina(
    request: Request,
    nome: str = Form(...),
    carga_horaria: int = Form(0),
    turma_id: int = Form(...),
    professor_id: int = Form(...),
    s: Session = Depends(sessao),
):
    exigir(request, s, ["admin"])

    disciplina = Disciplina(
        nome=nome.strip(),
        carga_horaria=carga_horaria,
        turma_id=turma_id,
        professor_id=professor_id,
    )

    s.add(disciplina)
    s.commit()

    return RedirectResponse("/painel", status_code=303)


@app.post("/professor/atividade")
def criar_atividade(
    request: Request,
    titulo: str = Form(...),
    descricao: str = Form(""),
    prazo: str = Form(""),
    disciplina_id: int = Form(...),
    s: Session = Depends(sessao),
):
    usuario = exigir(request, s, ["professor"])

    professor = s.exec(
        select(Professor).where(
            Professor.usuario_id == usuario.id
        )
    ).first()

    disciplina = s.get(Disciplina, disciplina_id)

    if (
        not professor
        or not disciplina
        or disciplina.professor_id != professor.id
    ):
        raise HTTPException(
            status_code=403,
            detail="Disciplina não pertence ao professor.",
        )

    atividade = Atividade(
        titulo=titulo.strip(),
        descricao=descricao.strip(),
        prazo=prazo,
        disciplina_id=disciplina_id,
    )

    s.add(atividade)
    s.commit()

    return RedirectResponse("/painel", status_code=303)


@app.post("/professor/nota")
def lancar_nota(
    request: Request,
    aluno_id: int = Form(...),
    atividade_id: int = Form(...),
    valor: float = Form(...),
    observacao: str = Form(""),
    s: Session = Depends(sessao),
):
    usuario = exigir(request, s, ["professor"])

    professor = s.exec(
        select(Professor).where(
            Professor.usuario_id == usuario.id
        )
    ).first()

    aluno = s.get(Aluno, aluno_id)
    atividade = s.get(Atividade, atividade_id)

    if (
        not professor
        or not aluno
        or not atividade
        or atividade.disciplina.professor_id != professor.id
        or atividade.disciplina.turma_id != aluno.turma_id
    ):
        raise HTTPException(
            status_code=403,
            detail="Aluno ou atividade não correspondem às turmas do professor.",
        )

    if valor < 0 or valor > 10:
        raise HTTPException(
            status_code=422,
            detail="A nota deve estar entre 0 e 10.",
        )

    nota = Nota(
        aluno_id=aluno_id,
        atividade_id=atividade_id,
        valor=valor,
        observacao=observacao.strip(),
    )

    s.add(nota)
    s.commit()

    return RedirectResponse("/painel", status_code=303)


@app.get("/contatos", response_class=HTMLResponse)
def contatos(request: Request, s: Session = Depends(sessao)):
    usuario = exigir(
        request,
        s,
        ["aluno", "professor", "admin"],
    )

    return render(
        request,
        "contatos.html",
        usuario=usuario,
        professores=s.exec(select(Professor)).all(),
        disciplinas=s.exec(select(Disciplina)).all(),
    )