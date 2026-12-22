import os
import sys
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from reader import find_risks

def bucket(public=False, encrypted=True, who="admin", what="read"):
    return {"b": {"public": public, "encrypted": encrypted,
                  "access": [{"principal": who, "action": what}]}}

CASES = [
    (bucket(), bucket(), 0, 0),
    (bucket(), bucket(public=True), 1, 0),
    (bucket(public=True), bucket(), 0, 1),
    (bucket(), bucket(encrypted=False), 1, 0),
    (bucket(encrypted=False), bucket(), 0, 1),
    (bucket(), {"b": {"public": False}}, 1, 0),
    (bucket(), bucket(who="*"), 1, 0),
    (bucket(), bucket(what="*"), 1, 0),
    (bucket(), bucket(who="teacher"), 0, 0),
    (bucket(public=True), bucket(public=True), 0, 0),
    (bucket(), bucket(public=True, encrypted=False, who="*"), 3, 0),
    ({}, bucket(public=True), 1, 0),
    (bucket(public=True), {}, 0, 1),
]

@pytest.mark.parametrize("before, after, new_count, fixed_count", CASES)
def test_changes(before, after, new_count, fixed_count):
    old, new = find_risks(before), find_risks(after)
    assert len(new.keys() - old.keys()) == new_count
    assert len(old.keys() - new.keys()) == fixed_count