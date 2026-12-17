"""Camada de dados do Conexão Azul (MVP).

Persistência em SQLite local, apenas para protótipo/piloto.
Produção exige banco externo, backups e revisão de LGPD,
pois a plataforma lida com dados sensíveis de crianças.
"""
import hashlib
import hmac
import os
import secrets
import sqlite3
from datetime import date, timedelta

BASE = os.path.dirname(os.path.abspath(__file__))


def _caminho_banco():
    caminho = os.environ.get("CONEXAO_AZUL_DB") or os.path.join(BASE, "conexao_azul.db")
    try:
        with open(caminho, "ab"):
            pass
        return caminho
    except OSError:
        # Streamlit Cloud pode montar o repositório como somente leitura.
        return "/tmp/conexao_azul.db"


DB_PATH = _caminho_banco()


def conectar():
    con = sqlite3.connect(DB_PATH, check_same_thread=False)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    return con


# ---------------------------------------------------------------- autenticação
def gerar_hash(senha, salt=None):
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", senha.encode(), bytes.fromhex(salt), 200_000)
    return salt, digest.hex()


def conferir_senha(senha, salt, hash_esperado):
    _, digest = gerar_hash(senha, salt)
    return hmac.compare_digest(digest, hash_esperado)


def criar_usuario(con, nome, email, senha, papel, crianca_id=None):
    salt, digest = gerar_hash(senha)
    cur = con.execute(
        "INSERT INTO usuarios (nome, email, senha_hash, salt, papel, crianca_id) VALUES (?,?,?,?,?,?)",
        (nome.strip(), email.strip().lower(), digest, salt, papel, crianca_id),
    )
    con.commit()
    return cur.lastrowid


def autenticar(con, email, senha):
    usuario = con.execute(
        "SELECT * FROM usuarios WHERE email = ? AND ativo = 1", (email.strip().lower(),)
    ).fetchone()
    if usuario and conferir_senha(senha, usuario["salt"], usuario["senha_hash"]):
        return dict(usuario)
    return None


# ------------------------------------------------------------------- estrutura
def inicializar():
    con = conectar()
    con.executescript(
        """
        CREATE TABLE IF NOT EXISTS criancas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            nascimento TEXT,
            responsavel_nome TEXT,
            diagnostico TEXT,
            observacoes TEXT,
            profissional_id INTEGER,
            criado_em TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS usuarios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            senha_hash TEXT NOT NULL,
            salt TEXT NOT NULL,
            papel TEXT NOT NULL CHECK (papel IN ('profissional', 'responsavel')),
            crianca_id INTEGER REFERENCES criancas(id),
            ativo INTEGER NOT NULL DEFAULT 1,
            criado_em TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS planos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            crianca_id INTEGER NOT NULL REFERENCES criancas(id),
            titulo TEXT NOT NULL,
            objetivos TEXT,
            estrategias TEXT,
            atualizado_em TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS atividades (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            crianca_id INTEGER NOT NULL REFERENCES criancas(id),
            dia_semana INTEGER NOT NULL CHECK (dia_semana BETWEEN 0 AND 4),
            area TEXT NOT NULL,
            titulo TEXT NOT NULL,
            descricao TEXT,
            orientacao TEXT,
            status TEXT NOT NULL DEFAULT 'pendente',
            criado_em TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS registros (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            crianca_id INTEGER NOT NULL REFERENCES criancas(id),
            autor_id INTEGER REFERENCES usuarios(id),
            data TEXT NOT NULL,
            como_foi TEXT,
            dificuldades TEXT,
            conquistas TEXT,
            humor INTEGER,
            criado_em TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS documentos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            crianca_id INTEGER NOT NULL REFERENCES criancas(id),
            titulo TEXT NOT NULL,
            tipo TEXT,
            descricao TEXT,
            link TEXT,
            data TEXT,
            criado_em TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS supervisoes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            crianca_id INTEGER NOT NULL REFERENCES criancas(id),
            data TEXT NOT NULL,
            hora TEXT,
            link TEXT,
            observacoes TEXT,
            status TEXT NOT NULL DEFAULT 'agendada',
            criado_em TEXT DEFAULT CURRENT_TIMESTAMP
        );
        """
    )
    con.commit()
    if con.execute("SELECT COUNT(*) FROM usuarios").fetchone()[0] == 0:
        _seed_demo(con)
    return con


