import json, sys
from jsonschema import validate, ValidationError

schema = json.load(open("schema/storyboard.schema.json", encoding="utf-8"))
board = json.load(open("storyboard.json", encoding="utf-8"))
try:
    validate(board, schema)
except ValidationError as e:
    sys.exit(f"Invalid storyboard: {e.message}")
total = sum(s["duration"] for s in board["shots"])
print(f"OK: {len(board['shots'])} shots, {total} seconds")
if not 60 <= total <= 90:
    print("WARNING: film must be 60-90 seconds")