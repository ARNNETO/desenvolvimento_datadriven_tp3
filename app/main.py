# Importa bibliotecas
from pathlib import Path
import pandas as pd
from langchain_groq import ChatGroq
from langchain.tools import tool
# from pydantic import BaseModel
from langchain.agents import create_agent
import unicodedata
from langgraph.checkpoint.memory import InMemorySaver
import streamlit as st

#----------------------------------------------------------------------
# BASE DE DADOS
#----------------------------------------------------------------------
# Carrega o arquivo com a base de dados
colunas = ["mes", "ano", "munic", "feminicidio", "roubo_celular"]
caminho_base = Path(__file__).resolve().with_name("BaseDPEvolucaoMensalCisp.csv")
df_base = pd.read_csv(caminho_base, sep=";", encoding="latin-1", usecols=colunas)


# Função para normalizar os nomes dos municípios
def normalizar_municipio(nome: str) -> str:
    nome = nome.strip().casefold()
    nome_decomposto = unicodedata.normalize("NFD", nome)

    return "".join(
        caractere
        for caractere in nome_decomposto
        if not unicodedata.combining(caractere)
    )


# Trata os dados
indicadores = ["feminicidio", "roubo_celular"]
df_base_tratada = df_base.loc[
    df_base["munic"].notna() & df_base["mes"].isin(range(1, 13))
].copy()
df_base_tratada["munic_normalizado"] = df_base_tratada["munic"].map(
    normalizar_municipio
)
df_base_tratada = df_base_tratada.loc[
    df_base_tratada["munic_normalizado"].ne("")
].copy()
df_base_tratada[indicadores] = df_base_tratada[indicadores].fillna(0).astype(int)

agrupamento = df_base_tratada.groupby(["ano", "munic_normalizado"])
meses_por_municipio = agrupamento["mes"].nunique()
df_base_agrupada = agrupamento[indicadores].sum()
df_base_agrupada = df_base_agrupada.loc[meses_por_municipio.eq(12)].reset_index()

#----------------------------------------------------------------------
# CONFIGURAÇÃO DO MODELO
#----------------------------------------------------------------------
MODELO = "openai/gpt-oss-20b"

#----------------------------------------------------------------------
# CONFIGURAÇÃO DAS TOOLS
#----------------------------------------------------------------------
# Define a ferramenta para consulta de feminicídios
@tool
def consulta_feminicidio(municipio: str, ano: int) -> str:
    """Consulta a quantidade de feminicídios no município e ano informados."""
    nome_municipio = municipio.strip()
    # municipios_da_base = df_base_agrupada["munic"].str.strip().str.casefold()
    municipio_normalizado = normalizar_municipio(nome_municipio)

    ocorrencias = df_base_agrupada.loc[
        (df_base_agrupada["munic_normalizado"] == municipio_normalizado)
        & (df_base_agrupada["ano"] == ano),
        "feminicidio",
    ]
    if ocorrencias.empty:
        return f"Não há dados anuais completos para {nome_municipio} em {ano}."

    total = int(ocorrencias.sum())
    return f"Total de feminicídios em {nome_municipio} em {ano}: {total}."

# Define a ferramenta para consulta de roubos de celulares
@tool
def consulta_roubo_celular(municipio: str, ano: int) -> str:
    """Consulta a quantidade de roubos de celular no município e ano informados."""
    nome_municipio = municipio.strip()
    # municipios_da_base = df_base_agrupada["munic"].str.strip().str.casefold()
    municipio_normalizado = normalizar_municipio(nome_municipio)

    ocorrencias = df_base_agrupada.loc[
        (df_base_agrupada["munic_normalizado"] == municipio_normalizado)
        & (df_base_agrupada["ano"] == ano),
        "roubo_celular",
    ]
    if ocorrencias.empty:
        return f"Não há dados anuais completos para {nome_municipio} em {ano}."

    total = int(ocorrencias.sum())
    return f"Total de roubos de celular em {nome_municipio} em {ano}: {total}."