def _seed_demo(con):
    """Contas e dados de demonstração para testar o piloto na hora."""
    prof_id = criar_usuario(
        con, "Suzana Helena (demo)", "demo@conexaoazul.app", "demo123", "profissional"
    )
    nascimento = (date.today() - timedelta(days=365 * 7)).isoformat()
    cur = con.execute(
        """INSERT INTO criancas (nome, nascimento, responsavel_nome, diagnostico, observacoes, profissional_id)
           VALUES (?,?,?,?,?,?)""",
        (
            "Miguel (criança demo)",
            nascimento,
            "Família Demo",
            "TEA — exemplo de demonstração",
            "Gosta de desenhos, música e rotinas visuais. Dados fictícios.",
            prof_id,
        ),
    )
    crianca_id = cur.lastrowid
    criar_usuario(con, "Família Demo", "familia@demo.app", "demo123", "responsavel", crianca_id)
    con.execute(
        "INSERT INTO planos (crianca_id, titulo, objetivos, estrategias) VALUES (?,?,?,?)",
        (
            crianca_id,
            "Plano individual — ciclo de demonstração",
            "Fortalecer comunicação funcional, atenção compartilhada, interação social, autonomia nas rotinas e regulação emocional.",
            "Atividades curtas e previsíveis, reforço positivo, apoio visual e registro diário da família.",
        ),
    )
    atividades = [
        (0, "Comunicação", "Pedir com cartões", "Escolher entre duas opções usando cartões ou gestos.", "Ofereça duas opções reais e aguarde a resposta com calma."),
        (1, "Atenção", "Caça ao tesouro visual", "Encontrar objetos de uma cor pela casa.", "Comece com 5 minutos e celebre cada achado."),
        (2, "Interação social", "Brincadeira de turnos", "Jogo simples alternando a vez com um adulto ou irmão.", "Use a frase “minha vez, sua vez” com apoio visual."),
        (3, "Autonomia", "Rotina da manhã em imagens", "Seguir a sequência visual: acordar, banheiro, roupa e café.", "Marque cada etapa concluída junto com a criança."),
        (4, "Regulação", "Cantinho da calma", "Respirar, apertar uma almofada e ouvir uma música tranquila.", "Pratique em momentos calmos, não só na crise."),
    ]
    con.executemany(
        "INSERT INTO atividades (crianca_id, dia_semana, area, titulo, descricao, orientacao) VALUES (?,?,?,?,?,?)",
        [(crianca_id, *a) for a in atividades],
    )
    con.execute(
        """INSERT INTO registros (crianca_id, data, como_foi, dificuldades, conquistas, humor)
           VALUES (?,?,?,?,?,?)""",
        (
            crianca_id,
            date.today().isoformat(),
            "Registro de exemplo criado automaticamente.",
            "—",
            "Participou da atividade até o fim.",
            4,
        ),
    )
    con.execute(
        "INSERT INTO documentos (crianca_id, titulo, tipo, descricao, link, data) VALUES (?,?,?,?,?,?)",
        (crianca_id, "Plano terapêutico (exemplo)", "Plano", "Documento fictício de demonstração.", "", date.today().isoformat()),
    )
    con.execute(
        "INSERT INTO supervisoes (crianca_id, data, hora, link, observacoes) VALUES (?,?,?,?,?)",
        (
            crianca_id,
            (date.today() + timedelta(days=7)).isoformat(),
            "19:00",
            "",
            "Supervisão de exemplo — o link da videochamada é cadastrado pelo profissional.",
        ),
    )
    con.commit()


# --------------------------------------------------------------------- consultas
def listar_criancas(con, profissional_id=None):
    if profissional_id:
        return con.execute(
            "SELECT * FROM criancas WHERE profissional_id = ? ORDER BY nome", (profissional_id,)
        ).fetchall()
    return con.execute("SELECT * FROM criancas ORDER BY nome").fetchall()


def obter_crianca(con, crianca_id):
    return con.execute("SELECT * FROM criancas WHERE id = ?", (crianca_id,)).fetchone()


def plano_da_crianca(con, crianca_id):
    return con.execute(
        "SELECT * FROM planos WHERE crianca_id = ? ORDER BY atualizado_em DESC, id DESC LIMIT 1",
        (crianca_id,),
    ).fetchone()


def atividades_da_crianca(con, crianca_id):
    return con.execute(
        "SELECT * FROM atividades WHERE crianca_id = ? ORDER BY dia_semana, id", (crianca_id,)
    ).fetchall()


def registros_da_crianca(con, crianca_id, limite=50):
    return con.execute(
        "SELECT * FROM registros WHERE crianca_id = ? ORDER BY data DESC, id DESC LIMIT ?",
        (crianca_id, limite),
    ).fetchall()


def documentos_da_crianca(con, crianca_id):
    return con.execute(
        "SELECT * FROM documentos WHERE crianca_id = ? ORDER BY data DESC, id DESC", (crianca_id,)
    ).fetchall()


def supervisoes_da_crianca(con, crianca_id):
    return con.execute(
        "SELECT * FROM supervisoes WHERE crianca_id = ? ORDER BY data, hora", (crianca_id,)
    ).fetchall()


def responsaveis_da_crianca(con, crianca_id):
    return con.execute(
        "SELECT id, nome, email, ativo FROM usuarios WHERE papel = 'responsavel' AND crianca_id = ? ORDER BY nome",
        (crianca_id,),
    ).fetchall()
