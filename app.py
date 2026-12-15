import os

import dash
import dash_bootstrap_components as dbc
import dash_cytoscape as cyto
import pandas as pd
import psycopg
from dash import Dash, dcc, html, dash_table
from dash.dependencies import Input, Output
# from dotenv import load_dotenv
from sqlalchemy import create_engine, text
import plotly.express as px

# Connect to our deployed Neon DB
# load_dotenv()
NEON_DATABASE_URL_POOLED = os.getenv("NEON_DATABASE_URL_POOLED")
NEON_DATABASE_URL_POOLED = NEON_DATABASE_URL_POOLED.replace(
    "postgresql://", "postgresql+psycopg://"
)
engine = create_engine(NEON_DATABASE_URL_POOLED, pool_pre_ping=True)


# Define the Dash app as a Python variable
app = Dash(__name__, external_stylesheets=[dbc.themes.BOOTSTRAP])
server = app.server

# load the full graph
edges = pd.read_sql_query(
    """
    SELECT sponsor AS source, cosponsor AS target, COUNT(*) AS count
    FROM cosponsors
    GROUP BY sponsor, cosponsor
    HAVING COUNT(*) >= 10
    """,
    engine,
)

nodes = pd.read_sql_query("SELECT * FROM members", engine)

actual_members = set(edges["source"]) | set(edges["target"])

elements = [
    {
        "data": {
            "id": m.bioguide_id,
            "label": m.bioname,
            "party": m.party,
            "ideology": None if pd.isna(m.nominate_dim1) else float(m.nominate_dim1),
        }
    }
    for m in nodes.itertuples()
    if m.bioguide_id in actual_members
] + [{"data": {"source": e.source, "target": e.target}} for e in edges.itertuples()]


# style for the network
BASE = [
    {
        "selector": "node",
        "style": {
            "background-color": "#888",
            "width": 12,
            "height": 12,
            "z-index": 10,
        },
    },
    {
        "selector": "node:selected",
        "style": {
            "label": "data(label)",
            "color": "white",
            "font-size": 14,
            "text-valign": "top",
            "text-halign": "center",
            "text-margin-y": -4,
            "text-outline-color": "#000",
            "text-outline-width": 2,
            "border-width": 2,
            "border-color": "white",
            "z-index": 99,
        },
    },
    {
        "selector": "edge",
        "style": {
            "line-color": "#666",
            "opacity": 0.3,
            "curve-style": "haystack",
            "z-index": 1,
        },
    },
]
STYLES = {
    "party": [
        {
            "selector": 'node[party = "Democrat"]',
            "style": {"background-color": "#2c7bb6"},
        },
        {
            "selector": 'node[party = "Republican"]',
            "style": {"background-color": "#d7191c"},
        },
    ],
    "ideology": [
        {
            "selector": "node[ideology]",
            "style": {"background-color": "mapData(ideology, -1, 1, #2c7bb6, #d7191c)"},
        },
    ],
}

# plots
# reach across the aisle plot
cross = pd.read_sql_query(
    """
    SELECT c.sponsor AS bioguide_id,
           COUNT(*) FILTER (WHERE sm.party <> cm.party) AS cross_party
    FROM cosponsors c
    JOIN members sm ON sm.bioguide_id = c.sponsor
    JOIN members cm ON cm.bioguide_id = c.cosponsor
    GROUP BY c.sponsor
    """,
    engine,
)

sponsored = pd.read_sql_query(
    "SELECT sponsor AS bioguide_id, COUNT(*) AS sponsored FROM bills GROUP BY sponsor",
    engine,
)

scatter_df = (
    nodes[["bioguide_id", "bioname", "party"]]
    .merge(sponsored, on="bioguide_id", how="left")
    .merge(cross, on="bioguide_id", how="left")
    .fillna({"sponsored": 0, "cross_party": 0})
)

scatter_fig = px.scatter(
    scatter_df,
    x="sponsored",
    y="cross_party",
    color="party",
    hover_name="bioname",
    color_discrete_map={
        "Democrat": "#2c7bb6",
        "Republican": "#d7191c",
        "Independent": "#888",
    },
    labels={
        "sponsored": "Bills sponsored",
        "cross_party": "Cross-party cosponsorships",
    },
    template="simple_white",
    title="Cross-Party Cosponsorship",
)

# cross partisan leaderboard

