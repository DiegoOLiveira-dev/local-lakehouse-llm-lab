import os
import streamlit as st
import pandas as pd
import plotly.express as px
from agent import TextToSQLAgent

st.set_page_config(
    page_title="Lakehouse Chat",
    page_icon="🏔️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------------
# Sidebar — configuração e seletor de provedor
# ---------------------------------------------------------------------------
with st.sidebar:
    st.title("🏔️ Lakehouse Chat")
    st.caption("Text-to-SQL com LLM")
    st.divider()

    # Seletor de provedor
    st.subheader("Provedor LLM")

    groq_key_env = os.getenv("GROQ_API_KEY", "")
    provider = st.radio(
        "Provedor",
        options=["ollama", "groq"],
        format_func=lambda x: "🖥️ Ollama (local)" if x == "ollama" else "⚡ Groq (API)",
        horizontal=True,
        label_visibility="collapsed",
    )

    if provider == "groq":
        groq_key = st.text_input(
            "GROQ_API_KEY",
            value=groq_key_env,
            type="password",
            placeholder="gsk_...",
            help="Obtenha grátis em console.groq.com",
        )
        groq_model = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
        st.caption(f"Modelo: `{groq_model}`  •  ~1–3s por resposta")
        if groq_key:
            os.environ["GROQ_API_KEY"] = groq_key
        else:
            st.warning("Informe a GROQ_API_KEY para usar este provedor.", icon="🔑")
    else:
        ollama_model = os.getenv("OLLAMA_MODEL", "llama3.2")
        st.caption(f"Modelo: `{ollama_model}`  •  ~40–80s por resposta (CPU)")

    st.divider()
    st.caption("**Catálogo:** `iceberg.analise`")

    st.subheader("Tabelas disponíveis")
    with st.expander("📋 documentos"):
        st.markdown("""
| Coluna | Tipo |
|---|---|
| documento | CPF ou CNPJ |
| tipo_documento | 'CPF' / 'CNPJ' |
| nome | nome fictício |
| idade | só CPF |
| regiao / cidade | localização |
| cnae_codigo | só CNPJ |
| cnae_descricao | só CNPJ |
""")
    with st.expander("💸 transacoes"):
        st.markdown("""
| Coluna | Tipo |
|---|---|
| documento_origem | quem enviou |
| documento_destino | quem recebeu |
| tipo_transacao | pix/doc/ted/cartão |
| data_transacao | 2023–2024 |
| valor | R$ |
""")
    with st.expander("👨‍👩‍👧 relacoes_familiares"):
        st.markdown("""
| Coluna | Tipo |
|---|---|
| documento_p1 | CPF pessoa 1 |
| documento_p2 | CPF pessoa 2 |
| grau_parentesco | filho/conjuge/tio... |
""")

    st.divider()
    st.subheader("Exemplos")
    exemplos = [
        "Quais as 5 pessoas que mais enviaram via PIX?",
        "Total movimentado por região",
        "Transações acima de R$100.000",
        "CNPJs de tecnologia que mais receberam",
        "Familiares que fizeram transações entre si",
        "Média de idade por região",
        "Transações por mês em 2024",
        "Graus de parentesco mais comuns",
    ]
    for ex in exemplos:
        if st.button(ex, use_container_width=True, key=ex):
            st.session_state.pending_question = ex

    if st.button("🗑️ Limpar conversa", use_container_width=True):
        st.session_state.messages = []
        st.rerun()

# ---------------------------------------------------------------------------
# Estado
# ---------------------------------------------------------------------------
if "messages" not in st.session_state:
    st.session_state.messages = []
if "pending_question" not in st.session_state:
    st.session_state.pending_question = None


# ---------------------------------------------------------------------------
# Agente — recriado quando o provedor muda (chave do cache inclui provider)
# ---------------------------------------------------------------------------
@st.cache_resource(show_spinner="Inicializando agente...")
def get_agent(provider: str) -> TextToSQLAgent:
    return TextToSQLAgent(provider=provider)


can_run = provider == "ollama" or bool(os.getenv("GROQ_API_KEY", ""))
agent = get_agent(provider) if can_run else None

# ---------------------------------------------------------------------------
# Helpers de renderização
# ---------------------------------------------------------------------------
def _render_df_and_chart(df: pd.DataFrame):
    st.dataframe(df, use_container_width=True)
    num_cols = df.select_dtypes("number").columns.tolist()
    cat_cols = df.select_dtypes("object").columns.tolist()
    if num_cols and cat_cols and len(df) > 1:
        try:
            fig = px.bar(
                df.head(20),
                x=cat_cols[0], y=num_cols[0],
                title=f"{num_cols[0]} por {cat_cols[0]}",
                color_discrete_sequence=["#4F8BF9"],
            )
            fig.update_layout(xaxis_tickangle=-30, margin=dict(t=40, b=10), height=380)
            st.plotly_chart(fig, use_container_width=True)
        except Exception:
            pass


def render_assistant_message(msg: dict):
    st.markdown(msg["content"])
    if msg.get("sql"):
        with st.expander("🔍 SQL gerado"):
            st.code(msg["sql"], language="sql")
    df = msg.get("df")
    if df is not None and not df.empty:
        _render_df_and_chart(df)
    if msg.get("error"):
        st.error(f"`{msg['error']}`", icon="⚠️")


# ---------------------------------------------------------------------------
# Cabeçalho
# ---------------------------------------------------------------------------
st.header("💬 Converse com seu Lakehouse")
st.caption("Pergunte em português — o LLM gera o SQL, executa no Trino e interpreta o resultado.")
st.divider()

# ---------------------------------------------------------------------------
# Histórico
# ---------------------------------------------------------------------------
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        if msg["role"] == "user":
            st.markdown(msg["content"])
        else:
            render_assistant_message(msg)

# ---------------------------------------------------------------------------
# Input
# ---------------------------------------------------------------------------
user_input = st.chat_input(
    "Faça uma pergunta sobre os dados...",
    disabled=not can_run,
)
question = user_input or st.session_state.pop("pending_question", None)

if question and not can_run:
    st.warning("Configure a GROQ_API_KEY na sidebar para usar o Groq.", icon="🔑")
    question = None

if question:
    st.session_state.messages.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.markdown(question)

    with st.chat_message("assistant"):
        sql, df, answer, error = None, None, "", None

        # Etapa 1 — gerar SQL
        spinner_sql = "🧠 Gerando SQL..." if provider == "ollama" else "⚡ Gerando SQL via Groq..."
        with st.spinner(spinner_sql):
            try:
                sql = agent.generate_sql(question)
            except Exception as exc:
                error = str(exc)
                st.error(f"Não consegui gerar o SQL: `{error}`", icon="⚠️")

        if sql:
            with st.expander("🔍 SQL gerado", expanded=False):
                st.code(sql, language="sql")

            # Etapa 2 — executar no Trino
            with st.spinner("⚡ Executando no Trino..."):
                try:
                    df = agent.execute(sql)
                except Exception as exc:
                    error = str(exc)
                    st.error(f"Erro ao executar o SQL: `{error}`", icon="⚠️")

            if df is not None and not df.empty:
                _render_df_and_chart(df)

            # Etapa 3 — interpretar em streaming
            st.markdown("**Análise:**")
            try:
                answer = st.write_stream(
                    agent.stream_answer(question, sql, df if df is not None else pd.DataFrame())
                )
            except Exception as exc:
                error = str(exc)
                answer = "Não consegui interpretar o resultado."
                st.warning(answer)

    st.session_state.messages.append({
        "role":    "assistant",
        "content": answer,
        "sql":     sql,
        "df":      df,
        "error":   error,
    })
