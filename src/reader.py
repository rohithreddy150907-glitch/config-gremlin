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

pair = sys.argv[1]
before = load_resources(f"samples/{pair}-before.json")
after = load_resources(f"samples/{pair}-after.json")

print("Changes:", len(find_changes(before, after)))

found = 0
for name, new in after.items():
    if check_public(name, before.get(name), new):
        found += 1

if found == 0:
    print("No public storage risk found")