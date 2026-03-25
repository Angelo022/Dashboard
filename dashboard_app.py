import dash
from dash import dcc, html
from dash.dependencies import Input, Output
import plotly.express as px
import pandas as pd
from sqlalchemy import create_engine
import urllib.parse
from dash.exceptions import PreventUpdate
import os
from flask import send_file

# PostgreSQL connection details updated to use config.py values from projeto "vaiquené"
DB_SERVER = '******'
DB_NAME = 'gasola_test'
DB_USER = '*******'
DB_PASSWORD = '********'
DB_PORT = '0000'

app = dash.Dash(__name__, assets_external_path=None, assets_url_path='/assets')

# Encode password for URL
encoded_password = urllib.parse.quote_plus(DB_PASSWORD)

# Create SQLAlchemy engine with encoded password and port
engine = create_engine(f'postgresql+pg8000://{DB_USER}:{encoded_password}@{DB_SERVER}:{DB_PORT}/{DB_NAME}')

def load_data():
    try:
        query = 'SELECT * FROM gastos'
        gastos_df = pd.read_sql(query, con=engine)
        print("Colunas carregadas do banco:", gastos_df.columns.tolist())  # Debug: print colunas
        # Convert 'data' column to datetime if it exists
        if 'data' in gastos_df.columns:
            gastos_df['data'] = pd.to_datetime(gastos_df['data'])
        return gastos_df
    except Exception as e:
        print(f"Erro ao carregar dados do banco: {e}")
        return pd.DataFrame()  # Retorna DataFrame vazio em caso de erro

# Removido callback duplicado para evitar conflito de outputs

app.layout = html.Div(children=[
    html.Img(src='LOGO QUALITAT.png', style={'width': '200px', 'height': 'auto'}),  # Adicionando a logo

    html.H1(children='Dashboard de Controle de Combustível'),

    dcc.DatePickerRange(
        id='date-picker-range',
        display_format='YYYY-MM-DD'
    ),

    dcc.Interval(
        id='interval-component',
        interval=60*1000,  # Atualiza a cada 60 segundos
        n_intervals=0
    ),

    html.Div(children=[
        html.H2(children='Média de KM por Litro - Ônibus'),
        dcc.Graph(
            id='km-por-litro-onibus-graph',
        ),
    ]),

    html.Div(children=[
        html.H2(children='Média de KM por Litro - Micro-ônibus'),
        dcc.Graph(
            id='km-por-litro-micro-onibus-graph',
        ),
    ]),

    html.Div(children=[
        html.H2(children='Média de KM por Litro - Vans'),
        dcc.Graph(
            id='km-por-litro-vans-graph',
        ),
    ]),

    html.Div(children=[
        html.H2(children='Litros Abastecidos por Dia'),
        dcc.Graph(
            id='litros-dia-graph',
        ),
    ]),

    # Novos gráficos para motoristas por categoria
    html.Div(children=[
        html.H2(children='Média de KM por Litro - Motoristas de Vans'),
        dcc.Graph(
            id='km-por-litro-motoristas-vans-graph',
        ),
    ]),

    html.Div(children=[
        html.H2(children='Média de KM por Litro - Motoristas de Micro-ônibus'),
        dcc.Graph(
            id='km-por-litro-motoristas-micro-onibus-graph',
        ),
    ]),

    html.Div(children=[
        html.H2(children='Média de KM por Litro - Motoristas de Ônibus'),
        dcc.Graph(
            id='km-por-litro-motoristas-onibus-graph',
        ),
     ]),
])

# Novo callback para litros abastecidos por dia
@app.callback(
    Output('litros-dia-graph', 'figure'),
    [Input('date-picker-range', 'start_date'),
     Input('date-picker-range', 'end_date'),
     Input('interval-component', 'n_intervals')]
)
def update_litros_dia_graph(start_date, end_date, n_intervals):
    gastos_df = load_data()  # Carregar dados a cada atualização
    if not start_date or not end_date:
        fig = px.bar()
        fig.update_layout(title='Selecione um intervalo de datas válido.')
        return fig
    
    if 'data' not in gastos_df.columns:
        fig = px.bar()
        fig.update_layout(title='Coluna "data" não encontrada nos dados.')
        return fig
    
    filtered_df = gastos_df[(gastos_df['data'] >= start_date) & (gastos_df['data'] <= end_date)]
    if filtered_df.empty:
        fig = px.bar()
        fig.update_layout(title='Nenhum dado disponível para o intervalo selecionado.')
        return fig
    
    litros_por_dia = filtered_df.groupby('data').agg({'litros': 'sum'}).reset_index()
    return px.bar(litros_por_dia, x='data', y='litros', title='Litros Abastecidos por Dia')

