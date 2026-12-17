"""Conexão Azul — plataforma de acompanhamento terapêutico infantil (MVP).

Idealização: Suzana Helena, terapeuta.
Desenvolver. Acompanhar. Transformar.

Protótipo/piloto: persistência em SQLite local. Produção exige banco
externo, backups, controle de acesso reforçado e revisão de LGPD.
"""
import sqlite3
from datetime import date

import streamlit as st

import db

AZUL = "#1565C0"
AZUL_CLARO = "#E3F2FD"
DOURADO = "#C9A227"
DIAS = ["Segunda-feira", "Terça-feira", "Quarta-feira", "Quinta-feira", "Sexta-feira"]
AREAS = ["Comunicação", "Atenção", "Interação social", "Autonomia", "Regulação"]

BIBLIOTECA = [
    ("Rotina visual em casa", "Como montar uma sequência de imagens para manhã, banho e hora de dormir."),
    ("Comunicação funcional", "Estratégias para a criança pedir, escolher e recusar com segurança."),
    ("Regulação emocional", "Sinais de sobrecarga e o que fazer antes, durante e depois da crise."),
    ("Brincar e interagir", "Brincadeiras curtas de turnos para fortalecer vínculo e atenção compartilhada."),
    ("Autonomia nas pequenas tarefas", "Dividir tarefas em passos pequenos e celebrar cada avanço."),
    ("Escola e família juntas", "Como compartilhar combinados e registros com a equipe escolar."),
]

