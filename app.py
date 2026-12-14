import os

import dash
import dash_bootstrap_components as dbc
import dash_cytoscape as cyto
import psycopg
from dash import Dash, dcc, html
from dash.dependencies import Input, Output
from dotenv import load_dotenv
import pandas as pd
from sqlalchemy import create_engine

# Connect to our deployed Neon DB
load_dotenv()
NEON_DATABASE_URL_POOLED = os.environ['NEON_DATABASE_URL_POOLED']
NEON_DATABASE_URL_POOLED = NEON_DATABASE_URL_POOLED.replace('postgresql://', 'postgresql+psycopg://')
engine = create_engine(NEON_DATABASE_URL_POOLED, pool_pre_ping=True)

# Add a custom style sheet to control how the dashboard looks
external_stylesheets = [dbc.themes.SOLAR]

# Define the Dash app as a Python variable
app = Dash(__name__, external_stylesheets=external_stylesheets)
server = app.server

# load the full graph
edges = pd.read_sql_query(
    """
    SELECT sponsor AS source, cosponsor AS target, COUNT(*) AS count
    FROM cosponsors
    GROUP BY sponsor, cosponsor
    HAVING COUNT >= 1
    """,
    engine
)

nodes = pd.read_sql_query(
    "SELECT * FROM members", engine
)

elements = [
    {"data": edges.to_dict()},
    {"data": edges.to_dict()}
]

STYLES = {
    "party": [
        {"selector": 'node[party = "D"]', "style": {"background-color": "#2c7bb6"}},
        {"selector": 'node[party = "R"]', "style": {"background-color": "#d7191c"}},
    ],
    "ideology": [
        {"selector": "node[ideology]",
         "style": {"background-color": "mapData(ideology, -1, 1, #2c7bb6, #d7191c)"}},
    ],
}

# Populate the Dashboard's layout
app.layout = html.Div(
    [
        html.H1("Digital Hill"),
        dcc.Tabs(
            [
                dcc.Tab(
                    label="Explore the Cosponsor Network",
                    children=[
                        dcc.Dropdown(
                            id="color-by",
                            value="party",
                            clearable=False,
                            options=[
                                {"label": name.capitalize(), "value": name}
                                for name in [
                                    "party",
                                    "ideology"
                                ]
                            ],
                        ),
                        cyto.Cytoscape(
                            id="cytoscape-update-layout",
                            layout={"name": "grid"},
                            stylesheet=STYLES["party"],
                            style={"width": "100%", "height": "450px"},
                            elements=elements,
                        ),
                    ],
                )
            ]
        ),
    ]
)



if __name__=='__main__':
    app.run(host="0.0.0.0", port=8050, debug=True)