@app.callback(
    Output('km-por-litro-onibus-graph', 'figure'),
    [Input('date-picker-range', 'start_date'),
     Input('date-picker-range', 'end_date'),
     Input('interval-component', 'n_intervals')]
)
def update_km_onibus_graph(start_date, end_date, n_intervals):
    gastos_df = load_data()  # Carregar dados a cada atualização
    if not start_date or not end_date:
        fig = px.bar()
        fig.update_layout(title='Selecione um intervalo de datas válido.')
        return fig

    if 'data' not in gastos_df.columns or 'media' not in gastos_df.columns:
        fig = px.bar()
        fig.update_layout(title='Coluna "data" ou "media" não encontrada nos dados.')
        return fig

    filtered_df = gastos_df[(gastos_df['data'] >= start_date) & (gastos_df['data'] <= end_date) & (gastos_df['tipo_de_frota'] == 'Ônibus')]
    if filtered_df.empty:
        fig = px.bar()
        fig.update_layout(title='Nenhum dado disponível para o intervalo selecionado.')
        return fig

    medias_df = filtered_df.groupby('numeroonibus')['media'].mean().reset_index()

    def formatar_valor(valor):
        if pd.isna(valor):
            return valor
        valor_formatado = min(valor, 99.99)
        return round(valor_formatado, 2)

    medias_df['MediaKM'] = medias_df['media'].apply(formatar_valor)
    fig = px.bar(medias_df, x='numeroonibus', y='MediaKM', title='Média de KM por Litro - Ônibus')
    return fig

@app.callback(
    Output('km-por-litro-micro-onibus-graph', 'figure'),
    [Input('date-picker-range', 'start_date'),
     Input('date-picker-range', 'end_date'),
     Input('interval-component', 'n_intervals')]
)
def update_km_micro_onibus_graph(start_date, end_date, n_intervals):
    gastos_df = load_data()  # Carregar dados a cada atualização
    if not start_date or not end_date:
        fig = px.bar()
        fig.update_layout(title='Selecione um intervalo de datas válido.')
        return fig

    if 'data' not in gastos_df.columns or 'media' not in gastos_df.columns:
        fig = px.bar()
        fig.update_layout(title='Coluna "data" ou "media" não encontrada nos dados.')
        return fig

    filtered_df = gastos_df[(gastos_df['data'] >= start_date) & (gastos_df['data'] <= end_date) & (gastos_df['tipo_de_frota'] == 'Micro-Ônibus')]
    if filtered_df.empty:
        fig = px.bar()
        fig.update_layout(title='Nenhum dado disponível para o intervalo selecionado.')
        return fig

    medias_df = filtered_df.groupby('numeroonibus')['media'].mean().reset_index()

    def formatar_valor(valor):
        if pd.isna(valor):
            return valor
        valor_formatado = min(valor, 99.99)
        return round(valor_formatado, 2)

    medias_df['MediaKM'] = medias_df['media'].apply(formatar_valor)
    fig = px.bar(medias_df, x='numeroonibus', y='MediaKM', title='Média de KM por Litro - Micro-ônibus')
    return fig

@app.callback(
    Output('km-por-litro-vans-graph', 'figure'),
    [Input('date-picker-range', 'start_date'),
     Input('date-picker-range', 'end_date'),
     Input('interval-component', 'n_intervals')]
)
def update_km_vans_graph(start_date, end_date, n_intervals):
    gastos_df = load_data()  # Carregar dados a cada atualização
    if not start_date or not end_date:
        fig = px.bar()
        fig.update_layout(title='Selecione um intervalo de datas válido.')
        return fig

    if 'data' not in gastos_df.columns or 'media' not in gastos_df.columns:
        fig = px.bar()
        fig.update_layout(title='Coluna "data" ou "media" não encontrada nos dados.')
        return fig

    filtered_df = gastos_df[(gastos_df['data'] >= start_date) & (gastos_df['data'] <= end_date) & (gastos_df['tipo_de_frota'] == 'Van')]
    if filtered_df.empty:
        fig = px.bar()
        fig.update_layout(title='Nenhum dado disponível para o intervalo selecionado.')
        return fig

    medias_df = filtered_df.groupby('numeroonibus')['media'].mean().reset_index()

    def formatar_valor(valor):
        if pd.isna(valor):
            return valor
        valor_formatado = min(valor, 99.99)
        return round(valor_formatado, 2)

    medias_df['MediaKM'] = medias_df['media'].apply(formatar_valor)
    fig = px.bar(medias_df, x='numeroonibus', y='MediaKM', title='Média de KM por Litro - Vans')
    return fig

