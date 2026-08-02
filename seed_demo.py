"""
Script de seed para dados de demonstração.
Execução: python seed_demo.py

Credenciais do motorista demo:
  usuário: demo
  senha:   4NPBHZEFEKYZIIWZO5AJORRWEVSBISNG

  2FA:     ATIVO — secret exibido no terminal ao rodar pela primeira vez
"""
import sys
import os

# Garante que o diretório raiz está no path
sys.path.insert(0, os.path.dirname(__file__))

from database.conexao import conectar, criar_tabelas
from werkzeug.security import generate_password_hash
import pyotp


VIAGENS = [
    {
        "id": 1,
        "origem": "São Paulo - Terminal Tietê",
        "destino": "Campo Grande - MS",
        "data_hora_saida": "2026-08-10 08:00:00",
    },
    {
        "id": 2,
        "origem": "São Paulo - Terminal Barra Funda",
        "destino": "Foz do Iguaçu - PR",
        "data_hora_saida": "2026-08-11 06:30:00",
    },
]

PARADAS = [
    # Viagem 1: SP → Campo Grande
    {"id": 1, "viagem_id": 1, "local": "Sorocaba - SP",       "duracao_minutos": 20, "ordem": 1},
    {"id": 2, "viagem_id": 1, "local": "Marília - SP",         "duracao_minutos": 20, "ordem": 2},
    {"id": 3, "viagem_id": 1, "local": "Presidente Prudente - SP", "duracao_minutos": 20, "ordem": 3},
    # Viagem 2: SP → Foz do Iguaçu
    {"id": 4, "viagem_id": 2, "local": "Curitiba - PR",        "duracao_minutos": 20, "ordem": 1},
    {"id": 5, "viagem_id": 2, "local": "Ponta Grossa - PR",    "duracao_minutos": 20, "ordem": 2},
    {"id": 6, "viagem_id": 2, "local": "Cascavel - PR",        "duracao_minutos": 20, "ordem": 3},
]

PASSAGEIROS = [
    {"id": 1, "nome": "Ana Beatriz Souza",  "cpf": "52998224725", "telefone": "(11) 98765-4321"},
    {"id": 2, "nome": "Carlos Eduardo Lima","cpf": "34148198830", "telefone": "(11) 91234-5678"},
    {"id": 3, "nome": "Fernanda Oliveira",  "cpf": "46836484830", "telefone": "(21) 99876-5432"},
    {"id": 4, "nome": "Gustavo Henrique",   "cpf": "60545832180", "telefone": "(31) 98765-0001"},
    {"id": 5, "nome": "Maria Clara Santos", "cpf": "10480560460", "telefone": "(41) 91111-2222"},
]


def _migrar_banco(con):
    """Adiciona colunas que podem não existir em bancos criados antes das migrações."""
    cur = con.cursor()
    # Verifica se foto_referencia existe na tabela passageiro
    cur.execute("PRAGMA table_info(passageiro)")
    colunas = [row["name"] for row in cur.fetchall()]
    if "foto_referencia" not in colunas:
        cur.execute("ALTER TABLE passageiro ADD COLUMN foto_referencia TEXT NOT NULL DEFAULT ''")
        con.commit()
        print("   Migração: coluna 'foto_referencia' adicionada à tabela passageiro.")


def seed():
    criar_tabelas()
    con = conectar()
    _migrar_banco(con)
    cur = con.cursor()

    totp_secret = pyotp.random_base32()
    # Motorista demo — com 2FA ativo
    cur.execute("""
        INSERT OR IGNORE INTO motorista (id, nome, usuario, senha_hash, totp_secret, totp_confirmado)
        VALUES (1, 'Motorista Demo', 'demo', ?, ?, 1)
    """, (generate_password_hash("demo123"), totp_secret))

    # Viagens
    for v in VIAGENS:
        cur.execute("""
            INSERT OR IGNORE INTO viagem (id, origem, destino, data_hora_saida, status)
            VALUES (?, ?, ?, ?, 'em_andamento')
        """, (v["id"], v["origem"], v["destino"], v["data_hora_saida"]))

    # Paradas
    for p in PARADAS:
        cur.execute("""
            INSERT OR IGNORE INTO parada (id, viagem_id, local, duracao_minutos, ordem)
            VALUES (?, ?, ?, ?, ?)
        """, (p["id"], p["viagem_id"], p["local"], p["duracao_minutos"], p["ordem"]))

    # Passageiros (foto placeholder)
    for p in PASSAGEIROS:
        cur.execute("""
            INSERT OR IGNORE INTO passageiro (id, nome, cpf, telefone, foto_referencia)
            VALUES (?, ?, ?, ?, 'usuarios/placeholder.jpg')
        """, (p["id"], p["nome"], p["cpf"], p["telefone"]))

    con.commit()

    # Busca o secret antes de fechar a conexão
    cur.execute("SELECT totp_secret FROM motorista WHERE usuario = 'demo'")
    row = cur.fetchone()
    con.close()

    print("✅ Seed de demonstração aplicado com sucesso.")
    print("   Motorista demo — usuário: demo | senha: demo123 | 2FA: ATIVO")
    if row:
        secret = row["totp_secret"]
        uri = pyotp.TOTP(secret).provisioning_uri(name="demo", issuer_name="Onibus Rodoviario")
        print(f"\n   Configure o 2FA no Google Authenticator:")
        print(f"   Secret manual: {secret}")
        print(f"   URI (QR code): {uri}")
        print("\n   Dica: cole a URI em https://qr.io ou use o secret manual no app autenticador.")


if __name__ == "__main__":
    seed()
