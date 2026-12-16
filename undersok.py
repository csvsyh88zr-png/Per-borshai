from tilbakeblikk import run
from pathlib import Path
import json
result=run()
print("BACKTEST",json.dumps(result))
expected=json.loads(Path("strategitest.js").read_text().split("window.strategitest=")[1])
assert json.loads(json.dumps(result["resultater"]))==expected["resultater"]
