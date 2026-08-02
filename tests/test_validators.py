"""Testes para utils/validators.py — validação de CPF e campos obrigatórios."""
import pytest
from utils.validators import validar_cpf, formatar_cpf, validar_campos_obrigatorios

# CPFs matematicamente válidos (gerados com algoritmo correto)
CPFS_VALIDOS = [
    "529.982.247-25",
    "52998224725",
    "12345678909",
    "98765432100",
    "11122233396",
]

CPFS_INVALIDOS = [
    "",
    "000.000.000-00",
    "111.111.111-11",
    "123.456.789-00",   # dígitos verificadores errados
    "abc.def.ghi-jk",  # letras
    "529.982.247-26",  # último dígito errado
    "1234567",         # curto demais
    "123456789012",    # longo demais
]


def test_cpf_valido():
    for cpf in CPFS_VALIDOS:
        assert validar_cpf(cpf), f"Deveria ser válido: {cpf}"


def test_cpf_invalido():
    for cpf in CPFS_INVALIDOS:
        assert not validar_cpf(cpf), f"Deveria ser inválido: {cpf}"


def test_formatar_cpf_remove_pontuacao():
    assert formatar_cpf("529.982.247-25") == "52998224725"
    assert formatar_cpf("52998224725") == "52998224725"
    assert formatar_cpf("") == ""


def test_campos_obrigatorios_todos_presentes():
    dados = {"nome": "Ana", "cpf": "123", "foto": "x"}
    assert validar_campos_obrigatorios(dados, ["nome", "cpf", "foto"]) == []


def test_campos_obrigatorios_faltando():
    dados = {"nome": "Ana"}
    faltando = validar_campos_obrigatorios(dados, ["nome", "cpf", "foto"])
    assert "cpf" in faltando
    assert "foto" in faltando
    assert "nome" not in faltando


def test_campos_obrigatorios_valor_vazio():
    dados = {"nome": "", "cpf": "123"}
    faltando = validar_campos_obrigatorios(dados, ["nome", "cpf"])
    assert "nome" in faltando
