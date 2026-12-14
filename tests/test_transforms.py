"""
Unit tests for your transformation functions.

Pandera checks the data; these check the code. They need fixtures, not
data files -- known input, known output.
"""

import sklearn.decomposition

import pytest
from extract_transform import parse_xml

import numpy as np
import sklearn

def test_xml():
    test_bill_info, test_cosponsor_info = parse_xml("data/sample/BILLSTATUS-119sres1000.xml")
    
    assert test_bill_info == {
            "type": "SRES",
            "number": "1000",
            "introducedDate": "2026-12-11",
            "sponsor": "S001150",
            "title": 'A resolution designating November 17, 2026, as "National Jackie the Bald Eagle Day"',
            "committee": None
        }
        
    assert test_cosponsor_info == [
            {
                "type": "SRES",
                "number": "1000",
                "sponsor": "S001150",
                "cosponsor": "P000145"
            }
        ]
    
def test_pca():
    try:
        X = np.load("data/sample/bio_embeddings.py")
        sklearn.decomposition.PCA(n_components=2).fit_transform(X)
    except Exception as e:
        print(f"An error occurred: {e}")