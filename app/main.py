# Importa bibliotecas
import os
import pandas as  pd
from langchain_core.prompts import PromptTemplate
from langchain_groq import ChatGroq
from langchain_core.tools import BaseTool
from pydantic import BaseModel

#----------------------------------------------------------------------
# BASE DE DADOS
#----------------------------------------------------------------------
# Carrega o arquivo com a base de dados
columns = ['mes', 'ano', 'munic', 'feminicidio', 'roubo_celular']
df_base = pd.read_csv("app/BaseDPEvolucaoMensalCisp.csv", 
                      sep=";", 
                      encoding="latin-1",
                      usecols=columns)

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

#----------------------------------------------------------------------
# CONFIGURAÇÃO DOMODELO
#----------------------------------------------------------------------
llm = ChatGroq(model="openai/gpt-oss-20b")

#----------------------------------------------------------------------
# CONFIGURAÇÃO DAS TOOLS
#----------------------------------------------------------------------
# Define formato de entrada 
class ConsultaBaseInput(BaseModel):
    municipio: str
    ano: int

# Define a tool para consulta de feminicídios 
class ConsultaFeminicidioTool(BaseTool):
    name: str = "consulta_feminicidio"
    description: str = "Consulta a quantidade de feminicidios de acordo com o municiopio e ano informado."

    def _run(self, munic: str, ano: int) -> str:
        nome_municipio = munic.strip()
        municipios_da_base = df_base_agrupada["munic"].str.strip().str.casefold()

        ocorrencias = df_base_agrupada.loc[
            (municipios_da_base == nome_municipio.casefold())
            & (df_base_agrupada["ano"] == ano),
            "feminicidio",
        ]

        if ocorrencias.empty:
            return f"Nenhum registro encontrado para {nome_municipio} em {ano}."

        total = int(ocorrencias.sum())
        return f"Total de feminicídios em {nome_municipio} em {ano}: {total}."
        

# Define a tool para consulta de feminicídios 
class ConsultaRouboCelularTool(BaseTool):
    name: str = "consulta_roubo_celular"
    description: str = "Consulta a quantidade de roubo de celular de acordo com o municiopio e ano informado."

    def _run(self, munic: str, ano: int) -> str:
        nome_municipio = munic.strip()
        municipios_da_base = df_base_agrupada["munic"].str.strip().str.casefold()

        ocorrencias = df_base_agrupada.loc[
            (municipios_da_base == nome_municipio.casefold())
            & (df_base_agrupada["ano"] == ano),
            "roubo_celular",
        ]

        if ocorrencias.empty:
            return f"Nenhum registro encontrado para {nome_municipio} em {ano}."

        total = int(ocorrencias.sum())
        return f"Total de roubos de celular em {nome_municipio} em {ano}: {total}."



# prompt = PromptTemplate(
# template="Sentence: {sentence}\nTranslation in {language}:",
# input_variables=["sentence", "language"]
# )

# chain = prompt | llm
# resposta = chain.invoke({"sentence": "the cat is on the table","language": "spanish"})
# print(resposta.content)



