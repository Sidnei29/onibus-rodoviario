# database/conexao.py
# Cria e gerencia a conexão com o banco SQLite

import sqlite3
import os

CAMINHO_BANCO = os.path.join(os.path.dirname(__file__), "onibus.db")


def conectar():
    conexao = sqlite3.connect(CAMINHO_BANCO)
    conexao.row_factory = sqlite3.Row  # permite acessar colunas pelo nome
    return conexao


def criar_tabelas():
    conexao = conectar()
    cursor = conexao.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS motorista (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            usuario TEXT UNIQUE NOT NULL,
            senha_hash TEXT NOT NULL,
            totp_secret TEXT NOT NULL,
            totp_confirmado INTEGER DEFAULT 0
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS passageiro (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            cpf TEXT UNIQUE,
            telefone TEXT
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS embarque (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            passageiro_id TEXT NOT NULL,
            parada_id INTEGER,
            viagem_id INTEGER NOT NULL,
            tipo TEXT NOT NULL,
            horario TEXT NOT NULL,
            status_facial TEXT NOT NULL,
            FOREIGN KEY (viagem_id) REFERENCES viagem (id),
            FOREIGN KEY (parada_id) REFERENCES parada (id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS viagem (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            origem TEXT NOT NULL,
            destino TEXT NOT NULL,
            data_hora_saida TEXT NOT NULL,
            status TEXT DEFAULT 'em_andamento'
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS parada (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            viagem_id INTEGER NOT NULL,
            local TEXT NOT NULL,
            duracao_minutos INTEGER NOT NULL,
            ordem INTEGER NOT NULL,
            horario_chegada TEXT,
            FOREIGN KEY (viagem_id) REFERENCES viagem (id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS embarque (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            passageiro_id INTEGER NOT NULL,
            parada_id INTEGER,
            viagem_id INTEGER NOT NULL,
            tipo TEXT NOT NULL,          -- 'entrada' ou 'saida'
            horario TEXT NOT NULL,
            status_facial TEXT NOT NULL, -- 'autenticado', 'nao_reconhecido', etc
            FOREIGN KEY (passageiro_id) REFERENCES passageiro (id),
            FOREIGN KEY (parada_id) REFERENCES parada (id),
            FOREIGN KEY (viagem_id) REFERENCES viagem (id)
        )
    """)

    conexao.commit()
    conexao.close()
    print("Tabelas criadas/verificadas com sucesso.")


if __name__ == "__main__":
    criar_tabelas()