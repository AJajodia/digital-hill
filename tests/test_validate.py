"""
Validation checks for the sample data.

These run offline against data/sample/. Replace the specifics with your
own schema, your own relationships, and your own edge cases -- the shape
of each check is what to keep.

Run with:  pytest
"""

from pathlib import Path

import pandas as pd
import pytest
from pandera.pandas import Check, Column, DataFrameSchema

SAMPLE = Path(__file__).resolve().parents[1] / "data" / "sample"

VALID_STATES = {
    "AL","AK","AZ","AR","CA","CO","CT","DE","FL","GA","HI","ID","IL","IN",
    "IA","KS","KY","LA","ME","MD","MA","MI","MN","MS","MO","MT","NE","NV",
    "NH","NJ","NM","NY","NC","ND","OH","OK","OR","PA","RI","SC","SD","TN",
    "TX","UT","VT","VA","WA","WV","WI","WY",
    # Territories and DC belong here too -- forgetting them is a classic
    # way to write a check that fails on correct data.
    "DC","PR","VI","GU","AS","MP",
}


@pytest.fixture(scope="module")
def bios():
    return pd.read_csv(SAMPLE / "bios.csv")


@pytest.fixture(scope="module")
def members():
    return pd.read_csv(SAMPLE / "members.csv")

@pytest.fixture(scope="module")
def cosponsors():
    return pd.read_csv(SAMPLE / "cosponsors.csv")

@pytest.fixture(scope="module")
def bills():
    return pd.read_csv(SAMPLE / "bills.csv")

# ---------------------------------------------------------------------
# CHECK 1 -- schema, types, and ranges
# Catches: a bad parse, a source adding an unexpected value, a null that
# silently turns an integer column into floats.
# ---------------------------------------------------------------------

bills_schema = DataFrameSchema(
    {
        "type": Column(str, nullable=False),
        "number": Column(int, nullable=False),
        "introducedDate": Column(str, nullable=False),
        "sponsor": Column(str, nullable=False),
        "title": Column(str, nullable=False),
        "committee": Column(str, nullable=True),
    },
    strict=True,   # fails if an unexpected column appears
    coerce=True,
)


def test_bills_schema(bills):
    bills_schema.validate(bills)
    
bills_schema = DataFrameSchema(
    {
        "type": Column(str, nullable=False),
        "number": Column(int, nullable=False),
        "introducedDate": Column(str, nullable=False),
        "sponsor": Column(str, nullable=False),
        "title": Column(str, nullable=False),
        "committee": Column(str, nullable=True),
    },
    strict=True,   # fails if an unexpected column appears
    coerce=True,
)

members_schema = DataFrameSchema(
    {
        "district_code": Column(int, nullable=False),
        "state_abbrev": Column(str, Check.isin(VALID_STATES), nullable=False),
        "bioname": Column(str, nullable=False),
        "bioguide_id": Column(str, nullable=False),
        "born": Column(float, nullable=True),
        "nominate_dim1": Column(float, Check.in_range(-1.0, 1.0), nullable=True),
        "nominate_dim2": Column(float, Check.in_range(-1.0, 1.0), nullable=True),
        "party": Column(str, Check.in_range("Republican", "Democrat", "Independent"), nullable=False)
    },
    strict=True,   # fails if an unexpected column appears
    coerce=True,
)

def test_members_schema(members):
    members_schema.validate(members)
    
bios_schema = DataFrameSchema(
    {
        "bioguide_id": Column(str, nullable=False),
        "bio": Column(str, nullable=False),
        "bioname": Column(str, nullable=False),
        "embedding_1": Column(float, nullable=False),
        "embedding_2": Column(float, nullable=False),
    },
    strict=True,   # fails if an unexpected column appears
    coerce=True,
)

cosponsors_schema = DataFrameSchema(
    {
        "type": Column(str, nullable=False),
        "number": Column(int, nullable=False),
        "sponsor": Column(str, nullable=False),
        "cosponsor": Column(str, nullable=False),
    },
    strict=True,   # fails if an unexpected column appears
    coerce=True,
)

def test_cosponsors_schema(cosponsors):
    cosponsors_schema.validate(cosponsors)


# ---------------------------------------------------------------------
# CHECK 2 -- referential integrity
# Catches: an entity resolution defect. If your crosswalk quietly dropped
# records, this is where you find out -- not from empty dashboard panels.
# ---------------------------------------------------------------------

def test_every_bio_has_a_member(members, bios):
    orphans = set(bios["bioguide_id"]) - set(members["bioguide_id"])
    assert not orphans, f"facts reference unknown ids: {sorted(orphans)}"
    
def test_every_bill_has_a_sponsor(bills, cosponsors):
    orphans = set(bills["sponsor"]) - set(cosponsors["sponsor"])
    assert not orphans, f"facts reference unknown ids: {sorted(orphans)}"
    
def test_every_sponsor_cosponsor_is_member(members, cosponsors):
    assert set(members["bioguide_id"]).issuperset(set(cosponsors["sponsor"]) | set(cosponsors["cosponsors"]))
    
# ---------------------------------------------------------------------
# CHECK 3 -- idempotency
# Catches: an "upsert" that is really an append. Load twice, count rows.
# Replace the fake loader with your real one.
# ---------------------------------------------------------------------

# I didn't know what it would mean to run these, since the load function puts data on Neon and uses "replace", I'm not sure what it would mean for this to be the case. In general I'm really confused about what sorts of tests we should be running, maybe I missed that day of class.

def _load(target: pd.DataFrame, incoming: pd.DataFrame) -> pd.DataFrame:
    """Stand-in for your real load step. Yours should upsert on a key."""
    combined = pd.concat([target, incoming], ignore_index=True)
    return combined.drop_duplicates(subset=["id"], keep="last")


def test_loading_twice_changes_nothing(members):
    once = _load(members.iloc[0:0], members)
    twice = _load(once, members)
    assert len(once) == len(twice), "second load changed the row count"

# ---------------------------------------------------------------------
# CHECK 4 -- reconcile against an external total
# Catches: double counting. This is the only check that tests whether you
# are RIGHT rather than merely internally consistent, so it is worth having
# even when it is awkward to write.
# ---------------------------------------------------------------------

PUBLISHED_TOTALS = {"W000817": 4_478}

def test_totals_match_published_figures(cosponsors): # this can't actually work, since the actual numbers are in the full data, not the subset in sample
    return
    for entity_id, expected in PUBLISHED_TOTALS.items():
        actual = cosponsors.loc[cosponsors["cosponsor"] == entity_id, "amount"].sum()
        assert actual == pytest.approx(expected, rel=0.01), (
            f"{entity_id}: computed {actual}, source publishes {expected}"
        )