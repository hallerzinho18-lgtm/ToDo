import streamlit as st
import json
import os
from datetime import datetime

ARQUIVO_DADOS = "tarefas.json"

# Configuração da página
st.set_page_config(page_title="Minhas Tarefas", page_icon="✅", layout="wide")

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
            datetime.strptime(x["data_insercao"], "%d/%m/%Y"),
            int(x["prioridade"])
        )
    )

# Inicializa estado
if "tarefas" not in st.session_state:
    st.session_state.tarefas = ordenar_tarefas(carregar_tarefas())

st.title("📋 Controle de Tarefas Diárias")

# Formulário para adicionar nova tarefa
with st.form("nova_tarefa_form", clear_on_submit=True):
    col_input1, col_input2, col_input3 = st.columns([4, 1, 1])
    with col_input1:
        descricao = st.text_input("Descrição da tarefa", placeholder="Ex: Revisar planilha...")
    with col_input2:
        prioridade = st.selectbox("Prioridade", options=[1, 2, 3], format_func=lambda x: f"{x} - {'Alta' if x==1 else 'Média' if x==2 else 'Baixa'}")
    with col_input3:
        st.write("")
        st.write("")
        adicionar = st.form_submit_button("➕ Adicionar", use_container_width=True)

    if adicionar and descricao.strip():
        nova = {
            "id": datetime.now().timestamp(),
            "concluido": False,
            "data_insercao": datetime.now().strftime("%d/%m/%Y"),
            "descricao": descricao.strip(),
            "prioridade": prioridade,
            "data_conclusao": "-"
        }
        st.session_state.tarefas.append(nova)
        st.session_state.tarefas = ordenar_tarefas(st.session_state.tarefas)
        salvar_tarefas(st.session_state.tarefas)
        st.rerun()

st.divider()

# Cabeçalho da Tabela (Agora com 6 colunas)
c1, c2, c3, c4, c5, c6 = st.columns([0.7, 1.3, 4.2, 1.2, 1.4, 0.7])
c1.markdown("**Check**")
c2.markdown("**Inserção**")
c3.markdown("**Descrição**")
c4.markdown("**Prioridade**")
c5.markdown("**Conclusão**")
c6.markdown("**Excluir**")
st.markdown("---")

# Listagem das tarefas
if not st.session_state.tarefas:
    st.info("Nenhuma tarefa cadastrada ainda.")
else:
    for idx, tarefa in enumerate(st.session_state.tarefas):
        col1, col2, col3, col4, col5, col6 = st.columns([0.7, 1.3, 4.2, 1.2, 1.4, 0.7])
        
        with col1:
            checked = st.checkbox(
                "Feito",
                value=tarefa["concluido"],
                key=f"chk_{tarefa['id']}",
                label_visibility="collapsed"
            )
            if checked != tarefa["concluido"]:
                st.session_state.tarefas[idx]["concluido"] = checked
                if checked:
                    st.session_state.tarefas[idx]["data_conclusao"] = datetime.now().strftime("%d/%m/%Y")
                else:
                    st.session_state.tarefas[idx]["data_conclusao"] = "-"
                
                st.session_state.tarefas = ordenar_tarefas(st.session_state.tarefas)
                salvar_tarefas(st.session_state.tarefas)
                st.rerun()

        with col2:
            st.write(tarefa["data_insercao"])

        with col3:
            if tarefa["concluido"]:
                st.markdown(f"~~{tarefa['descricao']}~~")
            else:
                st.write(tarefa["descricao"])

        with col4:
            cor = "🔴" if tarefa["prioridade"] == 1 else "🟡" if tarefa["prioridade"] == 2 else "🟢"
            st.write(f"{cor} {tarefa['prioridade']}")

        with col5:
            st.write(tarefa["data_conclusao"])

        with col6:
            if st.button("🗑️", key=f"del_{tarefa['id']}", help="Apagar tarefa"):
                st.session_state.tarefas.pop(idx)
                salvar_tarefas(st.session_state.tarefas)
                st.rerun()
