import streamlit as st
import pandas as pd
import plotly.express as px

# Configuração da página
st.set_page_config(page_title="Meu Dashboard Financeiro", layout="wide", page_icon="💸")
st.title("💸 Dashboard Financeiro Consolidado")

# --- BARRA LATERAL PARA UPLOAD ---
st.sidebar.header("📂 Carregar Dados")
st.sidebar.markdown("Faça o upload dos seus arquivos CSV aqui.")
inter_file = st.sidebar.file_uploader("Extrato Banco Inter", type=['csv'])
nu_files = st.sidebar.file_uploader("Extratos Nubank", type=['csv'], accept_multiple_files=True)

# --- PROCESSAMENTO DOS DADOS ---
@st.cache_data
def load_data(inter_file, nu_files):
    df_list = []
    
    # Processar Inter
    if inter_file is not None:
        df_inter = pd.read_csv(inter_file, sep=';', skiprows=5)
        df_inter['Valor'] = df_inter['Valor'].str.replace('.', '', regex=False).str.replace(',', '.', regex=False).astype(float)
        df_inter['Data'] = pd.to_datetime(df_inter['Data Lançamento'], format='%d/%m/%Y')
        df_inter['Descricao'] = df_inter['Histórico'].fillna('') + " - " + df_inter['Descrição'].fillna('')
        df_inter['Origem'] = 'Inter'
        df_list.append(df_inter[['Data', 'Valor', 'Descricao', 'Origem']])
        
    # Processar Nubank
    if nu_files:
        for f in nu_files:
            df_nu = pd.read_csv(f)
            df_nu['Data'] = pd.to_datetime(df_nu['Data'], format='%d/%m/%Y')
            df_nu['Descricao'] = df_nu['Descrição']
            df_nu['Origem'] = 'Nubank'
            df_list.append(df_nu[['Data', 'Valor', 'Descricao', 'Origem']])
            
    if not df_list:
        return pd.DataFrame()
        
    df = pd.concat(df_list, ignore_index=True)
    df = df.sort_values('Data')
    
    # Categorização Básica
    def categorize(d):
        d = str(d).lower()
        if 'pix' in d: return 'Pix/Transferência'
        if any(x in d for x in ['aplicação', 'b3', 'rendimento', 'nota de aluguel', 'provento']): return 'Investimentos'
        if 'transporte' in d: return 'Transporte'
        if 'igreja' in d: return 'Doações'
        if 'fatura' in d: return 'Cartão de Crédito'
        if 'cripto' in d: return 'Criptomoedas'
        return 'Outros'
        
    df['Categoria'] = df['Descricao'].apply(categorize)
    df['Mes_Ano'] = df['Data'].dt.to_period('M').astype(str)
    return df

# Carrega o dataframe
df = load_data(inter_file, nu_files)

# --- VISUALIZAÇÃO DO DASHBOARD ---
if df.empty:
    st.info("👈 Por favor, faça o upload dos arquivos na barra lateral para começar a análise.")
else:
    # Filtro de Data Global
    min_date = df['Data'].min().date()
    max_date = df['Data'].min().date()
    # Métricas Principais
    col1, col2, col3, col4 = st.columns(4)
    total_entradas = df[df['Valor'] > 0]['Valor'].sum()
    total_saidas = df[df['Valor'] < 0]['Valor'].sum()
    saldo_liquido = total_entradas + total_saidas
    
    col1.metric("Total Entradas", f"R$ {total_entradas:,.2f}")
    col2.metric("Total Saídas", f"R$ {total_saidas:,.2f}")
    col3.metric("Saldo Líquido", f"R$ {saldo_liquido:,.2f}")
    col4.metric("Total de Transações", len(df))

    st.divider()

    # Criação de Abas
    aba1, aba2, aba3 = st.tabs(["📊 Visão Geral", "🏷️ Gastos por Categoria", "📈 Rendimentos (FIIs/Ações)"])

    with aba1:
        st.subheader("Fluxo de Caixa Mensal")
        df['Tipo'] = df['Valor'].apply(lambda x: 'Entrada' if x > 0 else 'Saída')
        fluxo_mensal = df.groupby(['Mes_Ano', 'Tipo'])['Valor'].sum().abs().reset_index()
        fig_fluxo = px.bar(fluxo_mensal, x='Mes_Ano', y='Valor', color='Tipo', barmode='group',
                           color_discrete_map={'Entrada': '#2ecc71', 'Saída': '#e74c3c'})
        st.plotly_chart(fig_fluxo, use_container_width=True)

    with aba2:
        st.subheader("Distribuição de Saídas")
        df_saidas = df[df['Valor'] < 0].copy()
        df_saidas['Valor Absoluto'] = df_saidas['Valor'].abs()
        gastos_categoria = df_saidas.groupby('Categoria')['Valor Absoluto'].sum().reset_index()
        # fig_cat = px.pie(gastos_categoria, values='Valor Absoluto', names='Categoria', hole=0.4)
        fig_cat = px.bar(gastos_categoria,x='Categoria',y='Valor Absoluto')
        st.plotly_chart(fig_cat, use_container_width=True)

    with aba3:
        st.subheader("Evolução dos Rendimentos e Proventos")
        keywords = ['rendimento', 'provento', 'nota de aluguel']
        df_rendimentos = df[df['Descricao'].str.contains('|'.join(keywords), case=False, na=False)]
        
        if not df_rendimentos.empty:
            rend_mensal = df_rendimentos.groupby('Mes_Ano')['Valor'].sum().reset_index()
            fig_rend = px.line(rend_mensal, x='Mes_Ano', y='Valor', markers=True, 
                               title='Rendimentos Recebidos ao Longo do Tempo')
            st.plotly_chart(fig_rend, use_container_width=True)
            
            st.write("**Histórico de Recebimentos**")
            st.dataframe(df_rendimentos[['Data', 'Descricao', 'Valor', 'Origem']].sort_values('Data', ascending=False), use_container_width=True)
        else:
            st.warning("Nenhum rendimento encontrado nos arquivos carregados.")

    st.divider()
    st.subheader("Últimas Transações")
    st.dataframe(df[['Data', 'Valor', 'Categoria', 'Descricao', 'Origem']].sort_values('Data', ascending=False).head(20), use_container_width=True)