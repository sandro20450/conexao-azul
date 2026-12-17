"""Camada de dados do Conexão Azul (piloto).

Banco principal do piloto: Google Sheets (planilha "ConexaoAzulDB"),
acessado via gspread com a conta de serviço em st.secrets.
Sem o segredo configurado, usa SQLite local (desenvolvimento/demonstração).

Produção exige banco externo, backups e revisão de LGPD,
pois a plataforma lida com dados sensíveis de crianças.
Senhas nunca são gravadas em texto puro: só hash PBKDF2 + salt.
"""
import hashlib
import hmac
import os
import secrets
import sqlite3
import time
from datetime import date, datetime, timedelta

BASE = os.path.dirname(os.path.abspath(__file__))
PLANILHA_PADRAO = "ConexaoAzulDB"
CACHE_TTL_SEGUNDOS = 30

# tabela -> colunas (na ordem das abas da planilha)
TABELAS = {
    "usuarios": ["id", "nome", "email", "senha_hash", "salt", "papel", "crianca_id", "ativo", "criado_em"],
    "criancas": ["id", "nome", "nascimento", "responsavel_nome", "diagnostico", "observacoes", "profissional_id", "criado_em"],
    "planos": ["id", "crianca_id", "titulo", "objetivos", "estrategias", "atualizado_em"],
    "atividades": ["id", "crianca_id", "dia_semana", "area", "titulo", "descricao", "orientacao", "status", "criado_em"],
    "registros": ["id", "crianca_id", "autor_id", "data", "como_foi", "dificuldades", "conquistas", "humor", "criado_em"],
    "documentos": ["id", "crianca_id", "titulo", "tipo", "descricao", "link", "data", "criado_em"],
    "supervisoes": ["id", "crianca_id", "data", "hora", "link", "observacoes", "status", "criado_em"],
    "biblioteca": ["id", "titulo", "texto"],
}
COLUNAS_INTEIRAS = {"id", "crianca_id", "profissional_id", "autor_id", "dia_semana", "humor", "ativo"}


class EmailJaCadastrado(Exception):
    pass


def _agora():
    return datetime.now().isoformat(timespec="seconds")


def _converter(coluna, valor):
    if valor is None or valor == "":
        return None
    if coluna in COLUNAS_INTEIRAS:
        try:
            return int(float(valor))
        except (TypeError, ValueError):
            return None
    return valor


def _linha_para_dict(tabela, valores):
    return {col: _converter(col, valores[i] if i < len(valores) else None)
            for i, col in enumerate(TABELAS[tabela])}


# ------------------------------------------------------------------- backends
class BancoSheets:
    """Google Sheets como banco do piloto (uma aba por tabela)."""

    nome = "Google Sheets"

    def __init__(self, credenciais, spreadsheet_id=None, titulo=PLANILHA_PADRAO):
        import gspread
        from oauth2client.service_account import ServiceAccountCredentials

        scope = ["https://spreadsheets.google.com/feeds",
                 "https://www.googleapis.com/auth/drive"]
        creds = ServiceAccountCredentials.from_json_keyfile_dict(dict(credenciais), scope)
        cliente = gspread.authorize(creds)
        self.planilha = (cliente.open_by_key(spreadsheet_id) if spreadsheet_id
                         else cliente.open(titulo))
        self._abas = {}
        self._cache = {}  # tabela -> (timestamp, linhas)

    def _aba(self, tabela):
        if tabela not in self._abas:
            try:
                self._abas[tabela] = self.planilha.worksheet(tabela)
            except Exception:
                aba = self.planilha.add_worksheet(title=tabela, rows=1000,
                                                  cols=len(TABELAS[tabela]))
                aba.update("A1", [TABELAS[tabela]], value_input_option="RAW")
                self._abas[tabela] = aba
        return self._abas[tabela]

    def listar(self, tabela):
        agora = time.time()
        cache = self._cache.get(tabela)
        if cache and agora - cache[0] < CACHE_TTL_SEGUNDOS:
            return cache[1]
        valores = self._aba(tabela).get_all_values()
        linhas = [_linha_para_dict(tabela, v) for v in valores[1:]
                  if any(str(c).strip() for c in v)]
        self._cache[tabela] = (agora, linhas)
        return linhas

    def inserir(self, tabela, dados):
        linhas = self.listar(tabela)
        novo_id = max([l["id"] or 0 for l in linhas], default=0) + 1
        registro = dict(dados)
        registro["id"] = novo_id
        for campo in ("criado_em", "atualizado_em"):
            if campo in TABELAS[tabela] and not registro.get(campo):
                registro[campo] = _agora()
        valores = ["" if registro.get(col) is None else str(registro.get(col))
                   for col in TABELAS[tabela]]
        self._aba(tabela).append_row(valores, value_input_option="RAW")
        self._cache.pop(tabela, None)
        return novo_id

    def atualizar(self, tabela, registro_id, dados):
        aba = self._aba(tabela)
        valores = aba.get_all_values()
        for indice, linha in enumerate(valores[1:], start=2):
            if linha and str(linha[0]) == str(registro_id):
                atual = _linha_para_dict(tabela, linha)
                atual.update(dados)
                novos = ["" if atual.get(col) is None else str(atual.get(col))
                         for col in TABELAS[tabela]]
                aba.update(f"A{indice}", [novos], value_input_option="RAW")
                self._cache.pop(tabela, None)
                return True
        return False


