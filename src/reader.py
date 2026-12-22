import json
import sys

def load_resources(path):
    with open(path, encoding="utf-8") as f:
        config = json.load(f)
    return {r["name"]: r for r in config["resources"]}

def find_changes(before, after):
    changes = []
    for name in sorted(before.keys() | after.keys()):
        if name not in before:
            changes.append(("ADDED", name, None, None, after[name]))
        elif name not in after:
            changes.append(("REMOVED", name, None, before[name], None))
        else:
            old, new = before[name], after[name]
            for field in sorted(old.keys() | new.keys()):
                if old.get(field) != new.get(field):
                    changes.append(("CHANGED", name, field, old.get(field), new.get(field)))
    return changes

def check_public(name, old, new):
    was_public = old is not None and old.get("public") is True
    if new.get("public") is True and not was_public:
        print(f"[HIGH] {name} became public")
        print("  Why: anyone who can reach it may be able to see your files.")
        print('  Fix: set "public" to false.')
        return True
    return False

def check_encryption(name, old, new):
    was_unencrypted = old is not None and old.get("encrypted") is not True
    if new.get("encrypted") is not True and not was_unencrypted:
        print(f"[HIGH] {name} is not encrypted")
        print("  Why: if someone gets the stored data, they may be able to read it.")
        print('  Fix: set "encrypted" to true.')
        return True
    return False

def check_access(name, old, new):
    old_rules = old.get("access", []) if old is not None else []
    found = False
    for rule in new.get("access", []):
        broad = rule.get("principal") == "*" or rule.get("action") == "*"
        if broad and rule not in old_rules:
            who = "anyone" if rule.get("principal") == "*" else rule.get("principal")
            what = "do anything" if rule.get("action") == "*" else rule.get("action")
            print(f"[HIGH] {name} has overly broad access")
            print(f"  Why: the new rule allows {who} to {what}.")
            print("  Fix: name the exact user and the exact action.")
            found = True
    return found

pair = sys.argv[1]
before = load_resources(f"samples/{pair}-before.json")
after = load_resources(f"samples/{pair}-after.json")

print("Changes:", len(find_changes(before, after)))

found = 0
for name, new in after.items():
    old = before.get(name)
    for check in (check_public, check_encryption, check_access):
        if check(name, old, new):
            found += 1

if found == 0:
    print("No new risks found")