# Importa bibliotecas
import os
import pandas as pd
from langchain_groq import ChatGroq
from langchain.tools import tool
# from pydantic import BaseModel
from langchain.agents import create_agent
import unicodedata
from langgraph.checkpoint.memory import InMemorySaver


#----------------------------------------------------------------------
# BASE DE DADOS
#----------------------------------------------------------------------
# Carrega o arquivo com a base de dados
columns = ['mes', 'ano', 'munic', 'feminicidio', 'roubo_celular']
df_base = pd.read_csv("app/BaseDPEvolucaoMensalCisp.csv", 
                      sep=";", 
                      encoding="latin-1",
                      usecols=columns)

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
municipios = set(df_base["munic"].dropna())
meses_por_ano = df_base.groupby("ano")["mes"].nunique()
anos_completos = set(meses_por_ano[meses_por_ano == 12].index)

df_base_tratada = df_base[
    (df_base["ano"].isin(anos_completos)) & 
    (df_base["munic"].isin(municipios))
]
df_base_tratada['feminicidio'] = df_base_tratada["feminicidio"].fillna(0).astype(int)
df_base_tratada['roubo_celular'] = df_base_tratada["roubo_celular"].fillna(0).astype(int)
df_base_agrupada = df_base_tratada.groupby(["ano","munic"]).agg({
    "feminicidio": "sum",
    "roubo_celular": "sum"
}).reset_index()

df_base_agrupada["munic_normalizado"] = (
    df_base_agrupada["munic"].map(normalizar_municipio)
)

#----------------------------------------------------------------------
# CONFIGURAÇÃO DO MODELO
#----------------------------------------------------------------------
model = ChatGroq(model="openai/gpt-oss-20b")

#----------------------------------------------------------------------
# CONFIGURAÇÃO DAS TOOLS
#----------------------------------------------------------------------
# Define a ferramenta para consulta de feminicídios
@tool()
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
        return f"Nenhum registro encontrado para {nome_municipio} em {ano}."

    total = int(ocorrencias.sum())
    return f"Total de feminicídios em {nome_municipio} em {ano}: {total}."

# Define a ferramenta para consulta de roubos de celulares
@tool()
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
        return f"Nenhum registro encontrado para {nome_municipio} em {ano}."

    total = int(ocorrencias.sum())
    return f"Total de roubos de celular em {nome_municipio} em {ano}: {total}."

# Instancia o agente
agent = create_agent(
    model = model,
    tools=[consulta_feminicidio,consulta_roubo_celular],
    checkpointer=InMemorySaver(),
    system_prompt=(      
        "Você consulta totais de feminicídios e roubos de celular "
        "nos municípios do estado do Rio de Janeiro. "
        "Se faltar o município ou o ano, peça a informação. "
        "Use a ferramenta correspondente ao indicador solicitado. "
        "Se a ferramenta não encontrar registros, informe isso ao usuário. "
        "Apresente o resultado com o indicador, o município e o ano."
    )
)
config = {"configurable": {"thread_id":"conversa-1"}}

perguntas = [
    "Quantos feminicídios foram registrados em Angra dos Reis em 2022?",
    "E quantos roubos de celular?",
]

for pergunta in perguntas:
    resultado = agent.invoke(
        {"messages": [{"role": "user", "content": pergunta}]},
        config=config,
    )
    print(resultado["messages"][-1].content)