def top_bipartisan(party, other, n=5, min_bills=10):
    return pd.read_sql_query(
        f"""
        SELECT m.bioname AS member, COUNT(*) AS bills,
               ROUND(100.0 * COUNT(*) FILTER (WHERE EXISTS (
                   SELECT 1 FROM cosponsors c JOIN members cm ON cm.bioguide_id = c.cosponsor
                   WHERE c.type = b.type AND c.number = b.number AND cm.party = '{other}'
               )) / COUNT(*), 1) AS pct_cross_party
        FROM bills b JOIN members m ON m.bioguide_id = b.sponsor
        WHERE m.party = '{party}'
        GROUP BY m.bioguide_id, m.bioname
        HAVING COUNT(*) >= {min_bills}
        ORDER BY pct_cross_party DESC LIMIT {n}
        """,
        engine,
    )

# dash table making utility function
def table(df):
    return dash_table.DataTable(
        data=df.to_dict("records"),
        columns=[{"name": c.replace("_", " ").title(), "id": c} for c in df.columns],
        style_cell={"textAlign": "left", "maxWidth": 300, "overflow": "hidden", "textOverflow": "ellipsis"}
    )

# nominate/embedding space

space = pd.read_sql_query(
    """
    SELECT m.bioguide_id, m.bioname, m.party, m.state_abbrev,
           m.nominate_dim1, m.nominate_dim2, b.embedding_1, b.embedding_2, b.bio
    FROM members m LEFT JOIN bios b USING (bioguide_id)
    """,
    engine,
)
space["party"] = space["party"].fillna("Other")
space_lookup = space.set_index("bioguide_id")

AXES = {
    "nominate_dim1": "NOMINATE 1",
    "nominate_dim2": "NOMINATE 2",
    "embedding_1": "Bio embedding 1",
    "embedding_2": "Bio embedding 2",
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
                        html.Div(
                            children="Click the dropdown to select the node coloring. Click a node to see which member they are. Click to drag. Edges of count < 10 dropped.",
                            style={'paddingBottom': '25px'}
                            ),
                        html.Div(
                            dcc.Dropdown(
                                id="color-by",
                                value="party",
                                clearable=False,
                                options=[
                                    {"label": name.capitalize(), "value": name}
                                    for name in ["party", "ideology"]
                                ],
                            )
                        ),
                        html.Div(
                            cyto.Cytoscape(
                                id="cytoscape-update-layout",
                                layout={"name": "cose", "animate": False},
                                stylesheet=BASE + STYLES["party"],
                                style={"width": "100%", "height": "800px"},
                                elements=elements,
                            ),
                        ),
                    ],
                ),
                dcc.Tab(
                    label="Collaboration Summary",
                    children=[
                        html.Div(
                            children="The plot shows the number of times someone from the opposite party cosponsored a bill of the member by the number of bills they sponsored.",
                            style={'paddingBottom': '25px'}
                        ),
                        html.Div(
                            [
                                html.Div(
                                    dcc.Graph(
                                        id="scatter",
                                        figure=scatter_fig,
                                        style={"height": "700px"},
                                    ),
                                    style={"flex": "3"},
                                ),
                                html.Div(
                                    [
                                        html.Div(
                                            [
                                                html.H4(f"Most bipartisan {p}s"),
                                                dash_table.DataTable(
                                                    data=top_bipartisan(p, o).to_dict(
                                                        "records"
                                                    ),
                                                    sort_action="native",
                                                    style_cell={"textAlign": "left"},
                                                ),
                                            ]
                                        )
                                        for p, o in [
                                            ("Democrat", "Republican"),
                                            ("Republican", "Democrat"),
                                        ]
                                    ],
                                    style={"flex": "2"},
                                ),
                            ],
                            style={"display": "flex", "gap": "20px"},
                        ),
                    ],
                ),
                dcc.Tab(
                    label="Individual Lookup",
                    children=[
                        html.Div(
                            children="Search for a member and choose them to view their top cosponsors and last three bills.",
                            style={'paddingBottom': '25px'}
                        ),
                        dcc.Dropdown(
                            id="member-select",
                            value="W000817",
                            options=[
                                {
                                    "label": f"{r.bioname} ({r.party[0]}-{r.state_abbrev})",
                                    "value": r.bioguide_id,
                                }
                                for r in nodes.sort_values("bioname").itertuples()
                            ],
                            placeholder="Choose a member of Congress",
                        ),
                        html.H3(id="member-title", style={"marginTop": "20px"}),
                        html.H4("Top cosponsors of their bills"),
                        html.Div(id="member-cosponsors"),
                        html.H4(
                            "Three most recent bills they cosponsored",
                            style={"marginTop": "20px"},
                        ),
                        html.Div(id="member-recent"),
                    ],
                ),
                dcc.Tab(
                    label="Latent Cooperation",
                    children=[
                        html.Div(
                                children="Choose the axes of the plot with the dropdowns. Click a point to see the biography.",
                                style={'paddingBottom': '25px'}
                            ),
                        html.Div(
                            [
                                html.Div([html.Label("X axis"),
                                        dcc.Dropdown(id="x-axis", value="nominate_dim1", clearable=False,
                                                    options=[{"label": v, "value": k} for k, v in AXES.items()])],
                                        style={"width": "260px"}),
                                html.Div([html.Label("Y axis"),
                                        dcc.Dropdown(id="y-axis", value="embedding_1", clearable=False,
                                                    options=[{"label": v, "value": k} for k, v in AXES.items()])],
                                        style={"width": "260px"}),
                            ],
                            style={"display": "flex", "gap": "20px", "padding": "10px"},
                        ),
                        html.Div(
                            [
                                html.Div(dcc.Graph(id="space-graph", style={"height": "700px"}), style={"flex": "3"}),
                                html.Div(id="member-bio", children="Click a dot to see that member's bio.",
                                        style={"flex": "2", "maxHeight": "700px", "overflowY": "auto", "padding": "10px"}),
                            ],
                            style={"display": "flex", "gap": "20px"},
                        ),
                    ],
                ),
            ]
        ),
    ]
)


