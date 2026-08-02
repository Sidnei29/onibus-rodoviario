"""Testes para endpoints de viagem e paradas."""
import pytest
import json


def test_criar_viagem(client):
    resp = client.post("/viagem", json={
        "origem": "São Paulo",
        "destino": "Campo Grande",
        "data_hora_saida": "2026-09-01 08:00:00"
    })
    assert resp.status_code == 201
    data = resp.get_json()
    assert "viagem_id" in data


def test_criar_viagem_campos_faltando(client):
    resp = client.post("/viagem", json={"origem": "São Paulo"})
    assert resp.status_code == 400


def test_buscar_viagem(client):
    # Cria viagem primeiro
    r = client.post("/viagem", json={
        "origem": "SP", "destino": "RJ", "data_hora_saida": "2026-09-02 10:00:00"
    })
    viagem_id = r.get_json()["viagem_id"]

    resp = client.get(f"/viagem/{viagem_id}")
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["origem"] == "SP"
    assert data["destino"] == "RJ"


def test_buscar_viagem_inexistente(client):
    resp = client.get("/viagem/99999")
    assert resp.status_code == 404


def test_criar_parada(client):
    r = client.post("/viagem", json={
        "origem": "SP", "destino": "BH", "data_hora_saida": "2026-09-03 07:00:00"
    })
    viagem_id = r.get_json()["viagem_id"]

    resp = client.post(f"/viagem/{viagem_id}/parada", json={
        "local": "Sorocaba", "duracao_minutos": 20, "ordem": 1
    })
    assert resp.status_code == 201
    assert "parada_id" in resp.get_json()


def test_criar_parada_viagem_inexistente(client):
    resp = client.post("/viagem/99999/parada", json={
        "local": "Sorocaba", "duracao_minutos": 20, "ordem": 1
    })
    assert resp.status_code == 404


def test_viagem_inclui_paradas(client):
    r = client.post("/viagem", json={
        "origem": "SP", "destino": "Curitiba", "data_hora_saida": "2026-09-04 06:00:00"
    })
    viagem_id = r.get_json()["viagem_id"]
    client.post(f"/viagem/{viagem_id}/parada", json={
        "local": "Registro", "duracao_minutos": 15, "ordem": 1
    })

    resp = client.get(f"/viagem/{viagem_id}")
    data = resp.get_json()
    assert len(data["paradas"]) == 1
    assert data["paradas"][0]["local"] == "Registro"
