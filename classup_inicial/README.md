# ClassUp — primeira versão com áreas por perfil

Projeto escolar em FastAPI + SQLModel + SQLite + Jinja2. Compatível com Python 3.8 (usa `Optional`/`List`, sem a sintaxe `int | None`).

## Executar no Windows / PowerShell

```powershell
py -3.8 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
uvicorn main:app --reload
```

Acesse http://127.0.0.1:8000.

## Primeiro acesso administrativo

- E-mail: `admin@classup.local`
- Senha: `ClassUp123!`

Entre e crie turmas, contas de alunos/professores e disciplinas. Altere a senha inicial e `SECRET_KEY` em `main.py` antes de disponibilizar o sistema fora do computador local.

## Áreas

- **Administração:** cria turmas, contas de alunos/professores e disciplinas; lista a organização escolar.
- **Aluno:** consulta atividades e notas da própria turma.
- **Professor:** consulta suas disciplinas, publica atividades e lança notas (0 a 10) para alunos da turma vinculada.
- **Contatos:** consulta e-mail, telefone, especialidade e disciplinas dos professores.

## Observações

Este é um MVP acadêmico. Para uso real, implemente recuperação de senha, troca de senha, proteção CSRF, validações mais completas, logs e uma chave de sessão secreta por variável de ambiente. O SQLite é criado automaticamente como `classup.db`. Se já houver um banco antigo com tabelas incompatíveis, faça backup e remova `classup.db` apenas se puder descartar os dados de teste; depois reinicie o servidor.
