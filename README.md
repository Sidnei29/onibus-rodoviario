# 🚌 Sistema de Monitoramento de Passageiros — Ônibus Rodoviário

Sistema para transporte rodoviário interestadual que utiliza **reconhecimento facial** para validar embarque e desembarque de passageiros em paradas intermediárias, com acompanhamento de viagem em tempo real, alertas automáticos de retorno e painel de controle para o motorista.

## Índice

- [Visão Geral](#visão-geral)
- [Arquitetura](#arquitetura)
- [Tecnologias](#tecnologias)
- [Funcionalidades](#funcionalidades)
- [Estrutura do Projeto](#estrutura-do-projeto)
- [Instalação](#instalação)
- [Configuração](#configuração)
- [Como Executar](#como-executar)
- [Endpoints da API](#endpoints-da-api)
- [Segurança](#segurança)
- [Roadmap](#roadmap)

## Visão Geral

Em viagens rodoviárias longas, é comum que passageiros não retornem a tempo ao ônibus após uma parada, causando atrasos e constrangimento entre a empresa e os demais passageiros. Este sistema resolve esse problema automatizando o controle de embarque/desembarque com reconhecimento facial, avisando o passageiro com antecedência sobre o horário de retorno e dando ao motorista visibilidade de quem ainda está fora do veículo.

## Arquitetura

O sistema é dividido em dois serviços independentes que se comunicam via API REST:
┌───────────────────────┐ ┌──────────────────────────┐
│ app.py (porta 5000) │ ---> │ app_reconhecimento.py │
│ API principal: │ │ (porta 5001) │
│ viagens, paradas, │ │ Serviço dedicado apenas │
│ embarque, login, │ <--- │ ao reconhecimento facial │
│ painel do motorista │ │ (face_recognition) │
└───────────────────────┘ └──────────────────────────┘
Essa separação permite que o serviço de reconhecimento facial evolua (ou seja escalado/trocado) de forma independente do restante do sistema.

## Tecnologias

| Camada | Tecnologia |
|---|---|
| Backend / API | Python + Flask |
| Reconhecimento facial | face_recognition (dlib) + OpenCV |
| Banco de dados | SQLite |
| Autenticação do motorista | Senha (hash) + 2FA (TOTP / Google Authenticator) |
| Segurança de acesso | Flask-Limiter (rate limiting) |
| Painel do motorista | HTML + JavaScript (consumindo a API) |
| Variáveis sensíveis | python-dotenv (.env) |

## Funcionalidades

- ✅ Cadastro de viagens e paradas
- ✅ Cadastro completo de passageiros (nome, CPF, telefone, foto)
- ✅ Validação de embarque/desembarque por reconhecimento facial
- ✅ Registro histórico de cada embarque/desembarque, vinculado à viagem e à parada
- ✅ Cálculo automático do tempo restante de cada parada
- ✅ Alerta automático quando restam 5 minutos para o fim da parada
- ✅ Consulta de passageiros que ainda não retornaram ao veículo
- ✅ Painel visual do motorista (chegada na parada, status do tempo, lista de passageiros fora)
- ✅ Cadastro e login do motorista com autenticação em dois fatores (2FA)
- ✅ Rate limiting nas rotas sensíveis, para evitar abuso/força bruta

## Estrutura do Projeto
onibus-rodoviario/
├── app.py # API principal (viagens, paradas, embarque, login)
├── app_reconhecimento.py # Serviço dedicado ao reconhecimento facial
├── database/
│ └── conexao.py # Conexão SQLite e criação das tabelas
├── rotas/
│ ├── viagem.py # Regras de negócio: viagens e paradas
│ ├── embarque.py # Regras de negócio: embarque/desembarque
│ ├── passageiro.py # Regras de negócio: cadastro de passageiros
│ ├── auth.py # Regras de negócio: login e 2FA do motorista
│ └── reconhecimento.py # Regras de negócio: comparação facial
├── templates/
│ └── painel_motorista.html # Painel visual do motorista
├── usuarios/ # Fotos de referência dos passageiros (não versionado)
├── requirements.txt
├── .env # Variáveis sensíveis (não versionado)
└── .gitignore

## Instalação

```bash
git clone https://github.com/Sidnei29/onibus-rodoviario.git
cd onibus-rodoviario
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## Configuração

Crie um arquivo `.env` na raiz do projeto:
FLASK_SECRET_KEY=sua-chave-secreta-aqui
FLASK_DEBUG=True
Gere uma chave segura com:
```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

Crie o banco de dados:
```bash
python database/conexao.py
```

## Como Executar

O sistema precisa de **dois processos rodando ao mesmo tempo**, em terminais separados:

```bash
# Terminal 1 - API principal
python app.py

# Terminal 2 - Serviço de reconhecimento facial
python app_reconhecimento.py
```

Painel do motorista disponível em: `http://127.0.0.1:5000/painel`

## Endpoints da API

| Método | Rota | Descrição |
|---|---|---|
| POST | `/autenticar` | Valida embarque/desembarque por reconhecimento facial |
| POST | `/viagem` | Cadastra uma nova viagem |
| GET | `/viagem/<id>` | Detalhes de uma viagem e suas paradas |
| POST | `/viagem/<id>/parada` | Cadastra uma parada em uma viagem |
| GET | `/viagem/<id>/parada/<id>/fora` | Lista passageiros fora do ônibus |
| POST | `/parada/<id>/chegada` | Registra a chegada do ônibus na parada |
| GET | `/parada/<id>/status` | Consulta tempo restante e status da parada |
| POST | `/passageiro/cadastrar` | Cadastra um passageiro (nome, CPF, telefone, foto) |
| GET | `/passageiro/listar` | Lista todos os passageiros cadastrados |
| POST | `/motorista/cadastrar` | Cadastra um motorista (gera QR Code do 2FA) |
| POST | `/motorista/confirmar-2fa` | Confirma a ativação do 2FA |
| POST | `/motorista/login` | Login com senha + código 2FA |
| GET | `/painel` | Painel visual do motorista |

## Segurança

- Senhas de motoristas armazenadas com hash (nunca em texto plano)
- Autenticação em dois fatores (2FA) obrigatória para o login do motorista
- Rate limiting nas rotas sensíveis (reconhecimento facial, cadastro, login)
- Dados biométricos (fotos) e banco de dados excluídos do controle de versão via `.gitignore`
- Chave secreta da aplicação carregada de variável de ambiente, nunca hardcoded no código

## Roadmap

- [x] Cadastro completo de passageiros (nome, CPF, telefone)
- [ ] Notificação push real para o app do passageiro (hoje o alerta é consultado via API)
- [ ] Aplicativo móvel do passageiro (.NET MAUI)
- [ ] Deploy em ambiente de produção (servidor WSGI, HTTPS)
- [ ] Testes automatizados
- [ ] Integração institucional com base de segurança pública (sujeita a convênio legal)

---

Projeto desenvolvido como parte do curso técnico em Informática — IFSP Campus São José do Rio Preto.

---

## Dados de Demonstração

Para popular o banco com dados fictícios prontos para apresentação:

```bash
python seed_demo.py
```

Isso cria:
- 2 viagens (SP → Campo Grande, SP → Foz do Iguaçu) com 3 paradas cada
- 5 passageiros fictícios com CPFs válidos
- 1 motorista de demonstração

**Credenciais do motorista demo:**
- Usuário: `demo`
- Senha: `demo123`
- 2FA: desabilitado

O script é idempotente — pode ser executado várias vezes sem duplicar dados.

---

## Deploy no Render (gratuito)

1. Faça fork ou push do projeto para o GitHub

2. Acesse [render.com](https://render.com) e crie uma conta

3. Clique em **New → Web Service** e conecte seu repositório

4. Render detecta o `Procfile` automaticamente. Confirme:
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `gunicorn app:app -c gunicorn.conf.py`

5. Em **Environment Variables**, adicione:
   - `FLASK_SECRET_KEY` → gere com `python -c "import secrets; print(secrets.token_hex(32))"`
   - `FLASK_DEBUG` → `False`

6. Clique em **Create Web Service**

O link público ficará disponível em `https://nome-do-servico.onrender.com`

> **Nota:** O plano gratuito do Render hiberna após 15 min de inatividade. O primeiro acesso pode demorar ~30 segundos para acordar o serviço.

---

## Executar com Gunicorn (produção local)

```bash
gunicorn app:app -c gunicorn.conf.py
```

O número de workers é calculado automaticamente como `(2 × CPUs) + 1`.