#----------------------------------------------------------------------
# CONFIGURAÇÃO DO AGENTE
#----------------------------------------------------------------------
# Instancia o agente
if "agente_isp" not in st.session_state:
    st.session_state["agente_isp"] = create_agent(
        model=ChatGroq(model=MODELO),
        tools=[consulta_feminicidio, consulta_roubo_celular],
        checkpointer=InMemorySaver(),
        system_prompt=(
            "Você consulta totais de feminicídios e roubos de celular "
            "nos municípios do estado do Rio de Janeiro. "
            "Em perguntas de continuação, reaproveite o indicador, o município "
            "e o ano da consulta anterior quando esses dados forem omitidos. "
            "Use os novos valores informados pelo usuário. "
            "Se ainda faltar algum dado necessário, peça esse dado. "
            "Use a ferramenta correspondente para cada consulta solicitada. "
            "Responda em português com os totais retornados pelas ferramentas "
            "e informe quando elas indicarem que os dados estão indisponíveis."
        ),
    )

# Inicializa o histórico do chat
if "turnos_isp" not in st.session_state:
    st.session_state["turnos_isp"] = []

# Função para receber perguntas e retornar respostas
def recebe_perguntas(pergunta: str) -> None:
    config = {"configurable": {"thread_id": "conversa-1"}}
    with st.chat_message("user"):
        st.text(pergunta)

    with st.chat_message("assistant"):
        with st.spinner("Consultando os dados..."):
            resultado = st.session_state["agente_isp"].invoke(
                {"messages": [{"role": "user", "content": pergunta}]},
                config=config,
            )

        resposta = resultado["messages"][-1].content
        st.markdown(resposta)

    st.session_state["turnos_isp"].append(
        {"pergunta": pergunta, "resposta": resposta}
    )


#----------------------------------------------------------------------
# CONFIGURAÇÃO DO STREAMLIT
#----------------------------------------------------------------------
st.title("Consulta de Feminicídio e Roubo no estado do Rio de Janeiro")
st.subheader("Fique por dentro de como está a segurança de sua cidade")
st.write(
    """
    Objetivo da aplicação
O painel permite consultar os totais anuais de feminicídios e roubos de celular nos municípios do estado do Rio de Janeiro. O usuário faz perguntas em linguagem natural, e o agente consulta a base de dados do Instituto de Segurança Pública do Rio de Janeiro (ISP-RJ) para responder. A aplicação facilita o acesso a esses indicadores sem exigir que o usuário abra o CSV ou faça os cálculos manualmente.
Público-alvo
O painel é voltado a moradores do estado do Rio de Janeiro, estudantes, pesquisadores, jornalistas e profissionais da gestão pública interessados em consultar registros de feminicídios e roubos de celular por município e ano.
Principais funcionalidades planejadas
- Consulta por linguagem natural. O usuário informa o indicador, o município e o ano. O agente aciona a ferramenta correspondente e apresenta o total de ocorrências.
- Perguntas de continuação. O agente usa o contexto da conversa para entender perguntas como “E em 2025?”, mantendo o município e o indicador da consulta anterior.
- Reconhecimento de variações no nome do município. Nomes como “Niterói”, “niteroi” e “NITERÓI” são tratados como o mesmo município.
- Validação da cobertura anual. O painel apresenta o total quando há registros na base para os 12 meses daquele município e ano. Se a cobertura for incompleta, o agente informa que o total anual está indisponível.
- Histórico da sessão. As perguntas e respostas ficam visíveis no chat. Quando faltam informações para consultar a base, o agente pede os dados necessários.)
"""
)
st.write("---")
st.write("Diga qual é a cidade e o ano para ter acesso a quantidade total.")

# Exibe as perguntas e respostas anteriores.
for turno in st.session_state["turnos_isp"]:
    with st.chat_message("user"):
        st.text(turno["pergunta"])
    with st.chat_message("assistant"):
        st.markdown(turno["resposta"])

pergunta = st.chat_input(
    "Exemplo: Quantos roubos de celulares ocorreram em Niterói em 2024?"
)

if pergunta and pergunta.strip():
    recebe_perguntas(pergunta.strip())