# Novo callback para média de KM por litro para motoristas de Vans
@app.callback(
    Output('km-por-litro-motoristas-vans-graph', 'figure'),
    [Input('date-picker-range', 'start_date'),
     Input('date-picker-range', 'end_date'),
     Input('interval-component', 'n_intervals')]
)
def update_km_motoristas_vans_graph(start_date, end_date, n_intervals):
    gastos_df = load_data()
    if not start_date or not end_date:
        fig = px.bar()
        fig.update_layout(title='Selecione um intervalo de datas válido.')
        return fig

    if 'data' not in gastos_df.columns or 'media' not in gastos_df.columns:
        fig = px.bar()
        fig.update_layout(title='Coluna "data" ou "media" não encontrada nos dados.')
        return fig

    filtered_df = gastos_df[(gastos_df['data'] >= start_date) & (gastos_df['data'] <= end_date) & (gastos_df['tipo_de_frota'] == 'Van')]
    if filtered_df.empty:
        fig = px.bar()
        fig.update_layout(title='Nenhum dado disponível para o intervalo selecionado.')
        return fig

    medias_df = filtered_df.groupby('motorista')['media'].mean().reset_index()
    # Função para formatar valores com no máximo 2 dígitos antes e 2 depois da vírgula
    def formatar_valor(valor):
        if pd.isna(valor):
            return valor
        valor_formatado = min(valor, 99.99)
        return round(valor_formatado, 2)

    medias_df['MediaKM'] = medias_df['media'].apply(formatar_valor)
    fig = px.bar(medias_df, x='motorista', y='MediaKM', title='Média de KM por Litro - Motoristas de Vans')
    return fig

# Novo callback para média de KM por litro para motoristas de Micro-ônibus
@app.callback(
    Output('km-por-litro-motoristas-micro-onibus-graph', 'figure'),
    [Input('date-picker-range', 'start_date'),
     Input('date-picker-range', 'end_date'),
     Input('interval-component', 'n_intervals')]
)
def update_km_motoristas_micro_onibus_graph(start_date, end_date, n_intervals):
    gastos_df = load_data()
    if not start_date or not end_date:
        fig = px.bar()
        fig.update_layout(title='Selecione um intervalo de datas válido.')
        return fig

    if 'data' not in gastos_df.columns:
        fig = px.bar()
        fig.update_layout(title='Coluna "data" não encontrada nos dados.')
        return fig

    filtered_df = gastos_df[(gastos_df['data'] >= start_date) & (gastos_df['data'] <= end_date) & (gastos_df['tipo_de_frota'] == 'Micro-Ônibus')]
    if filtered_df.empty:
        fig = px.bar()
        fig.update_layout(title='Nenhum dado disponível para o intervalo selecionado.')
        return fig

    motoristas = filtered_df['motorista'].unique()
    medias = []
    for motorista in motoristas:
        motorista_df = filtered_df[filtered_df['motorista'] == motorista].sort_values('data')
        # if len(motorista_df) < 2:
        #     continue

    # Atualização para usar a coluna "media" do banco de dados
    medias_df = filtered_df.groupby('motorista')['media'].mean().reset_index()

    def formatar_valor(valor):
        if pd.isna(valor):
            return valor
        valor_formatado = min(valor, 99.99)
        return round(valor_formatado, 2)

    medias_df['MediaKM'] = medias_df['media'].apply(formatar_valor)
    fig = px.bar(medias_df, x='motorista', y='MediaKM', title='Média de KM por Litro - Motoristas de Micro-ônibus')
    return fig

# Novo callback para média de KM por litro para motoristas de Ônibus
@app.callback(
    Output('km-por-litro-motoristas-onibus-graph', 'figure'),
    [Input('date-picker-range', 'start_date'),
     Input('date-picker-range', 'end_date'),
     Input('interval-component', 'n_intervals')]
)
def update_km_motoristas_onibus_graph(start_date, end_date, n_intervals):
    gastos_df = load_data()
    if not start_date or not end_date:
        fig = px.bar()
        fig.update_layout(title='Selecione um intervalo de datas válido.')
        return fig

    if 'data' not in gastos_df.columns or 'media' not in gastos_df.columns:
        fig = px.bar()
        fig.update_layout(title='Coluna "data" ou "media" não encontrada nos dados.')
        return fig

    filtered_df = gastos_df[(gastos_df['data'] >= start_date) & (gastos_df['data'] <= end_date) & (gastos_df['tipo_de_frota'] == 'Ônibus')]
    if filtered_df.empty:
        fig = px.bar()
        fig.update_layout(title='Nenhum dado disponível para o intervalo selecionado.')
        return fig

    medias_df = filtered_df.groupby('motorista')['media'].mean().reset_index()
    # Função para formatar valores com no máximo 2 dígitos antes e 2 depois da vírgula
    def formatar_valor(valor):
        if pd.isna(valor):
            return valor
        valor_formatado = min(valor, 99.99)
        return round(valor_formatado, 2)

    medias_df['MediaKM'] = medias_df['media'].apply(formatar_valor)
    fig = px.bar(medias_df, x='motorista', y='MediaKM', title='Média de KM por Litro - Motoristas de Ônibus')
    return fig



if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0')
