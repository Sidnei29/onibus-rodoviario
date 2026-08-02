# database/conexao.py
# Gerencia conexão com SQLite (desenvolvimento) ou PostgreSQL (produção)

import os

DATABASE_URL = os.getenv("DATABASE_URL", "")

# Render/Railway às vezes fornece URL com prefixo 'postgres://' (legado)
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql://", 1)

_usa_postgres = DATABASE_URL.startswith("postgresql://")

# Banco injetado pelos testes (None em produção)
_conexao_teste = None


class _ConexaoTesteWrapper:
    """Wrapper que delega tudo para a conexão real mas ignora close() nos testes."""
    def __init__(self, con):
        self._con = con

    def cursor(self):
        return self._con.cursor()

    def commit(self):
        self._con.commit()

    def close(self):
        pass  # não fecha — a conexão é gerenciada pelo fixture do pytest

    def __getattr__(self, item):
        return getattr(self._con, item)


def conectar():
    # Modo de teste: retorna wrapper que ignora close()
    if _conexao_teste is not None:
        return _ConexaoTesteWrapper(_conexao_teste)

    if _usa_postgres:
        import psycopg2
        import psycopg2.extras
        conexao = psycopg2.connect(DATABASE_URL)
        conexao.autocommit = False
        # Wrapper para manter interface compatível com sqlite3
        class _PgRow(dict):
            """Permite acesso por índice e por nome, como sqlite3.Row."""
            def __getitem__(self, key):
                if isinstance(key, int):
                    return list(self.values())[key]
                return super().__getitem__(key)

        class _PgCursor:
            def __init__(self, cur):
                self._cur = cur
                self.lastrowid = None

            def execute(self, sql, params=()):
                # Converte ? para %s (psycopg2 usa %s)
                self._cur.execute(sql.replace("?", "%s"), params)
                try:
                    self.lastrowid = self._cur.fetchone()[0]
                except Exception:
                    self.lastrowid = None

            def fetchone(self):
                row = self._cur.fetchone()
                if row is None:
                    return None
                cols = [d[0] for d in self._cur.description]
                return _PgRow(zip(cols, row))

            def fetchall(self):
                rows = self._cur.fetchall()
                cols = [d[0] for d in self._cur.description]
                return [_PgRow(zip(cols, r)) for r in rows]

        class _PgConn:
            def __init__(self, conn):
                self._conn = conn

            def cursor(self):
                return _PgCursor(self._conn.cursor())

            def commit(self):
                self._conn.commit()

            def close(self):
                self._conn.close()

        return _PgConn(conexao)
    else:
        import sqlite3
        caminho = os.path.join(os.path.dirname(__file__), "onibus.db")
        conexao = sqlite3.connect(caminho)
        conexao.row_factory = sqlite3.Row
        return conexao


def criar_tabelas():
    conexao = conectar()
    cursor = conexao.cursor()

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
            foto_referencia TEXT NOT NULL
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
            horario_chegada TEXT,
            FOREIGN KEY (viagem_id) REFERENCES viagem (id)
        )""",
        """CREATE TABLE IF NOT EXISTS embarque (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            passageiro_id INTEGER NOT NULL,
            parada_id INTEGER,
            viagem_id INTEGER NOT NULL,
            tipo TEXT NOT NULL,
            horario TEXT NOT NULL,
            status_facial TEXT NOT NULL,
            FOREIGN KEY (passageiro_id) REFERENCES passageiro (id),
            FOREIGN KEY (parada_id) REFERENCES parada (id),
            FOREIGN KEY (viagem_id) REFERENCES viagem (id)
        )""",
    ]

    for stmt in stmts:
        cursor.execute(stmt)

    conexao.commit()
    conexao.close()
    print("Tabelas criadas/verificadas com sucesso.")


if __name__ == "__main__":
    criar_tabelas()
