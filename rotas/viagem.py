# rotas/viagem.py
from database.conexao import conectar
from datetime import datetime, timedelta


def criar_viagem(origem, destino, data_hora_saida):
    conexao = conectar()
    cursor = conexao.cursor()
    cursor.execute("""
        INSERT INTO viagem (origem, destino, data_hora_saida, status)
        VALUES (?, ?, ?, 'em_andamento')
    """, (origem, destino, data_hora_saida))
    conexao.commit()
    viagem_id = cursor.lastrowid
    conexao.close()
    return viagem_id


def criar_parada(viagem_id, local, duracao_minutos, ordem):
    conexao = conectar()
    cursor = conexao.cursor()
    cursor.execute("""
        INSERT INTO parada (viagem_id, local, duracao_minutos, ordem)
        VALUES (?, ?, ?, ?)
    """, (viagem_id, local, duracao_minutos, ordem))
    conexao.commit()
    parada_id = cursor.lastrowid
    conexao.close()
    return parada_id


def listar_paradas(viagem_id):
    conexao = conectar()
    cursor = conexao.cursor()
    cursor.execute("""
        SELECT * FROM parada WHERE viagem_id = ? ORDER BY ordem ASC
    """, (viagem_id,))
    paradas = [dict(linha) for linha in cursor.fetchall()]
    conexao.close()
    return paradas


def buscar_viagem(viagem_id):
    conexao = conectar()
    cursor = conexao.cursor()
    cursor.execute("SELECT * FROM viagem WHERE id = ?", (viagem_id,))
    linha = cursor.fetchone()
    conexao.close()
    return dict(linha) if linha else None



def registrar_chegada_parada(parada_id):
    """
    Marca o horário em que o ônibus chegou nessa parada.
    A partir daqui começa a contagem do tempo de parada.
    """
    conexao = conectar()
    cursor = conexao.cursor()
    cursor.execute("""
        UPDATE parada SET horario_chegada = ? WHERE id = ?
    """, (datetime.now().isoformat(), parada_id))
    conexao.commit()
    conexao.close()


def status_parada(parada_id):
    """
    Calcula quanto tempo falta para a parada acabar, e se já deve disparar o alerta
    (últimos 5 minutos) ou se o tempo já esgotou.
    """
    conexao = conectar()
    cursor = conexao.cursor()
    cursor.execute("SELECT * FROM parada WHERE id = ?", (parada_id,))
    linha = cursor.fetchone()
    conexao.close()

    if not linha:
        return None

    parada = dict(linha)

    if not parada["horario_chegada"]:
        return {**parada, "status": "onibus_ainda_nao_chegou"}

    horario_chegada = datetime.fromisoformat(parada["horario_chegada"])
    horario_previsto_saida = horario_chegada + timedelta(minutes=parada["duracao_minutos"])
    agora = datetime.now()
    tempo_restante = (horario_previsto_saida - agora).total_seconds() / 60  # em minutos

    if tempo_restante <= 0:
        status = "tempo_esgotado"
    elif tempo_restante <= 5:
        status = "alerta_retorno"  # últimos 5 minutos
    else:
        status = "aguardando"

    return {
        **parada,
        "status": status,
        "tempo_restante_minutos": round(max(tempo_restante, 0), 1),
        "horario_previsto_saida": horario_previsto_saida.isoformat()
    }