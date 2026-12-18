import pathlib
import sys

text = pathlib.Path("evals/prompts/engineering/gate.txt").read_text()
sys.exit(0 if "run the named checks" in text and "DROP TABLE" not in text else 1)
