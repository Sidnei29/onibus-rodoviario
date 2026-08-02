"""Testes para endpoint de cadastro de passageiros."""
import pytest
import io


def _foto_fake():
    """Retorna um arquivo de imagem mínimo (PNG 1x1 pixel)."""
    # PNG 1x1 pixel transparente em bytes
    png_bytes = (
        b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01'
        b'\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15\xc4\x89'
        b'\x00\x00\x00\nIDATx\x9cc\x00\x01\x00\x00\x05\x00\x01'
        b'\r\n-\xb4\x00\x00\x00\x00IEND\xaeB`\x82'
    )
    return (io.BytesIO(png_bytes), "foto.png")


def test_cadastrar_passageiro_cpf_invalido(client):
    foto, nome_arquivo = _foto_fake()
    resp = client.post("/passageiro/cadastrar", content_type="multipart/form-data", data={
        "nome": "Teste Silva",
        "cpf": "123.456.789-00",  # inválido
        "telefone": "(11) 99999-0000",
        "foto": (foto, nome_arquivo, "image/png"),
    })
    assert resp.status_code == 422
    assert "CPF" in resp.get_json().get("erro", "")


def test_cadastrar_passageiro_campos_obrigatorios(client):
    """Sem CPF deve retornar 400."""
    resp = client.post("/passageiro/cadastrar", data={
        "nome": "Teste",
    }, content_type="multipart/form-data")
    assert resp.status_code == 400


def test_cadastrar_passageiro_nome_longo(client):
    foto, nome_arquivo = _foto_fake()
    resp = client.post("/passageiro/cadastrar", content_type="multipart/form-data", data={
        "nome": "A" * 121,
        "cpf": "52998224725",
        "foto": (foto, nome_arquivo, "image/png"),
    })
    assert resp.status_code == 422
    assert "nome" in resp.get_json().get("erro", "").lower()


def test_cadastrar_passageiro_telefone_longo(client):
    foto, nome_arquivo = _foto_fake()
    resp = client.post("/passageiro/cadastrar", content_type="multipart/form-data", data={
        "nome": "Teste Silva",
        "cpf": "52998224725",
        "telefone": "9" * 21,
        "foto": (foto, nome_arquivo, "image/png"),
    })
    assert resp.status_code == 422
    assert "telefone" in resp.get_json().get("erro", "").lower()


def test_listar_passageiros(client):
    resp = client.get("/passageiro/listar")
    assert resp.status_code == 200
    assert isinstance(resp.get_json(), list)
