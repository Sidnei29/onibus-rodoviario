# rotas/embarque.py
from datetime import datetime
from database.conexao import conectar
import logging

logger = logging.getLogger(__name__)


def registrar_embarque(passageiro_id, viagem_id, parada_id, tipo, status_facial):
    """
    Salva um registro de embarque (entrada) ou desembarque (saida) no banco.
    """
    conexao = conectar()
    cursor = conexao.cursor()
    cursor.execute("""
        INSERT INTO embarque (passageiro_id, parada_id, viagem_id, tipo, horario, status_facial)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (passageiro_id, parada_id, viagem_id, tipo, datetime.now().isoformat(), status_facial))
    conexao.commit()
    embarque_id = cursor.lastrowid

    # Busca nome do passageiro para o log
    cursor.execute("SELECT nome FROM passageiro WHERE id = ?", (passageiro_id,))
    linha = cursor.fetchone()
    nome_passageiro = linha["nome"] if linha else str(passageiro_id)
    conexao.close()

    logger.info(
        "embarque_registrado",
        extra={
            "parada_id": parada_id,
            "passageiro_nome": nome_passageiro,
            "tipo": tipo,
        }
    )
    return embarque_id


def listar_embarques_por_viagem(viagem_id):
    conexao = conectar()
    cursor = conexao.cursor()
    cursor.execute("""
        SELECT * FROM embarque WHERE viagem_id = ? ORDER BY horario ASC
    """, (viagem_id,))
    resultado = [dict(linha) for linha in cursor.fetchall()]
    conexao.close()
    return resultado


def passageiros_fora_do_onibus(viagem_id, parada_id):
    """
    Retorna quem desceu (saida) numa parada e ainda não fez o reembarque (entrada).
    Usado no painel do motorista.
    """
    conexao = conectar()
    cursor = conexao.cursor()
    cursor.execute("""
        SELECT passageiro_id FROM embarque
        WHERE viagem_id = ? AND parada_id = ? AND tipo = 'saida'
        AND passageiro_id NOT IN (
            SELECT passageiro_id FROM embarque
            WHERE viagem_id = ? AND parada_id = ? AND tipo = 'entrada'
        )
    """, (viagem_id, parada_id, viagem_id, parada_id))
    fora = [linha["passageiro_id"] for linha in cursor.fetchall()]
    conexao.close()
    return fora