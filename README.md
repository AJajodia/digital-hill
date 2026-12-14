# Digital Hill - Understanding Congressional Cosponsorship

This project is a dashboard for understanding collaboration in Congress deployed using Render for hosting and Neon for database. The dashboard is built in Python with a reactive Dash frontend and a Gunicorn backend.

The dashboard shows a Congress network plot, as well as interactive tables describing both explicit and learned features of Congress data

**Live dashboard:** [https://digital-hill.onrender.com/](https://digital-hill.onrender.com/)

## Overview

The goal of this project is to make the cosponsorship relationships between members of Congress more easy to view. Specifically, a goal is to notice which disparities emerge from partisan polarization, as well as to learn about members who reach across the aisle more than expected. With a better understanding of the partisan divide, citizens and policy-makers alike can work to put politicians in Congress who represent their cooperative goals. After looking at this dashboard, visitors should have an understanding of the real cooperators in Congress, as well as if their elected officials are cooperative.

1) **Cosponsor Network:** a minimal visualization of Congresspeople with edges defined by 10 or more cosponsorships between members
2) **Collaboration Summary:** view the most prolfic members, both in raw numbers and number of reaches across the aisle (cosponsorships by the opposite party on their bills)
3) **Individual Lookup:** select individual members and see their most recent cosponsorships, as well as their most common cosponsors
4) **Latent Cooperation:** using biography embeddings and NOMINATE scores, see where groups form from learned features

### Data Sources

| Source | What it provides | Access | License |
|---|---|---|---|
| Voteview | NOMINATE Scores and Member info | Bulk Download | Supported by an NSF grant, public |
| Biographical Directory of the United States Congress | Congressional biographies | API | public |
| GovInfo | Bills info | Bulk download | public |

## How the pipeline works

Start with a members CSV sourced from VoteView and run `get_bills.py` gets bill XML files. Running `extract_transform.py` does the rest of the processing. Then load puts the tables up on Neon. The Dash app runs the service.

```bash
src/get_bills.py            pulls from GovInfo, writes to data/raw/bill_xml
src/extract_transform.py    processes members and bills, grabs and embeds bios 
src/load.py                 loads into the database
app.py                      the Dash app the deployment runs
```

## Database

A description of the database is located in the [docs](docs/README.md). Alternatively, you can view the interactive dbdiagram at the link below.

**Documentation:** [https://dbdiagram.io/d/6b2018aa33771ee63bce4898](https://dbdiagram.io/d/6b2018aa33771ee63bce4898)

## Running this yourself

### What you need

Credentials for the sources listed above. Copy `.env.example` to `.env` and fill in your own values:

``` bash
cp .env.example .env
```

### Running it

```bash
docker compose build
docker compose up
```

Say roughly how long a full run takes and what it writes. If there's a step that has to happen first — a database migration, an initial backfill — say so here.

### Running the tests

The validation checks run against `data/sample/`, so they work without credentials or a network:

``` bash
pytest
```

## Repository layout

``` bash
data/raw/          untouched source data, never edited
data/processed/    derived data, reproducible from raw
data/sample/       small committed sample the tests run against
src/               pipeline code
tests/             validation checks and unit tests
docs/              database documentation, notes
.env.example       every variable this project needs, with placeholder values
app.py             actual app service code
compose.yaml       docker compose file
Dockerfile         Dockerfile for this project
genai_statement    Generative AI Statement
```

**`data/raw/` is deliberately not committed** if your raw data is large or its license prohibits redistribution. If that's your situation, delete this sentence and say instead where the raw data actually lives and how someone would obtain it.

## Limitations

There are many limitations of this project, namely:

- The data doesn't update itself, so it's not recent
- The network visualization could be better organized
- I could have made better and more interactive plots
- There is no real statistical analysis or contribution I'm showing off
- Visualizations could take advantage of data better
- Network visualization can't show all connections or nodes
- It won't Docker compose correctly currently

## Use of generative AI

Located at [genai_statement.md](genai_statement.md).

## License

MIT License

Copyright (c) 2026 Anurag Jajodia

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.