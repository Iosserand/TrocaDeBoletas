import pandas as pd
from datetime import datetime

def exportar_consolidado_csv(caminho_entrada, caminho_saida):
    try:
        # 1. Carregar dados
        df = pd.read_csv(caminho_entrada, sep=';', encoding='utf-8-sig', low_memory=False)
        
        # Mapeamento de colunas (A=0, D=3, I=8)
        col_produto = df.columns[0]
        col_uc_origem = df.columns[3]
        col_data_criacao = df.columns[8]

        # 2. Filtro de Data (01/04/2026 até hoje)
        df[col_data_criacao] = pd.to_datetime(df[col_data_criacao], dayfirst=True, errors='coerce')
        data_inicio = datetime(2026, 4, 1)
        data_hoje = datetime.now()
        
        df_periodo = df.loc[(df[col_data_criacao] >= data_inicio) & (df[col_data_criacao] <= data_hoje)].copy()
        
        # 3. Limpeza e Tratamento
        df_periodo = df_periodo.dropna(subset=[col_produto, col_uc_origem])
        # Converte serial para inteiro e depois string (remove o .0)
        df_periodo[col_uc_origem] = df_periodo[col_uc_origem].astype(float).astype(int).astype(str)

        # 4. Consolidação (Agrupamento)
        df_resumo = df_periodo.groupby(col_produto)[col_uc_origem].agg(
            Lista_de_Seriais=lambda x: "[" + ", ".join(list(x)) + "]",
            Total_Seriais='count'
        ).reset_index()

        # 5. Exportação
        df_resumo.to_csv(caminho_saida, index=False, sep=';', encoding='utf-8-sig')
        
        print(f"Sucesso! Relatório consolidado gerado em: {caminho_saida}")
        print(f"Total de produtos únicos: {len(df_resumo)}")

    except Exception as e:
        print(f"Ocorreu um erro: {e}")

# Para rodar no seu computador:
exportar_consolidado_csv('data.csv', 'resultado_consolidado.csv')