class BancoSQLite:
    """Fallback local (desenvolvimento/demonstração sem segredo)."""

    nome = "SQLite local (demonstração)"

    def __init__(self):
        caminho = os.environ.get("CONEXAO_AZUL_DB") or os.path.join(BASE, "conexao_azul.db")
        try:
            with open(caminho, "ab"):
                pass
        except OSError:
            caminho = "/tmp/conexao_azul.db"
        self.con = sqlite3.connect(caminho, check_same_thread=False)
        self.con.row_factory = sqlite3.Row
        for tabela, colunas in TABELAS.items():
            defs = []
            for col in colunas:
                if col == "id":
                    defs.append("id INTEGER PRIMARY KEY AUTOINCREMENT")
                elif col in COLUNAS_INTEIRAS:
                    defs.append(f"{col} INTEGER")
                else:
                    defs.append(f"{col} TEXT")
            self.con.execute(f"CREATE TABLE IF NOT EXISTS {tabela} ({', '.join(defs)})")
        self.con.commit()

    def listar(self, tabela):
        return [dict(l) for l in self.con.execute(f"SELECT * FROM {tabela} ORDER BY id")]

    def inserir(self, tabela, dados):
        registro = dict(dados)
        for campo in ("criado_em", "atualizado_em"):
            if campo in TABELAS[tabela] and not registro.get(campo):
                registro[campo] = _agora()
        colunas = [c for c in TABELAS[tabela] if c != "id"]
        cur = self.con.execute(
            f"INSERT INTO {tabela} ({', '.join(colunas)}) VALUES ({', '.join('?' * len(colunas))})",
            [registro.get(c) for c in colunas],
        )
        self.con.commit()
        return cur.lastrowid

    def atualizar(self, tabela, registro_id, dados):
        atribuicoes = ", ".join(f"{c} = ?" for c in dados)
        self.con.execute(f"UPDATE {tabela} SET {atribuicoes} WHERE id = ?",
                         [*dados.values(), registro_id])
        self.con.commit()
        return True


def inicializar(segredos=None):
    """segredos: st.secrets (ou dict). Com gcp_service_account usa Sheets."""
    segredos = segredos or {}
    credenciais = None
    try:
        credenciais = segredos.get("gcp_service_account")
    except Exception:
        credenciais = None
    if credenciais:
        banco = BancoSheets(
            credenciais,
            spreadsheet_id=segredos.get("conexao_azul_spreadsheet_id"),
            titulo=segredos.get("conexao_azul_planilha", PLANILHA_PADRAO),
        )
    else:
        banco = BancoSQLite()
    if not banco.listar("usuarios"):
        _seed_demo(banco)
    return banco


# ---------------------------------------------------------------- autenticação
def gerar_hash(senha, salt=None):
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", senha.encode(), bytes.fromhex(salt), 200_000)
    return salt, digest.hex()


def conferir_senha(senha, salt, hash_esperado):
    _, digest = gerar_hash(senha, salt)
    return hmac.compare_digest(digest, hash_esperado)


def criar_usuario(banco, nome, email, senha, papel, crianca_id=None):
    email = email.strip().lower()
    if any(u["email"] == email for u in banco.listar("usuarios")):
        raise EmailJaCadastrado(email)
    salt, digest = gerar_hash(senha)
    return banco.inserir("usuarios", {
        "nome": nome.strip(), "email": email, "senha_hash": digest, "salt": salt,
        "papel": papel, "crianca_id": crianca_id, "ativo": 1,
    })


