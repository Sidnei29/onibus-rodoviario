"""Funções de validação de entrada de dados."""


def formatar_cpf(cpf: str) -> str:
    """Remove pontuação e retorna apenas os 11 dígitos."""
    return "".join(c for c in cpf if c.isdigit())


def validar_cpf(cpf: str) -> bool:
    """
    Valida formato e dígitos verificadores do CPF.
    Retorna True se válido, False para qualquer entrada inválida.
    """
    cpf = formatar_cpf(cpf)

    if len(cpf) != 11 or not cpf.isdigit():
        return False

    # Rejeita sequências repetidas (000...0, 111...1, etc.)
    if len(set(cpf)) == 1:
        return False

    # 1º dígito verificador
    soma = sum(int(cpf[i]) * (10 - i) for i in range(9))
    resto = (soma * 10) % 11
    if resto == 10 or resto == 11:
        resto = 0
    if resto != int(cpf[9]):
        return False

    # 2º dígito verificador
    soma = sum(int(cpf[i]) * (11 - i) for i in range(10))
    resto = (soma * 10) % 11
    if resto == 10 or resto == 11:
        resto = 0
    if resto != int(cpf[10]):
        return False

    return True


def validar_campos_obrigatorios(dados: dict, campos: list) -> list:
    """
    Retorna lista de campos ausentes ou vazios.
    Lista vazia significa que tudo está OK.
    """
    return [campo for campo in campos if not dados.get(campo)]
