import json
import sys

def load_resources(path):
    with open(path, encoding="utf-8") as f:
        config = json.load(f)
    return {r["name"]: r for r in config["resources"]}

def find_risks(resources):
    risks = {}
    for name, r in resources.items():
        if r.get("public") is True:
            risks[(name, "is public")] = (
                "anyone who can reach it may be able to see your files.",
                'set "public" to false.')
        if r.get("encrypted") is not True:
            risks[(name, "is not encrypted")] = (
                "if someone gets the stored data, they may be able to read it.",
                'set "encrypted" to true.')
        for rule in r.get("access", []):
            who, what = rule.get("principal"), rule.get("action")
            if who == "*" or what == "*":
                who = "anyone" if who == "*" else who
                what = "do anything" if what == "*" else what
                risks[(name, f"lets {who} {what}")] = (
                    "this access rule is too broad.",
                    "name the exact user and the exact action.")
    return risks

def main():
    pair = sys.argv[1]
    old = find_risks(load_resources(f"samples/{pair}-before.json"))
    new = find_risks(load_resources(f"samples/{pair}-after.json"))
    groups = [
        ("NEW", new.keys() - old.keys()),
        ("FIXED", old.keys() - new.keys()),
        ("ALREADY THERE", old.keys() & new.keys()),
    ]
    for label, keys in groups:
        for name, problem in sorted(keys):
            if label == "FIXED":
                print(f"[FIXED] {name} no longer has the problem: {problem}")
            else:
                why, fix = new[(name, problem)]
                print(f"[{label}] [HIGH] {name} {problem}")
                print(f"  Why: {why}")
                print(f"  Fix: {fix}")
    if not old and not new:
        print("No risks found")

if __name__ == "__main__":
    main()