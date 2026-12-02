# Importa bibliotecas
import os
import pandas as  pd
from langchain_core.prompts import PromptTemplate
from langchain_groq import ChatGroq
from langchain_core.tools import BaseTool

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
df_base_tratada['feminicidio'] = df_base_tratada["feminicidio"].fillna(0)
df_base_tratada['roubo_celular'] = df_base_tratada["roubo_celular"].fillna(0)


print(df_base_tratada.head())


#----------------------------------------------------------------------
# CONFIGURAÇÃO DOMODELO
#----------------------------------------------------------------------
llm = ChatGroq(model="openai/gpt-oss-20b")

#----------------------------------------------------------------------
# CONFIGURAÇÃO DAS TOOLS
#----------------------------------------------------------------------
class ConsultaFeminicidioTool(BaseTool):
    name: str = "consulta_feminicidio"
    description: str = "Consulta a quantidade de feminicidios de acordo com o municiopio e ano informado."





# prompt = PromptTemplate(
# template="Sentence: {sentence}\nTranslation in {language}:",
# input_variables=["sentence", "language"]
# )

# chain = prompt | llm
# resposta = chain.invoke({"sentence": "the cat is on the table","language": "spanish"})
# print(resposta.content)



