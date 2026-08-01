# rotas/auth.py
# Funções de autenticação: senha (hash) + 2FA (TOTP)

import pyotp
from werkzeug.security import generate_password_hash, check_password_hash
from database.conexao import conectar


def criar_motorista(nome, usuario, senha):
    """
    Cadastra um novo motorista com senha protegida (hash) e gera o segredo do 2FA.
    Retorna o segredo TOTP (usado para configurar o app autenticador).
    """
    senha_hash = generate_password_hash(senha)
    totp_secret = pyotp.random_base32()  # chave secreta única para o 2FA

    conexao = conectar()
    cursor = conexao.cursor()
    cursor.execute("""
        INSERT INTO motorista (nome, usuario, senha_hash, totp_secret, totp_confirmado)
        VALUES (?, ?, ?, ?, 0)
    """, (nome, usuario, senha_hash, totp_secret))
    conexao.commit()
    motorista_id = cursor.lastrowid
    conexao.close()

    return {"motorista_id": motorista_id, "totp_secret": totp_secret}


def buscar_motorista_por_usuario(usuario):
    conexao = conectar()
    cursor = conexao.cursor()
    cursor.execute("SELECT * FROM motorista WHERE usuario = ?", (usuario,))
    linha = cursor.fetchone()
    conexao.close()
    return dict(linha) if linha else None


def verificar_senha(motorista, senha):
    return check_password_hash(motorista["senha_hash"], senha)


def verificar_codigo_totp(totp_secret, codigo):
    """
    Verifica se o código de 6 dígitos digitado bate com o gerado pelo app autenticador.
    """
    totp = pyotp.TOTP(totp_secret)
    return totp.verify(codigo, valid_window=1)  # tolera 1 intervalo de 30s (relógios levemente dessincronizados)


def confirmar_totp(motorista_id):
    """
    Marca que o motorista já configurou o 2FA (usado no primeiro cadastro).
    """
    conexao = conectar()
    cursor = conexao.cursor()
    cursor.execute("UPDATE motorista SET totp_confirmado = 1 WHERE id = ?", (motorista_id,))
    conexao.commit()
    conexao.close()


def gerar_uri_qrcode(totp_secret, usuario):
    """
    Gera a URI que vira QR Code para escanear no Google Authenticator / Microsoft Authenticator / Authy.
    """
    totp = pyotp.TOTP(totp_secret)
    return totp.provisioning_uri(name=usuario, issuer_name="Onibus Rodoviario")