def autenticar(banco, email, senha):
    email = email.strip().lower()
    for usuario in banco.listar("usuarios"):
        if usuario["email"] == email and usuario["ativo"]:
            if conferir_senha(senha, usuario["salt"], usuario["senha_hash"]):
                return usuario
            return None
    return None


# ----------------------------------------------------------------------- seed
def _seed_demo(banco):
    prof_id = criar_usuario(banco, "Suzana Helena (demo)", "demo@conexaoazul.app",
                            "demo123", "profissional")
    crianca_id = banco.inserir("criancas", {
        "nome": "Miguel (criança demo)",
        "nascimento": (date.today() - timedelta(days=365 * 7)).isoformat(),
        "responsavel_nome": "Família Demo",
        "diagnostico": "TEA — exemplo de demonstração",
        "observacoes": "Gosta de desenhos, música e rotinas visuais. Dados fictícios.",
        "profissional_id": prof_id,
    })
    criar_usuario(banco, "Família Demo", "familia@demo.app", "demo123",
                  "responsavel", crianca_id)
    banco.inserir("planos", {
        "crianca_id": crianca_id,
        "titulo": "Plano individual — ciclo de demonstração",
        "objetivos": "Fortalecer comunicação funcional, atenção compartilhada, interação social, autonomia nas rotinas e regulação emocional.",
        "estrategias": "Atividades curtas e previsíveis, reforço positivo, apoio visual e registro diário da família.",
    })
    atividades = [
        (0, "Comunicação", "Pedir com cartões", "Escolher entre duas opções usando cartões ou gestos.", "Ofereça duas opções reais e aguarde a resposta com calma."),
        (1, "Atenção", "Caça ao tesouro visual", "Encontrar objetos de uma cor pela casa.", "Comece com 5 minutos e celebre cada achado."),
        (2, "Interação social", "Brincadeira de turnos", "Jogo simples alternando a vez com um adulto ou irmão.", "Use a frase “minha vez, sua vez” com apoio visual."),
        (3, "Autonomia", "Rotina da manhã em imagens", "Seguir a sequência visual: acordar, banheiro, roupa e café.", "Marque cada etapa concluída junto com a criança."),
        (4, "Regulação", "Cantinho da calma", "Respirar, apertar uma almofada e ouvir uma música tranquila.", "Pratique em momentos calmos, não só na crise."),
    ]
    for dia, area, titulo, descricao, orientacao in atividades:
        banco.inserir("atividades", {
            "crianca_id": crianca_id, "dia_semana": dia, "area": area,
            "titulo": titulo, "descricao": descricao, "orientacao": orientacao,
            "status": "pendente",
        })
    banco.inserir("registros", {
        "crianca_id": crianca_id, "data": date.today().isoformat(),
        "como_foi": "Registro de exemplo criado automaticamente.",
        "dificuldades": "—", "conquistas": "Participou da atividade até o fim.", "humor": 4,
    })
    banco.inserir("documentos", {
        "crianca_id": crianca_id, "titulo": "Plano terapêutico (exemplo)",
        "tipo": "Plano", "descricao": "Documento fictício de demonstração.",
        "link": "", "data": date.today().isoformat(),
    })
    banco.inserir("supervisoes", {
        "crianca_id": crianca_id,
        "data": (date.today() + timedelta(days=7)).isoformat(), "hora": "19:00",
        "link": "", "observacoes": "Supervisão de exemplo — o link da videochamada é cadastrado pelo profissional.",
        "status": "agendada",
    })
    for titulo, texto in [
        ("Rotina visual em casa", "Como montar uma sequência de imagens para manhã, banho e hora de dormir."),
        ("Comunicação funcional", "Estratégias para a criança pedir, escolher e recusar com segurança."),
        ("Regulação emocional", "Sinais de sobrecarga e o que fazer antes, durante e depois da crise."),
        ("Brincar e interagir", "Brincadeiras curtas de turnos para fortalecer vínculo e atenção compartilhada."),
        ("Autonomia nas pequenas tarefas", "Dividir tarefas em passos pequenos e celebrar cada avanço."),
        ("Escola e família juntas", "Como compartilhar combinados e registros com a equipe escolar."),
    ]:
        banco.inserir("biblioteca", {"titulo": titulo, "texto": texto})