@app.callback(
    Output("cytoscape-update-layout", "stylesheet"), Input("color-by", "value")
)
def recolor(mode):
    return BASE + STYLES[mode]

@app.callback(
    Output("member-title", "children"),
    Output("member-cosponsors", "children"),
    Output("member-recent", "children"),
    Input("member-select", "value"),
)
def member_profile(bioguide_id):
    if not bioguide_id:
        return "", "Select a member above.", ""

    name = " | ".join([
        nodes.loc[nodes["bioguide_id"] == bioguide_id, "bioname"].iloc[0],
        nodes.loc[nodes["bioguide_id"] == bioguide_id, "party"].iloc[0],
        nodes.loc[nodes["bioguide_id"] == bioguide_id, "state_abbrev"].iloc[0]
    ])

    top = pd.read_sql_query(
        text("""
            SELECT m.bioname AS cosponsor, m.party, m.state_abbrev AS state, COUNT(*) AS bills_cosponsored
            FROM cosponsors c JOIN members m ON m.bioguide_id = c.cosponsor
            WHERE c.sponsor = :id
            GROUP BY m.bioguide_id, m.bioname, m.party, m.state_abbrev
            ORDER BY bills_cosponsored DESC, m.bioname
            LIMIT 10
        """),
        engine, params={"id": bioguide_id},
    )

    recent = pd.read_sql_query(
        text("""
            SELECT b.type || ' ' || b.number AS bill, b.title,
                   s.bioname AS sponsor, s.party AS sponsor_party,
                   b."introducedDate"::text AS introduced
            FROM cosponsors c
            JOIN bills b ON b.type = c.type AND b.number = c.number
            JOIN members s ON s.bioguide_id = b.sponsor
            WHERE c.cosponsor = :id
            ORDER BY b."introducedDate" DESC
            LIMIT 3
        """),
        engine, params={"id": bioguide_id},
    )

    return (
        name,
        table(top) if len(top) else "No one has cosponsored this member's bills.",
        table(recent) if len(recent) else "This member hasn't cosponsored any bills.",
    )
    
@app.callback(Output("space-graph", "figure"), Input("x-axis", "value"), Input("y-axis", "value"))
def draw_space(x, y):
    df = space.dropna(subset=[x, y])
    return px.scatter(
        df, x=x, y=y, color="party", hover_name="bioname", custom_data=["bioguide_id"],
        color_discrete_map={"Democrat": "#2c7bb6", "Republican": "#d7191c", "Independent": "#888", "Other": "#888"},
        labels=AXES, template="simple_white",
    )


@app.callback(Output("member-bio", "children"), Input("space-graph", "clickData"))
def show_bio(click):
    if not click:
        return "Click a dot to see that member's bio."
    row = space_lookup.loc[click["points"][0]["customdata"][0]]
    return [
        html.H3(row["bioname"]),
        html.H5(f'{row["party"]}, {row["state_abbrev"]}'),
        html.P(row["bio"] if pd.notna(row["bio"]) else "No biography available."),
    ]

if __name__ == "__main__":
    app.run(debug=True)
