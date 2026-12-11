import pandas as pd
import numpy as np
from dash import Dash, dcc, html, Input, Output
import plotly.express as px
import plotly.graph_objects as go
import dash_bootstrap_components as dbc

# Load Cleaned Data
df = pd.read_csv('dashboard_data.csv')
df['Timestamp'] = pd.to_datetime(df['Timestamp'], errors='coerce')
df['Month'] = df['Timestamp'].dt.strftime('%Y-%m')

# Initialize App
app = Dash(__name__, external_stylesheets=[dbc.themes.FLATLY])
app.title = "Smart Logistics Dashboard"
server = app.server

# Sidebar Control Panel
controls = dbc.Card([
    html.H4("Filters Panel", className="card-title text-primary"),
    html.Hr(),
    html.Div([
        dbc.Label("Select Asset ID"),
        dcc.Dropdown(
            id='asset-filter',
            options=[{'label': 'All Assets', 'value': 'ALL'}] + [{'label': i, 'value': i} for i in sorted(df['Asset_ID'].unique())],
            value='ALL',
            clearable=False
        ),
    ], className="mb-3"),
    html.Div([
        dbc.Label("Select Shipment Status"),
        dcc.Dropdown(
            id='status-filter',
            options=[{'label': 'All Statuses', 'value': 'ALL'}] + [{'label': i, 'value': i} for i in sorted(df['Shipment_Status'].unique())],
            value='ALL',
            clearable=False
        ),
    ], className="mb-3"),
    html.Div([
        dbc.Label("Select Traffic Status"),
        dcc.Dropdown(
            id='traffic-filter',
            options=[{'label': 'All Conditions', 'value': 'ALL'}] + [{'label': i, 'value': i} for i in sorted(df['Traffic_Status'].unique())],
            value='ALL',
            clearable=False
        ),
    ], className="mb-3"),
], body=True, style={"backgroundColor": "#f8f9fa"})

# App Layout
app.layout = dbc.Container([
    dbc.Row([
        dbc.Col(html.H1("Smart Logistics Real-Time Analytics Dashboard", className="text-center text-light bg-primary p-3 rounded mb-4"), width=12)
    ]),
    
    dbc.Row([
        # Controls Column
        dbc.Col([controls], md=3),
        
        # Key KPIs & Visualization Column
        dbc.Col([
            dbc.Row([
                dbc.Col(dbc.Card([dbc.CardBody([html.H5("Total Shipments", className="card-subtitle text-muted"), html.H2(id="kpi-total", className="text-primary")])]), md=3),
                dbc.Col(dbc.Card([dbc.CardBody([html.H5("Delayed Count", className="card-subtitle text-muted"), html.H2(id="kpi-delays", className="text-danger")])]), md=3),
                dbc.Col(dbc.Card([dbc.CardBody([html.H5("Delay Rate", className="card-subtitle text-muted"), html.H2(id="kpi-rate", className="text-warning")])]), md=3),
                dbc.Col(dbc.Card([dbc.CardBody([html.H5("Avg Waiting Time", className="card-subtitle text-muted"), html.H2(id="kpi-wait", className="text-info")])]), md=3)
            ], className="mb-4"),
            
            dbc.Row([
                dbc.Col(dcc.Graph(id='delay-reasons-plot'), md=6),
                dbc.Col(dcc.Graph(id='asset-util-plot'), md=6)
            ], className="mb-4"),
            
            dbc.Row([
                dbc.Col(dcc.Graph(id='inventory-demand-plot'), md=12)
            ])
        ], md=9)
    ])
], fluid=True)

# Callbacks for Interactivity
@app.callback(
    [Output('kpi-total', 'children'),
     Output('kpi-delays', 'children'),
     Output('kpi-rate', 'children'),
     Output('kpi-wait', 'children'),
     Output('delay-reasons-plot', 'figure'),
     Output('asset-util-plot', 'figure'),
     Output('inventory-demand-plot', 'figure')],
    [Input('asset-filter', 'value'),
     Input('status-filter', 'value'),
     Input('traffic-filter', 'value')]
)
def update_dashboard(selected_asset, selected_status, selected_traffic):
    filtered_df = df.copy()
    
    if selected_asset != 'ALL':
        filtered_df = filtered_df[filtered_df['Asset_ID'] == selected_asset]
    if selected_status != 'ALL':
        filtered_df = filtered_df[filtered_df['Shipment_Status'] == selected_status]
    if selected_traffic != 'ALL':
        filtered_df = filtered_df[filtered_df['Traffic_Status'] == selected_traffic]
        
    # Calculate KPIs
    total_shipments = len(filtered_df)
    delayed_shipments = filtered_df['Logistics_Delay'].sum()
    delay_rate = f"{(delayed_shipments / total_shipments * 100):.1f}%" if total_shipments > 0 else "0.0%"
    avg_wait = f"{filtered_df['Waiting_Time'].mean():.1f} min" if total_shipments > 0 else "0.0 min"
    
    # Figures
    reason_df = filtered_df[filtered_df['Logistics_Delay_Reason'] != 'Unknown']
    fig_reasons = px.histogram(
        reason_df, 
        x='Logistics_Delay_Reason', 
        title='Delay Causes Analysis',
        color='Logistics_Delay_Reason', 
        template='plotly_white'
    )
    
    fig_util = px.box(
        filtered_df, 
        y='Asset_Utilization', 
        title='Asset Utilization Profile',
        template='plotly_white'
    )
    
    fig_scatter = px.scatter(
        filtered_df, 
        x='Inventory_Level', 
        y='Demand_Forecast', 
        color='Shipment_Status',
        size='Waiting_Time', 
        title='Inventory Level vs Demand Forecast',
        template='plotly_white'
    )
    
    return total_shipments, delayed_shipments, delay_rate, avg_wait, fig_reasons, fig_util, fig_scatter

if __name__ == '__main__':
    app.run_server(host='0.0.0.0', port=7860)
