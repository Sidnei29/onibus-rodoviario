# rotas/reconhecimento.py
# Responsável por carregar as fotos de referência e comparar com a foto enviada

import face_recognition
import os
import numpy as np
import cv2

# Pasta onde ficam as fotos de referência dos passageiros
PASTA_USUARIOS = "usuarios"

def carregar_rostos_conhecidos():
    """
    Percorre a pasta 'usuarios/' e carrega a codificação facial de cada foto.
    O nome do arquivo (sem extensão) vira o ID do passageiro.
    Ex: usuarios/3.jpg -> passageiro de ID 3
    """
    codificacoes = {}  # dicionário: {id_passageiro: codificacao_facial}

    for nome_arquivo in os.listdir(PASTA_USUARIOS):
        if nome_arquivo.lower().endswith((".jpg", ".jpeg", ".png")):
            caminho = os.path.join(PASTA_USUARIOS, nome_arquivo)
            id_passageiro = os.path.splitext(nome_arquivo)[0]  # remove a extensão

            imagem = face_recognition.load_image_file(caminho)
            encoding = face_recognition.face_encodings(imagem)

            # Só adiciona se encontrou um rosto na foto de referência
            if len(encoding) > 0:
                codificacoes[id_passageiro] = encoding[0]

    return codificacoes


def verificar_passageiro(arquivo_imagem, codificacoes_conhecidas, tolerancia=0.5):
    """
    Recebe a foto enviada (do app) e compara com todas as codificações conhecidas.
    Retorna o ID do passageiro reconhecido, ou None se não encontrar ninguém.
    """
    npimg = np.frombuffer(arquivo_imagem.read(), np.uint8)
    imagem = cv2.imdecode(npimg, cv2.IMREAD_COLOR)

    if imagem is None:
        return None, "imagem_invalida"

    imagem_rgb = cv2.cvtColor(imagem, cv2.COLOR_BGR2RGB)
    rostos_detectados = face_recognition.face_encodings(imagem_rgb)

    if len(rostos_detectados) == 0:
        return None, "nenhum_rosto_detectado"

    rosto_enviado = rostos_detectados[0]

    # Compara o rosto enviado com cada passageiro cadastrado
    for id_passageiro, encoding_conhecido in codificacoes_conhecidas.items():
        resultado = face_recognition.compare_faces(
            [encoding_conhecido], rosto_enviado, tolerance=tolerancia
        )
        if resultado[0]:
            return id_passageiro, "autenticado"

    return None, "nao_reconhecido"