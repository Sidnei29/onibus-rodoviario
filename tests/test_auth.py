"""Testes para autenticação: login, sessão, proteção do painel."""
import pytest
import pyotp


def test_painel_sem_autenticacao_redireciona(client):
    """Painel deve redirecionar para / se não autenticado."""
    resp = client.get("/painel")
    assert resp.status_code == 302
    assert "/" in resp.headers["Location"]


def test_login_pagina_exibe_formulario(client):
    """GET / deve retornar 200 com formulário de login."""
    resp = client.get("/")
    assert resp.status_code == 200
    assert b"Acesso do Motorista" in resp.data or b"login" in resp.data.lower()


def test_login_credenciais_invalidas(client):
    """Login com credenciais erradas retorna 401 com mensagem genérica."""
    resp = client.post("/login", data={
        "usuario": "naoexiste",
        "senha": "senhaerrada",
        "codigo": "000000"
    })
    assert resp.status_code == 401
    assert "inválidos" in resp.data.decode("utf-8").lower()


def test_login_senha_errada(client, motorista_confirmado):
    """Senha errada retorna 401 com mensagem genérica (não revela qual campo falhou)."""
    resp = client.post("/login", data={
        "usuario": motorista_confirmado["usuario"],
        "senha": "senhaerrada",
        "codigo": "000000"
    })
    assert resp.status_code == 401
    body = resp.data.decode("utf-8")
    # Mensagem genérica — não deve revelar que só a senha está errada
    assert "usuário" in body.lower() or "inválidos" in body.lower()


def test_login_2fa_invalido(client, motorista_confirmado):
    """Senha correta mas código 2FA errado retorna 401."""
    resp = client.post("/login", data={
        "usuario": motorista_confirmado["usuario"],
        "senha": motorista_confirmado["senha"],
        "codigo": "000000"
    })
    assert resp.status_code == 401


def test_login_completo_sucesso(client, motorista_confirmado):
    """Login com credenciais + 2FA corretos redireciona para /painel."""
    totp = pyotp.TOTP(motorista_confirmado["totp_secret"])
    resp = client.post("/login", data={
        "usuario": motorista_confirmado["usuario"],
        "senha": motorista_confirmado["senha"],
        "codigo": totp.now()
    })
    assert resp.status_code == 302
    assert "painel" in resp.headers["Location"]


def test_painel_acessivel_apos_login(client, motorista_confirmado):
    """Após login válido, /painel retorna 200."""
    totp = pyotp.TOTP(motorista_confirmado["totp_secret"])
    client.post("/login", data={
        "usuario": motorista_confirmado["usuario"],
        "senha": motorista_confirmado["senha"],
        "codigo": totp.now()
    })
    resp = client.get("/painel")
    assert resp.status_code == 200


def test_logout_limpa_sessao(client, motorista_confirmado):
    """Após logout, /painel deve redirecionar novamente."""
    totp = pyotp.TOTP(motorista_confirmado["totp_secret"])
    client.post("/login", data={
        "usuario": motorista_confirmado["usuario"],
        "senha": motorista_confirmado["senha"],
        "codigo": totp.now()
    })
    client.get("/logout")
    resp = client.get("/painel")
    assert resp.status_code == 302


def test_nome_motorista_no_painel(client, motorista_confirmado):
    """Nome do motorista deve aparecer no HTML do painel após login."""
    totp = pyotp.TOTP(motorista_confirmado["totp_secret"])
    client.post("/login", data={
        "usuario": motorista_confirmado["usuario"],
        "senha": motorista_confirmado["senha"],
        "codigo": totp.now()
    })
    resp = client.get("/painel")
    assert b"Motorista Teste" in resp.data
