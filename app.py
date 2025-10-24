import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from io import BytesIO

st.set_page_config(page_title="Dashboard de Estoque", layout="wide")

st.title("📦 Dashboard de Estoque")

# Upload do arquivo
uploaded_file = st.file_uploader("Envie seu arquivo CSV", type=["csv"])

def to_excel_bytes(df_dict):
    output = BytesIO()
    with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
        for name, df in df_dict.items():
            df.to_excel(writer, index=False, sheet_name=name[:31])
    output.seek(0)
    return output.getvalue()

def curva_abc(df, col='VALOR_TOTAL', thresholds=(70, 90)):
    df2 = df.copy().sort_values(by=col, ascending=False).reset_index(drop=True)
    total = df2[col].sum()
    df2['ACUMULADO_%'] = df2[col].cumsum() / total * 100
    def classifica(x):
        if x <= thresholds[0]: return 'A'
        elif x <= thresholds[1]: return 'B'
        else: return 'C'
    df2['CLASSE_ABC'] = df2['ACUMULADO_%'].apply(classifica)
    return df2

if uploaded_file:
    try:
        df = pd.read_csv(uploaded_file, sep=";", encoding="utf-8", on_bad_lines="skip")
        df.columns = df.columns.str.strip()
        df = df.rename(columns={
            "DESCRIÇÃO": "DESCRICAO",
            "VALOR UND": "VL_COMPRA",
            "VALOR TOTAL": "VALOR_TOTAL",
            "ESTOQUE ATUAL": "ESTOQUE_ATUAL"
        })

        df["VL_COMPRA"] = pd.to_numeric(df["VL_COMPRA"], errors="coerce").fillna(0.0)
        df["ESTOQUE_ATUAL"] = pd.to_numeric(df["ESTOQUE_ATUAL"], errors="coerce").fillna(0).astype(int)
        df["VALOR_TOTAL"] = pd.to_numeric(df["VALOR_TOTAL"], errors="coerce").fillna(0.0)

        # KPIs
        total_valor = df["VALOR_TOTAL"].sum()
        total_unidades = df["ESTOQUE_ATUAL"].sum()
        num_skus = df.shape[0]
        custo_medio = df["VL_COMPRA"].mean()

        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Valor total (R$)", f"R$ {total_valor:,.2f}")
        col2.metric("Unidades totais", f"{total_unidades:,}")
        col3.metric("SKUs", f"{num_skus}")
        col4.metric("Custo médio (R$)", f"R$ {custo_medio:,.2f}")

        st.markdown("---")

        # Top 10
        st.subheader("Top 10 produtos por valor")
        top10 = df.nlargest(10, "VALOR_TOTAL")[["DESCRICAO", "ESTOQUE_ATUAL", "VL_COMPRA", "VALOR_TOTAL"]]
        fig = px.bar(top10.sort_values("VALOR_TOTAL"), x="VALOR_TOTAL", y="DESCRICAO", orientation="h")
        st.plotly_chart(fig, use_container_width=True)
        st.dataframe(top10)

        st.markdown("---")

        # Curva ABC
        st.subheader("Curva ABC")
        df_abc = curva_abc(df)
        fig_abc = go.Figure()
        fig_abc.add_trace(go.Scatter(x=df_abc.index + 1, y=df_abc["ACUMULADO_%"], mode="lines+markers"))
        fig_abc.add_hline(y=70, line_dash="dash", line_color="green", annotation_text="Classe A")
        fig_abc.add_hline(y=90, line_dash="dash", line_color="orange", annotation_text="Classe B")
        fig_abc.update_layout(title="Curva ABC - Acumulado %", xaxis_title="Produtos", yaxis_title="Acumulado (%)")
        st.plotly_chart(fig_abc, use_container_width=True)
        st.dataframe(df_abc[["DESCRICAO", "VALOR_TOTAL", "ACUMULADO_%", "CLASSE_ABC"]])

        st.markdown("---")
        st.subheader("📋 Tabela completa")
        st.dataframe(df)

        # Exportação
        st.markdown("### 📤 Exportar para Excel")
        excel_bytes = to_excel_bytes({
            "Top10": top10,
            "Curva_ABC": df_abc,
            "Completo": df
        })
        st.download_button("Baixar Excel", data=excel_bytes, file_name="relatorio_estoque.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

    except Exception as e:
        st.error(f"Erro ao carregar o arquivo: {e}")
else:
    st.info("Envie um arquivo CSV para começar.")