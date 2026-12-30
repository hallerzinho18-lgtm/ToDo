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


def parse_data(data_str):
    if not data_str:
        return datetime.max
    # Tenta ler com hora; se houver tarefas antigas só com data, mantém compatibilidade
    for fmt in ("%d/%m/%Y %H:%M", "%d/%m/%Y"):
        try:
            return datetime.strptime(data_str, fmt)
        except ValueError:
            continue
    return datetime.max


def carregar_tarefas():
    if os.path.exists(ARQUIVO_DADOS):
        with open(ARQUIVO_DADOS, "r", encoding="utf-8") as f:
            return json.load(f)
    return []


def salvar_tarefas(tarefas):
    with open(ARQUIVO_DADOS, "w", encoding="utf-8") as f:
        json.dump(tarefas, f, ensure_ascii=False, indent=4)


def ordenar_tarefas(tarefas):
    # Ordena por:
    # 1. Status (False/Pendentes primeiro, True/Concluídas vão para o final)
    # 2. Data e hora de inserção (mais antiga para mais nova)
    # 3. Prioridade (1 = mais importante, 3 = menos importante)
    return sorted(
        tarefas,
        key=lambda x: (
            x["concluido"],
            parse_data(x.get("data_insercao", "")),
            x.get("prioridade", 3),
        ),
    )


# Inicialização do estado
if "tarefas" not in st.session_state:
    st.session_state.tarefas = ordenar_tarefas(carregar_tarefas())

st.title("✅ Minhas Tarefas Diárias")

# --- PAINEL SUPERIOR: GRÁFICO E RESUMO ---
total_tarefas = len(st.session_state.tarefas)
concluidas = sum(1 for t in st.session_state.tarefas if t["concluido"])
pendentes = total_tarefas - concluidas

col_metricas, col_grafico = st.columns([1, 2])

with col_metricas:
    st.subheader("📊 Resumo")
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
        .mark_bar(size=60, cornerRadiusTopLeft=6, cornerRadiusTopRight=6)
        .encode(
            x=alt.X("Status:N", title=None, axis=alt.Axis(labelAngle=0)),
            y=alt.Y("Quantidade:Q", title="Tarefas", axis=alt.Axis(tickMinStep=1)),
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
        .properties(height=220)
    )

    st.altair_chart(grafico, use_container_width=True)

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

# --- CABEÇALHO DA TABELA (6 COLUNAS) ---
c1, c2, c3, c4, c5, c6 = st.columns([0.6, 1.5, 4.0, 1.1, 1.5, 0.6])
c1.markdown("**Check**")
c2.markdown("**Inserção**")
c3.markdown("**Descrição**")
c4.markdown("**Prioridade**")
c5.markdown("**Conclusão**")
c6.markdown("**Excluir**")
st.markdown("---")

# --- LISTAGEM DAS TAREFAS ---
if not st.session_state.tarefas:
    st.info("Nenhuma tarefa cadastrada ainda.")
else:
    for idx, tarefa in enumerate(st.session_state.tarefas):
        col1, col2, col3, col4, col5, col6 = st.columns([0.6, 1.5, 4.0, 1.1, 1.5, 0.6])

        with col1:
            checked = st.checkbox(
                "Concluir",
                value=tarefa["concluido"],
                key=f"chk_{tarefa['id']}",
                label_visibility="collapsed",
            )

            # Se o usuário clicou para marcar ou desmarcar
            if checked != tarefa["concluido"]:
                st.session_state.tarefas[idx]["concluido"] = checked
                if checked:
                    st.session_state.tarefas[idx]["data_conclusao"] = agora_br()
                else:
                    st.session_state.tarefas[idx]["data_conclusao"] = ""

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
            if st.button("🗑️", key=f"del_{tarefa['id']}", help="Apagar tarefa"):
                st.session_state.tarefas.pop(idx)
                salvar_tarefas(st.session_state.tarefas)
                st.rerun()