st.set_page_config(page_title="Conexão Azul", page_icon="💙", layout="wide")
st.markdown(
    f"""
    <style>
    .stApp {{ background: linear-gradient(180deg, {AZUL_CLARO} 0%, #FFFFFF 320px); }}
    h1, h2, h3 {{ color: {AZUL}; }}
    div.stButton > button[kind="primary"] {{ background: {AZUL}; border-color: {AZUL}; }}
    .ca-cabecalho {{ text-align: center; padding: 18px 8px 4px; }}
    .ca-titulo {{ font-size: 42px; font-weight: 800; color: {AZUL}; margin: 0; }}
    .ca-assinatura {{ color: {DOURADO}; font-weight: 700; letter-spacing: 1px; margin-top: 2px; }}
    .ca-cartao {{ background: white; border: 1px solid #BBDEFB; border-top: 4px solid {DOURADO};
                 border-radius: 14px; padding: 16px; margin-bottom: 12px;
                 box-shadow: 0 2px 10px rgba(21,101,192,.08); }}
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_resource
def conexao():
    return db.inicializar()


con = conexao()


def cabecalho():
    st.markdown(
        '<div class="ca-cabecalho"><p class="ca-titulo">💙 Conexão Azul</p>'
        '<p class="ca-assinatura">DESENVOLVER · ACOMPANHAR · TRANSFORMAR</p></div>',
        unsafe_allow_html=True,
    )


def cartao(titulo, texto):
    st.markdown(
        f'<div class="ca-cartao"><strong>{titulo}</strong><br>{texto}</div>',
        unsafe_allow_html=True,
    )


def idade(nascimento):
    if not nascimento:
        return "—"
    try:
        nasc = date.fromisoformat(str(nascimento)[:10])
    except ValueError:
        return "—"
    hoje = date.today()
    anos = hoje.year - nasc.year - ((hoje.month, hoje.day) < (nasc.month, nasc.day))
    return f"{anos} anos"


# ---------------------------------------------------------------------- login
def tela_login():
    cabecalho()
    st.write(
        "Plataforma de acompanhamento terapêutico infantil (TEA/TDAH) que conecta "
        "profissionais e famílias: plano individual, atividades da semana, registro "
        "da família, supervisões e evolução em um só lugar."
    )
    st.warning(
        "⚠️ **Protótipo/piloto:** os dados ficam em um banco local de demonstração e podem "
        "ser apagados a qualquer momento. Não cadastre dados reais de crianças nesta versão. "
        "A produção exige banco externo seguro e revisão de LGPD."
    )
    aba_login, aba_cadastro = st.tabs(["Entrar", "Criar conta de responsável"])

    with aba_login:
        with st.form("login"):
            email = st.text_input("E-mail")
            senha = st.text_input("Senha", type="password")
            if st.form_submit_button("Entrar", type="primary", use_container_width=True):
                usuario = db.autenticar(con, email, senha)
                if usuario:
                    st.session_state["usuario"] = usuario
                    st.rerun()
                else:
                    st.error("E-mail ou senha inválidos. Confira e tente de novo.")
        st.info(
            "**Contas de demonstração** — Profissional: `demo@conexaoazul.app` / `demo123` · "
            "Responsável: `familia@demo.app` / `demo123`"
        )

    with aba_cadastro:
        st.write("Crie sua conta e vincule ao perfil da sua criança. O profissional responsável pode ajustar o vínculo depois.")
        with st.form("cadastro"):
            nome = st.text_input("Seu nome (responsável)")
            email = st.text_input("Seu e-mail")
            senha = st.text_input("Crie uma senha", type="password")
            nome_crianca = st.text_input("Nome da criança")
            nascimento = st.date_input(
                "Data de nascimento da criança",
                value=date(2020, 1, 1),
                min_value=date(2005, 1, 1),
                max_value=date.today(),
            )
            if st.form_submit_button("Criar conta", type="primary", use_container_width=True):
                if not (nome.strip() and email.strip() and len(senha) >= 6 and nome_crianca.strip()):
                    st.error("Preencha todos os campos. A senha precisa ter pelo menos 6 caracteres.")
                else:
                    try:
                        cur = con.execute(
                            "INSERT INTO criancas (nome, nascimento, responsavel_nome) VALUES (?,?,?)",
                            (nome_crianca.strip(), nascimento.isoformat(), nome.strip()),
                        )
                        crianca_id = cur.lastrowid
                        con.commit()
                        db.criar_usuario(con, nome, email, senha, "responsavel", crianca_id)
                        st.success("Conta criada! Volte à aba **Entrar** e acesse com seu e-mail e senha.")
                    except sqlite3.IntegrityError:
                        st.error("Já existe uma conta com esse e-mail.")


# ----------------------------------------------------------------- componentes
def mostrar_perfil_e_plano(crianca):
    col1, col2, col3 = st.columns(3)
    col1.metric("Criança", crianca["nome"])
    col2.metric("Idade", idade(crianca["nascimento"]))
    col3.metric("Responsável", crianca["responsavel_nome"] or "—")
    if crianca["diagnostico"]:
        cartao("Perfil", crianca["diagnostico"])
    if crianca["observacoes"]:
        cartao("Observações", crianca["observacoes"])
    plano = db.plano_da_crianca(con, crianca["id"])
    st.subheader("Plano individual")
    if plano:
        cartao(plano["titulo"], f"<strong>Objetivos:</strong> {plano['objetivos'] or '—'}<br>"
                                 f"<strong>Estratégias:</strong> {plano['estrategias'] or '—'}")
    else:
        st.info("O plano individual ainda não foi cadastrado pelo profissional.")


def mostrar_atividades(crianca, permitir_concluir=False):
    atividades = db.atividades_da_crianca(con, crianca["id"])
    hoje = date.today().weekday()
    st.subheader("Atividades da semana")
    if not atividades:
        st.info("Nenhuma atividade cadastrada para esta semana.")
        return
    for dia in range(5):
        do_dia = [a for a in atividades if a["dia_semana"] == dia]
        marcador = " ⭐ hoje" if dia == hoje else ""
        with st.expander(f"{DIAS[dia]}{marcador}", expanded=(dia == hoje)):
            if not do_dia:
                st.write("Sem atividade neste dia.")
            for atividade in do_dia:
                feito = atividade["status"] == "concluida"
                st.markdown(
                    f"**{atividade['area']} — {atividade['titulo']}** "
                    f"{'✅ concluída' if feito else '⏳ pendente'}"
                )
                if atividade["descricao"]:
                    st.write(atividade["descricao"])
                if atividade["orientacao"]:
                    st.caption(f"Orientação: {atividade['orientacao']}")
                if permitir_concluir and not feito:
                    if st.button("Marcar como concluída", key=f"concluir-{atividade['id']}"):
                        con.execute(
                            "UPDATE atividades SET status = 'concluida' WHERE id = ?",
                            (atividade["id"],),
                        )
                        con.commit()
                        st.rerun()


def mostrar_registros(crianca):
    registros = db.registros_da_crianca(con, crianca["id"])
    if not registros:
        st.info("Nenhum registro ainda.")
        return
    for registro in registros:
        humor = "⭐" * (registro["humor"] or 0)
        cartao(
            f"{registro['data']} {humor}",
            f"<strong>Como foi:</strong> {registro['como_foi'] or '—'}<br>"
            f"<strong>Dificuldades:</strong> {registro['dificuldades'] or '—'}<br>"
            f"<strong>Conquistas:</strong> {registro['conquistas'] or '—'}",
        )


def mostrar_supervisoes(crianca):
    supervisoes = db.supervisoes_da_crianca(con, crianca["id"])
    if not supervisoes:
        st.info("Nenhuma supervisão agendada.")
        return
    for sup in supervisoes:
        texto = f"Status: {sup['status']}"
        if sup["observacoes"]:
            texto += f"<br>{sup['observacoes']}"
        if sup["link"]:
            texto += f'<br><a href="{sup["link"]}" target="_blank">Entrar na videochamada</a>'
        cartao(f"📅 {sup['data']} às {sup['hora'] or '—'}", texto)


def mostrar_documentos(crianca):
    documentos = db.documentos_da_crianca(con, crianca["id"])
    if not documentos:
        st.info("Nenhum documento no prontuário ainda.")
        return
    for doc in documentos:
        texto = f"{doc['tipo'] or 'Documento'} · {doc['data'] or ''}"
        if doc["descricao"]:
            texto += f"<br>{doc['descricao']}"
        if doc["link"]:
            texto += f'<br><a href="{doc["link"]}" target="_blank">Abrir documento</a>'
        cartao(f"🗂️ {doc['titulo']}", texto)


def mostrar_biblioteca():
    st.subheader("Biblioteca de apoio")
    st.write("Conteúdos curtos para a família aplicar no dia a dia. (Textos completos entram na próxima etapa do projeto.)")
    colunas = st.columns(2)
    for i, (titulo, texto) in enumerate(BIBLIOTECA):
        with colunas[i % 2]:
            cartao(f"📚 {titulo}", texto)


def mostrar_evolucao(crianca):
    registros = db.registros_da_crianca(con, crianca["id"], limite=200)
    atividades = db.atividades_da_crianca(con, crianca["id"])
    concluidas = sum(1 for a in atividades if a["status"] == "concluida")
    col1, col2, col3 = st.columns(3)
    col1.metric("Registros da família", len(registros))
    col2.metric("Atividades concluídas", f"{concluidas}/{len(atividades)}")
    humores = [r["humor"] for r in registros if r["humor"]]
    col3.metric("Humor médio (1–5)", f"{sum(humores)/len(humores):.1f}" if humores else "—")
    conquistas = [r for r in registros if r["conquistas"] and r["conquistas"] != "—"]
    if conquistas:
        st.subheader("Conquistas recentes 🌟")
        for registro in conquistas[:10]:
            cartao(registro["data"], registro["conquistas"])
    st.subheader("Histórico de registros")
    mostrar_registros(crianca)


# ------------------------------------------------------------- área da família
def area_responsavel(usuario):
    crianca = db.obter_crianca(con, usuario["crianca_id"]) if usuario["crianca_id"] else None
    if not crianca:
        st.error("Sua conta ainda não está vinculada a uma criança. Fale com o profissional responsável.")
        return
    pagina = st.sidebar.radio(
        "Menu",
        ["Início", "Perfil e plano", "Atividades da semana", "Registro da família",
         "Evolução", "Supervisões", "Documentos", "Biblioteca de apoio"],
    )
    if pagina == "Início":
        st.header(f"Olá, {usuario['nome']}! 💙")
        hoje = date.today().weekday()
        if hoje < 5:
            do_dia = [a for a in db.atividades_da_crianca(con, crianca["id"]) if a["dia_semana"] == hoje]
            st.subheader(f"Atividade de hoje — {DIAS[hoje]}")
            if do_dia:
                for atividade in do_dia:
                    cartao(f"{atividade['area']} — {atividade['titulo']}",
                           atividade["descricao"] or "")
            else:
                st.info("Hoje não há atividade programada. Aproveite para brincar livremente!")
        else:
            st.info("Fim de semana: sem atividade programada. Registre como foram os dias na aba Registro da família.")
        mostrar_perfil_e_plano(crianca)
    elif pagina == "Perfil e plano":
        mostrar_perfil_e_plano(crianca)
    elif pagina == "Atividades da semana":
        mostrar_atividades(crianca, permitir_concluir=True)
    elif pagina == "Registro da família":
        st.header("Registro da família")
        st.write("Conte como foi o dia: isso ajuda o profissional a ajustar o plano.")
        with st.form("novo-registro"):
            data_registro = st.date_input("Data", value=date.today())
            como_foi = st.text_area("Como foi?")
            dificuldades = st.text_area("Dificuldades")
            conquistas = st.text_area("Conquistas 🌟")
            humor = st.slider("Como estava o humor da criança? (1 = muito difícil, 5 = ótimo)", 1, 5, 3)
            if st.form_submit_button("Salvar registro", type="primary"):
                con.execute(
                    """INSERT INTO registros (crianca_id, autor_id, data, como_foi, dificuldades, conquistas, humor)
                       VALUES (?,?,?,?,?,?,?)""",
                    (crianca["id"], usuario["id"], data_registro.isoformat(),
                     como_foi, dificuldades, conquistas, humor),
                )
                con.commit()
                st.success("Registro salvo. Obrigado por compartilhar! 💙")
        st.subheader("Registros anteriores")
        mostrar_registros(crianca)
    elif pagina == "Evolução":
        st.header("Evolução")
        mostrar_evolucao(crianca)
    elif pagina == "Supervisões":
        st.header("Supervisões e videochamadas")
        mostrar_supervisoes(crianca)
    elif pagina == "Documentos":
        st.header("Prontuário e documentos")
        mostrar_documentos(crianca)
    elif pagina == "Biblioteca de apoio":
        mostrar_biblioteca()


# ---------------------------------------------------------- área profissional
def selecionar_crianca(usuario):
    criancas = db.listar_criancas(con, usuario["id"]) or db.listar_criancas(con)
    if not criancas:
        st.info("Nenhuma criança cadastrada ainda. Cadastre a primeira em **Famílias e crianças**.")
        return None
    nomes = {f"{c['nome']} (#{c['id']})": c for c in criancas}
    escolha = st.selectbox("Criança", list(nomes.keys()))
    return nomes[escolha]


def area_profissional(usuario):
    pagina = st.sidebar.radio(
        "Menu",
        ["Início", "Famílias e crianças", "Planos e atividades", "Registros e evolução",
         "Supervisões", "Documentos", "Biblioteca de apoio"],
    )
    if pagina == "Início":
        st.header(f"Olá, {usuario['nome']}! 💙")
        criancas = db.listar_criancas(con, usuario["id"]) or db.listar_criancas(con)
        col1, col2 = st.columns(2)
        col1.metric("Crianças acompanhadas", len(criancas))
        total_registros = con.execute("SELECT COUNT(*) FROM registros").fetchone()[0]
        col2.metric("Registros das famílias", total_registros)
        for crianca in criancas:
            cartao(crianca["nome"],
                   f"{idade(crianca['nascimento'])} · Responsável: {crianca['responsavel_nome'] or '—'}")
    elif pagina == "Famílias e crianças":
        st.header("Famílias e crianças")
        with st.expander("➕ Cadastrar criança e conta da família", expanded=False):
            with st.form("nova-crianca"):
                nome = st.text_input("Nome da criança")
                nascimento = st.date_input("Nascimento", value=date(2020, 1, 1),
                                           min_value=date(2005, 1, 1), max_value=date.today())
                responsavel = st.text_input("Nome do responsável")
                email = st.text_input("E-mail do responsável (login)")
                senha = st.text_input("Senha inicial da família", type="password")
                diagnostico = st.text_input("Diagnóstico / perfil (resumo)")
                observacoes = st.text_area("Observações")
                if st.form_submit_button("Cadastrar", type="primary"):
                    if not (nome.strip() and responsavel.strip() and email.strip() and len(senha) >= 6):
                        st.error("Preencha nome, responsável, e-mail e uma senha com pelo menos 6 caracteres.")
                    else:
                        try:
                            cur = con.execute(
                                """INSERT INTO criancas (nome, nascimento, responsavel_nome, diagnostico, observacoes, profissional_id)
                                   VALUES (?,?,?,?,?,?)""",
                                (nome.strip(), nascimento.isoformat(), responsavel.strip(),
                                 diagnostico, observacoes, usuario["id"]),
                            )
                            crianca_id = cur.lastrowid
                            con.commit()
                            db.criar_usuario(con, responsavel, email, senha, "responsavel", crianca_id)
                            st.success(f"{nome} cadastrado(a) e conta da família criada para {email}.")
                            st.rerun()
                        except sqlite3.IntegrityError:
                            st.error("Já existe uma conta com esse e-mail.")
        crianca = selecionar_crianca(usuario)
        if crianca:
            mostrar_perfil_e_plano(crianca)
            st.subheader("Acessos da família (permissões)")
            for resp in db.responsaveis_da_crianca(con, crianca["id"]):
                col1, col2 = st.columns([3, 1])
                col1.write(f"{resp['nome']} — {resp['email']} ({'ativo' if resp['ativo'] else 'desativado'})")
                rotulo = "Desativar acesso" if resp["ativo"] else "Reativar acesso"
                if col2.button(rotulo, key=f"permissao-{resp['id']}"):
                    con.execute("UPDATE usuarios SET ativo = ? WHERE id = ?",
                                (0 if resp["ativo"] else 1, resp["id"]))
                    con.commit()
                    st.rerun()
    elif pagina == "Planos e atividades":
        st.header("Planos e atividades")
        crianca = selecionar_crianca(usuario)
        if not crianca:
            return
        plano = db.plano_da_crianca(con, crianca["id"])
        with st.form("plano"):
            st.subheader("Plano individual")
            titulo = st.text_input("Título", value=plano["titulo"] if plano else "")
            objetivos = st.text_area("Objetivos", value=plano["objetivos"] if plano else "")
            estrategias = st.text_area("Estratégias", value=plano["estrategias"] if plano else "")
            if st.form_submit_button("Salvar plano", type="primary"):
                con.execute(
                    "INSERT INTO planos (crianca_id, titulo, objetivos, estrategias) VALUES (?,?,?,?)",
                    (crianca["id"], titulo, objetivos, estrategias),
                )
                con.commit()
                st.success("Plano salvo.")
                st.rerun()
        with st.expander("➕ Nova atividade da semana"):
            with st.form("nova-atividade"):
                dia = st.selectbox("Dia da semana", DIAS)
                area = st.selectbox("Área", AREAS)
                titulo_atividade = st.text_input("Título da atividade")
                descricao = st.text_area("Descrição")
                orientacao = st.text_area("Orientação para a família")
                if st.form_submit_button("Adicionar atividade", type="primary"):
                    if titulo_atividade.strip():
                        con.execute(
                            """INSERT INTO atividades (crianca_id, dia_semana, area, titulo, descricao, orientacao)
                               VALUES (?,?,?,?,?,?)""",
                            (crianca["id"], DIAS.index(dia), area, titulo_atividade.strip(),
                             descricao, orientacao),
                        )
                        con.commit()
                        st.success("Atividade adicionada.")
                        st.rerun()
                    else:
                        st.error("Informe o título da atividade.")
        mostrar_atividades(crianca)
    elif pagina == "Registros e evolução":
        st.header("Registros e evolução")
        crianca = selecionar_crianca(usuario)
        if crianca:
            mostrar_evolucao(crianca)
    elif pagina == "Supervisões":
        st.header("Supervisões e videochamadas")
        crianca = selecionar_crianca(usuario)
        if not crianca:
            return
        with st.expander("➕ Agendar supervisão"):
            with st.form("nova-supervisao"):
                data_sup = st.date_input("Data", value=date.today())
                hora = st.text_input("Hora", value="19:00")
                link = st.text_input("Link da videochamada (Meet, Zoom etc.)")
                observacoes = st.text_area("Observações")
                if st.form_submit_button("Agendar", type="primary"):
                    con.execute(
                        "INSERT INTO supervisoes (crianca_id, data, hora, link, observacoes) VALUES (?,?,?,?,?)",
                        (crianca["id"], data_sup.isoformat(), hora, link, observacoes),
                    )
                    con.commit()
                    st.success("Supervisão agendada.")
                    st.rerun()
        mostrar_supervisoes(crianca)
    elif pagina == "Documentos":
        st.header("Prontuário e documentos")
        crianca = selecionar_crianca(usuario)
        if not crianca:
            return
        with st.expander("➕ Adicionar documento"):
            with st.form("novo-documento"):
                titulo = st.text_input("Título")
                tipo = st.selectbox("Tipo", ["Plano", "Relatório", "Avaliação", "Laudo", "Outro"])
                descricao = st.text_area("Descrição")
                link = st.text_input("Link do documento (Drive etc.)")
                if st.form_submit_button("Adicionar", type="primary"):
                    if titulo.strip():
                        con.execute(
                            "INSERT INTO documentos (crianca_id, titulo, tipo, descricao, link, data) VALUES (?,?,?,?,?,?)",
                            (crianca["id"], titulo.strip(), tipo, descricao, link, date.today().isoformat()),
                        )
                        con.commit()
                        st.success("Documento adicionado.")
                        st.rerun()
                    else:
                        st.error("Informe o título.")
        mostrar_documentos(crianca)
    elif pagina == "Biblioteca de apoio":
        mostrar_biblioteca()


# ------------------------------------------------------------------------ main
def main():
    usuario = st.session_state.get("usuario")
    if not usuario:
        tela_login()
        return
    st.sidebar.markdown("### 💙 Conexão Azul")
    st.sidebar.write(f"**{usuario['nome']}**")
    st.sidebar.caption("Profissional" if usuario["papel"] == "profissional" else "Responsável")
    if st.sidebar.button("Sair"):
        del st.session_state["usuario"]
        st.rerun()
    st.sidebar.caption("Protótipo/piloto — não use dados reais de crianças.")
    if usuario["papel"] == "profissional":
        area_profissional(usuario)
    else:
        area_responsavel(usuario)


main()
