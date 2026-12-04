# Painel de feminicídios e roubos de celular no Rio de Janeiro

O painel permite consultar os totais anuais de feminicídios e roubos de celular por município no estado do Rio de Janeiro. O usuário faz perguntas em português pelo chat, e o agente consulta os registros do Instituto de Segurança Pública do Rio de Janeiro (ISP-RJ).

O projeto é voltado a moradores, estudantes, pesquisadores, jornalistas e profissionais da gestão pública que desejam consultar esses indicadores sem precisar abrir o CSV e calcular os totais manualmente.

## Funcionalidades

- Consulta o total anual de um ou dos dois indicadores por município.
- Aceita nomes de municípios com ou sem acento e em maiúsculas ou minúsculas.
- Pede as informações que faltam para fazer a consulta.
- Retoma o contexto em perguntas como “E em 2025?” e exibe o histórico do chat durante a sessão.
- Informa quando o município e o ano consultados têm cobertura insuficiente para apresentar um total anual.

## Arquivos do projeto

| Arquivo | Função |
| --- | --- |
| `main.py` | Carrega o CSV, calcula os totais, define as ferramentas do agente e exibe o painel em Streamlit. |
| `BaseDPEvolucaoMensalCisp.csv` | Base de dados do ISP-RJ usada para as consultas. Deve ficar na mesma pasta que `main.py`. |
| `readme.md` | Documenta a configuração, a execução e os casos de validação. |

## Como executar

Você precisa de Python 3.10 ou superior, uma chave da API da Groq e o CSV do ISP-RJ. No macOS ou Linux, abra o terminal na pasta que contém `main.py` e execute os comandos abaixo.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install streamlit pandas "langchain>=1,<2" langchain-groq langgraph
```

Configure a chave da Groq na sessão do terminal e inicie o Streamlit. Substitua o valor de exemplo pela sua chave.

```bash
export GROQ_API_KEY="sua_chave_da_groq"
python -m streamlit run main.py
```

## Como funciona

O pandas lê o CSV com separador `;` e codificação `latin-1`. O pipeline usa as colunas `mes`, `ano`, `munic`, `feminicidio` e `roubo_celular`. Ele normaliza os nomes dos municípios e soma os registros de cada indicador por município e ano. São exibidos totais apenas para combinações com registros nos 12 meses. Na soma, valores ausentes nas colunas dos indicadores são tratados como zero.

O agente usa o modelo `openai/gpt-oss-20b` pela API da Groq. O LangChain disponibiliza duas ferramentas ao modelo, `consulta_feminicidio` e `consulta_roubo_celular`. Cada ferramenta recebe o município e o ano e busca o total calculado no pandas. O LangGraph mantém o contexto da conversa em memória com `InMemorySaver`, e o Streamlit exibe as mensagens no chat.

## Exemplos de perguntas

1. Quantos roubos de celular ocorreram em Niterói em 2024?
2. E em 2025?
3. Quantos feminicídios e roubos de celular ocorreram em Niterói em 2024?

## Casos de validação

| Caso | Como testar | Resultado esperado |
| --- | --- | --- |
| Consulta de feminicídios | Perguntar pelo total de feminicídios em um município e ano com cobertura completa. | O total corresponde à soma da coluna `feminicidio` no CSV. |
| Consulta de roubos de celular | Perguntar pelo total de roubos de celular para o mesmo município e ano. | O total corresponde à soma da coluna `roubo_celular` no CSV. |
| Consulta dos dois indicadores | Solicitar ambos os totais na mesma pergunta. | A resposta apresenta o total de cada indicador com o nome correspondente. |
| Continuação da conversa | Depois de consultar roubos de celular em Niterói em 2024, perguntar “E em 2025?”. | O agente mantém o município e o indicador e consulta o ano de 2025. |
| Informação ausente | Em uma nova sessão, perguntar “Quantos feminicídios ocorreram em 2024?”. | O agente pede o município. |
| Variações no nome | Repetir a consulta usando “Niterói”, “niteroi” e “NITERÓI”. | As três consultas retornam o mesmo total. |
| Cobertura incompleta | Consultar um município e ano com registros em menos de 12 meses. | A resposta informa que o total anual está indisponível. |
| Total igual a zero | Consultar um indicador cuja soma é zero em um município e ano com os 12 meses registrados. | A resposta informa zero ocorrências. |
| Histórico no chat | Enviar duas perguntas na mesma sessão. | As duas perguntas e suas respostas aparecem na ordem de envio, uma vez cada. |
