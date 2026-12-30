import streamlit as st
import pandas as pd
import altair as alt
import json
import os
from datetime import datetime
from zoneinfo import ZoneInfo

ARQUIVO_DADOS = "tarefas.json"
FUSO_BR = ZoneInfo("America/Sao_Paulo")

# Configuração da página
st.set_page_config(page_title="Minhas Tarefas", page_icon="✅", layout="wide")


def agora_br():
    return datetime.now(FUSO_BR).strftime("%d/%m/%Y %H:%M")


def mes_atual_br():
    return datetime.now(FUSO_BR).strftime("%m/%Y")


def parse_data(data_str):
    if not data_str:
        return datetime.max
    for fmt in ("%d/%m/%Y %H:%M", "%d/%m/%Y"):
        try:
            return datetime.strptime(data_str, fmt)
        except ValueError:
            continue
    return datetime.max


def extrair_mes_ano(data_str):
    dt = parse_data(data_str)
    if dt == datetime.max:
        return "Sem data"
    return dt.strftime("%m/%Y")


def calcular_tempo_solucao_minutos(data_insercao, data_conclusao):
    if not data_insercao or not data_conclusao:
        return None
    dt_ini = parse_data(data_insercao)
    dt_fim = parse_data(data_conclusao)
    if dt_ini == datetime.max or dt_fim == datetime.max:
        return None
    diff_minutos = int((dt_fim - dt_ini).total_seconds() // 60)
    return max(0, diff_minutos)


def carregar_tarefas():
    if os.path.exists(ARQUIVO_DADOS):
        with open(ARQUIVO_DADOS, "r", encoding="utf-8") as f:
            return json.load(f)
    return []


def salvar_tarefas(tarefas):
    with open(ARQUIVO_DADOS, "w", encoding="utf-8") as f:
        json.dump(tarefas, f, ensure_ascii=False, indent=4)


def ordenar_tarefas(tarefas):
    return sorted(
        tarefas,
        key=lambda x: (
            x["concluido"],
            x.get("prioridade", 3),
            parse_data(x.get("data_insercao", "")),
            x.get("id", 0),
        ),
    )


# Inicialização do estado
if "tarefas" not in st.session_state:
    st.session_state.tarefas = ordenar_tarefas(carregar_tarefas())

# --- CABEÇALHO E SELETOR DE MÊS ---
col_titulo, col_filtro = st.columns([3, 1])

with col_titulo:
    st.title("✅ Minhas Tarefas Diárias")

with col_filtro:
    meses_encontrados = {
        extrair_mes_ano(t.get("data_insercao", "")) for t in st.session_state.tarefas
    }
    meses_encontrados.discard("Sem data")
    meses_encontrados.add(mes_atual_br())

    meses_ordenados = sorted(
        list(meses_encontrados),
        key=lambda m: datetime.strptime(m, "%m/%Y"),
        reverse=True,
    )
    opcoes_meses = ["Todos os meses"] + meses_ordenados
    mes_selecionado = st.selectbox("📅 Filtrar por Mês", options=opcoes_meses)

# Filtra as tarefas de acordo com o mês selecionado
if mes_selecionado == "Todos os meses":
    tarefas_filtradas = st.session_state.tarefas
else:
    tarefas_filtradas = [
        t
        for t in st.session_state.tarefas
        if extrair_mes_ano(t.get("data_insercao", "")) == mes_selecionado
    ]

# --- CÁLCULOS DO PAINEL SUPERIOR (RESPEITANDO O FILTRO) ---
total_tarefas = len(tarefas_filtradas)
concluidas = sum(1 for t in tarefas_filtradas if t["concluido"])
pendentes = total_tarefas - concluidas

tempos_solucao = []
for t in tarefas_filtradas:
    if t["concluido"]:
        minutos = calcular_tempo_solucao_minutos(
            t.get("data_insercao", ""), t.get("data_conclusao", "")
        )
        if minutos is not None:
            tempos_solucao.append(minutos)

media_solucao = (
    round(sum(tempos_solucao) / len(tempos_solucao), 1) if tempos_solucao else None
)

# --- PAINEL SUPERIOR: RESUMO, GRÁFICO E MÉDIA ---
col_metricas, col_grafico, col_media = st.columns([1.2, 1.3, 1.0])

with col_metricas:
    st.subheader(f"📊 Resumo ({mes_selecionado})")
    m1, m2 = st.columns(2)
    m1.metric("⏳ Pendentes", pendentes)
    m2.metric("✅ Concluídas", concluidas)
    if total_tarefas > 0:
        progresso = concluidas / total_tarefas
        st.progress(progresso, text=f"Progresso: {int(progresso * 100)}%")

with col_grafico:
    st.subheader("📈 Pendentes x Concluídas")
    df_grafico = pd.DataFrame(
        {
            "Status": ["Pendentes", "Concluídas"],
            "Quantidade": [pendentes, concluidas],
        }
    )

    grafico = (
        alt.Chart(df_grafico)
        .mark_bar(size=45, cornerRadiusTopLeft=5, cornerRadiusTopRight=5)
        .encode(
            x=alt.X("Status:N", title=None, axis=alt.Axis(labelAngle=0)),
            y=alt.Y("Quantidade:Q", title=None, axis=alt.Axis(tickMinStep=1)),
            color=alt.Color(
                "Status:N",
                scale=alt.Scale(
                    domain=["Pendentes", "Concluídas"],
                    range=["#FFA726", "#2E7D32"],
                ),
                legend=None,
            ),
            tooltip=["Status", "Quantidade"],
        )
        .properties(width=280, height=145)
    )

    st.altair_chart(grafico, use_container_width=False)

with col_media:
    st.subheader("⏱️ Tempo Médio")
    if media_solucao is not None:
        st.metric("Média de solução", f"{media_solucao} min")
    else:
        st.metric("Média de solução", "-")

st.divider()

# --- FORMULÁRIO DE NOVA TAREFA ---
with st.form("nova_tarefa", clear_on_submit=True):
    c_desc, c_prio, c_btn = st.columns([4, 1.2, 1])
    descricao = c_desc.text_input(
        "Nova tarefa", placeholder="Digite o que precisa ser feito..."
    )
    prioridade = c_prio.selectbox(
        "Prioridade",
        options=[1, 2, 3],
        format_func=lambda x: f"{x} - {'Alta' if x == 1 else 'Média' if x == 2 else 'Baixa'}",
    )
    c_btn.markdown("<br>", unsafe_allow_html=True)
    enviar = c_btn.form_submit_button("➕ Adicionar", use_container_width=True)

    if enviar and descricao.strip():
        nova = {
            "id": int(datetime.now().timestamp() * 1000),
            "concluido": False,
            "data_insercao": agora_br(),
            "descricao": descricao.strip(),
            "prioridade": prioridade,
            "data_conclusao": "",
        }
        st.session_state.tarefas.append(nova)
        st.session_state.tarefas = ordenar_tarefas(st.session_state.tarefas)
        salvar_tarefas(st.session_state.tarefas)
        st.rerun()

st.divider()

# --- CABEÇALHO DA TABELA (7 COLUNAS) ---
c1, c2, c3, c4, c5, c6, c7 = st.columns([0.55, 1.4, 3.4, 1.0, 1.4, 1.25, 0.55])
c1.markdown("**Check**")
c2.markdown("**Inserção**")
c3.markdown("**Descrição**")
c4.markdown("**Prioridade**")
c5.markdown("**Conclusão**")
c6.markdown("**Tempo de solução**")
c7.markdown("**Excluir**")
st.markdown("---")

# --- LISTAGEM DAS TAREFAS ---
if not tarefas_filtradas:
    st.info(f"Nenhuma tarefa encontrada para '{mes_selecionado}'.")
else:
    for tarefa in tarefas_filtradas:
        col1, col2, col3, col4, col5, col6, col7 = st.columns(
            [0.55, 1.4, 3.4, 1.0, 1.4, 1.25, 0.55]
        )

        with col1:
            checked = st.checkbox(
                "Concluir",
                value=tarefa["concluido"],
                key=f"chk_{tarefa['id']}",
                label_visibility="collapsed",
            )

            if checked != tarefa["concluido"]:
                for item in st.session_state.tarefas:
                    if item["id"] == tarefa["id"]:
                        item["concluido"] = checked
                        item["data_conclusao"] = agora_br() if checked else ""
                        break

                st.session_state.tarefas = ordenar_tarefas(st.session_state.tarefas)
                salvar_tarefas(st.session_state.tarefas)
                st.rerun()

        with col2:
            st.write(tarefa.get("data_insercao", ""))

        with col3:
            if tarefa["concluido"]:
                st.markdown(f"~~{tarefa['descricao']}~~")
            else:
                st.write(tarefa["descricao"])

        with col4:
            prio = tarefa.get("prioridade", 3)
            badge = "🔴 1" if prio == 1 else "🟡 2" if prio == 2 else "🟢 3"
            st.write(badge)

        with col5:
            st.write(tarefa.get("data_conclusao", "") or "-")

        with col6:
            if tarefa["concluido"]:
                tempo_min = calcular_tempo_solucao_minutos(
                    tarefa.get("data_insercao", ""), tarefa.get("data_conclusao", "")
                )
                st.write(f"{tempo_min} min" if tempo_min is not None else "-")
            else:
                st.write("-")

        with col7:
            if st.button("🗑️", key=f"del_{tarefa['id']}", help="Apagar tarefa"):
                st.session_state.tarefas = [
                    t for t in st.session_state.tarefas if t["id"] != tarefa["id"]
                ]
                salvar_tarefas(st.session_state.tarefas)
                st.rerun()