# ------------------------------------------------------------------- consultas
def listar_criancas(banco, profissional_id=None):
    criancas = banco.listar("criancas")
    if profissional_id:
        criancas = [c for c in criancas if c["profissional_id"] == profissional_id]
    return sorted(criancas, key=lambda c: c["nome"] or "")


def obter_crianca(banco, crianca_id):
    for crianca in banco.listar("criancas"):
        if crianca["id"] == crianca_id:
            return crianca
    return None


def plano_da_crianca(banco, crianca_id):
    planos = [p for p in banco.listar("planos") if p["crianca_id"] == crianca_id]
    if not planos:
        return None
    return sorted(planos, key=lambda p: (p["atualizado_em"] or "", p["id"]))[-1]


def atividades_da_crianca(banco, crianca_id):
    return sorted(
        [a for a in banco.listar("atividades") if a["crianca_id"] == crianca_id],
        key=lambda a: (a["dia_semana"], a["id"]),
    )


def registros_da_crianca(banco, crianca_id, limite=50):
    registros = [r for r in banco.listar("registros") if r["crianca_id"] == crianca_id]
    registros.sort(key=lambda r: (r["data"] or "", r["id"]), reverse=True)
    return registros[:limite]


def documentos_da_crianca(banco, crianca_id):
    documentos = [d for d in banco.listar("documentos") if d["crianca_id"] == crianca_id]
    return sorted(documentos, key=lambda d: (d["data"] or "", d["id"]), reverse=True)


def supervisoes_da_crianca(banco, crianca_id):
    supervisoes = [s for s in banco.listar("supervisoes") if s["crianca_id"] == crianca_id]
    return sorted(supervisoes, key=lambda s: (s["data"] or "", s["hora"] or ""))


def responsaveis_da_crianca(banco, crianca_id):
    return sorted(
        [u for u in banco.listar("usuarios")
         if u["papel"] == "responsavel" and u["crianca_id"] == crianca_id],
        key=lambda u: u["nome"] or "",
    )


def biblioteca(banco):
    itens = banco.listar("biblioteca")
    return [(i["titulo"], i["texto"]) for i in itens] if itens else []


def total_registros(banco):
    return len(banco.listar("registros"))


# --------------------------------------------------------------------- escritas
def criar_crianca(banco, nome, nascimento, responsavel_nome, diagnostico=None,
                  observacoes=None, profissional_id=None):
    return banco.inserir("criancas", {
        "nome": nome, "nascimento": nascimento, "responsavel_nome": responsavel_nome,
        "diagnostico": diagnostico, "observacoes": observacoes,
        "profissional_id": profissional_id,
    })


def concluir_atividade(banco, atividade_id):
    banco.atualizar("atividades", atividade_id, {"status": "concluida"})


def criar_registro(banco, crianca_id, autor_id, data, como_foi, dificuldades,
                   conquistas, humor):
    return banco.inserir("registros", {
        "crianca_id": crianca_id, "autor_id": autor_id, "data": data,
        "como_foi": como_foi, "dificuldades": dificuldades,
        "conquistas": conquistas, "humor": humor,
    })


def definir_ativo_usuario(banco, usuario_id, ativo):
    banco.atualizar("usuarios", usuario_id, {"ativo": 1 if ativo else 0})


def salvar_plano(banco, crianca_id, titulo, objetivos, estrategias):
    return banco.inserir("planos", {
        "crianca_id": crianca_id, "titulo": titulo,
        "objetivos": objetivos, "estrategias": estrategias,
    })


def criar_atividade(banco, crianca_id, dia_semana, area, titulo, descricao, orientacao):
    return banco.inserir("atividades", {
        "crianca_id": crianca_id, "dia_semana": dia_semana, "area": area,
        "titulo": titulo, "descricao": descricao, "orientacao": orientacao,
        "status": "pendente",
    })


def criar_supervisao(banco, crianca_id, data, hora, link, observacoes):
    return banco.inserir("supervisoes", {
        "crianca_id": crianca_id, "data": data, "hora": hora, "link": link,
        "observacoes": observacoes, "status": "agendada",
    })


def criar_documento(banco, crianca_id, titulo, tipo, descricao, link, data):
    return banco.inserir("documentos", {
        "crianca_id": crianca_id, "titulo": titulo, "tipo": tipo,
        "descricao": descricao, "link": link, "data": data,
    })
