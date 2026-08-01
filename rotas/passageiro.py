# rotas/passageiro.py
from database.conexao import conectar


def criar_passageiro(nome, cpf, telefone, foto_referencia):
    conexao = conectar()
    cursor = conexao.cursor()
    cursor.execute("""
        INSERT INTO passageiro (nome, cpf, telefone, foto_referencia)
        VALUES (?, ?, ?, ?)
    """, (nome, cpf, telefone, foto_referencia))
    conexao.commit()
    passageiro_id = cursor.lastrowid
    conexao.close()
    return passageiro_id


def buscar_passageiro_por_cpf(cpf):
    conexao = conectar()
    cursor = conexao.cursor()
    cursor.execute("SELECT * FROM passageiro WHERE cpf = ?", (cpf,))
    linha = cursor.fetchone()
    conexao.close()
    return dict(linha) if linha else None


def buscar_passageiro_por_id(passageiro_id):
    conexao = conectar()
    cursor = conexao.cursor()
    cursor.execute("SELECT * FROM passageiro WHERE id = ?", (passageiro_id,))
    linha = cursor.fetchone()
    conexao.close()
    return dict(linha) if linha else None


def listar_passageiros():
    conexao = conectar()
    cursor = conexao.cursor()
    cursor.execute("SELECT id, nome, cpf, telefone FROM passageiro ORDER BY nome ASC")
    resultado = [dict(linha) for linha in cursor.fetchall()]
    conexao.close()
    return resultado