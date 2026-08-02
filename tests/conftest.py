"""
Fixtures compartilhadas para os testes.
Usa banco SQLite em memória para isolamento total.
"""
import os
import sys
import pytest

# Garante que o diretório raiz está no path
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

# Define variáveis de ambiente ANTES de importar o app
os.environ["FLASK_SECRET_KEY"] = "chave-de-teste-nao-usar-em-producao"
os.environ["FLASK_DEBUG"] = "False"
# Aponta para banco em memória
os.environ["DATABASE_URL"] = ""  # força SQLite

import sqlite3
from database import conexao as _conexao_module


def _criar_banco_memoria():
    """Cria e retorna uma conexão SQLite em memória com o schema completo."""
    con = sqlite3.connect(":memory:")
    con.row_factory = sqlite3.Row
    cur = con.cursor()
    stmts = [
        """CREATE TABLE IF NOT EXISTS motorista (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            usuario TEXT UNIQUE NOT NULL,
            senha_hash TEXT NOT NULL,
            totp_secret TEXT NOT NULL,
            totp_confirmado INTEGER DEFAULT 0
        )""",
        """CREATE TABLE IF NOT EXISTS passageiro (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            cpf TEXT UNIQUE NOT NULL,
            telefone TEXT,
            foto_referencia TEXT NOT NULL DEFAULT ''
        )""",
        """CREATE TABLE IF NOT EXISTS viagem (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            origem TEXT NOT NULL,
            destino TEXT NOT NULL,
            data_hora_saida TEXT NOT NULL,
            status TEXT DEFAULT 'em_andamento'
        )""",
        """CREATE TABLE IF NOT EXISTS parada (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            viagem_id INTEGER NOT NULL,
            local TEXT NOT NULL,
            duracao_minutos INTEGER NOT NULL,
            ordem INTEGER NOT NULL,
            horario_chegada TEXT
        )""",
        """CREATE TABLE IF NOT EXISTS embarque (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            passageiro_id INTEGER NOT NULL,
            parada_id INTEGER,
            viagem_id INTEGER NOT NULL,
            tipo TEXT NOT NULL,
            horario TEXT NOT NULL,
            status_facial TEXT NOT NULL
        )""",
    ]
    for stmt in stmts:
        cur.execute(stmt)
    con.commit()
    return con


@pytest.fixture
def banco():
    """Banco SQLite em memória isolado por teste."""
    con = _criar_banco_memoria()
    _conexao_module._conexao_teste = con
    yield con
    con.close()
    _conexao_module._conexao_teste = None


@pytest.fixture
def client(banco):
    """Flask test client com banco em memória."""
    import app as app_module
    app_module.app.config["TESTING"] = True
    app_module.app.config["WTF_CSRF_ENABLED"] = False
    # Desabilita rate limiting nos testes
    app_module.limiter.enabled = False
    with app_module.app.test_client() as c:
        yield c
    app_module.limiter.enabled = True


@pytest.fixture
def motorista_confirmado(banco):
    """Cria um motorista com 2FA confirmado no banco de teste."""
    from werkzeug.security import generate_password_hash
    import pyotp
    secret = pyotp.random_base32()
    cur = banco.cursor()
    cur.execute("""
        INSERT INTO motorista (nome, usuario, senha_hash, totp_secret, totp_confirmado)
        VALUES (?, ?, ?, ?, 1)
    """, ("Motorista Teste", "teste", generate_password_hash("senha123"), secret))
    banco.commit()
    return {"usuario": "teste", "senha": "senha123", "totp_secret": secret}
