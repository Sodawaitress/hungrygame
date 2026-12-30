"""Are the contracts sound? pip install jsonschema openapi-spec-validator pyyaml"""

import json
import pathlib

import yaml
from jsonschema import Draft202012Validator as V
from openapi_spec_validator import validate

H = pathlib.Path(__file__).parent
T = json.loads((H / "tasks.json").read_text())
validate(yaml.safe_load((H / "openapi.yaml").read_text()))
for n, t in T.items():
    V.check_schema(t["input"])
    V.check_schema(t["output"])
    assert t["who"] in ("open", "claude") and t["rules"] and t["otherwise"], n
    assert (t["who"] == "claude") == (t["where"] == "schedule"), n

    def closed(s):  # strict mode of the model hosts: every field required, nothing extra
        if isinstance(s, dict):
            if s.get("type") == "object" and "properties" in s:
                assert s["additionalProperties"] is False and set(s["required"]) == set(
                    s["properties"]
                ), n
            for v in s.values():
                closed(v)
        elif isinstance(s, list):
            [closed(v) for v in s]

    closed(t["output"])
ok = lambda n, x: V(T[n]["output"]).is_valid(x)
assert ok(
    "ideal.weekly",
    dict(want=[dict(say="Outdoors", because=["a", "b", "c"])], never=[], unsure=[], changed=[]),
) and not ok(
    "ideal.weekly", dict(want=[dict(say="Outdoors", because=[])], never=[], unsure=[], changed=[])
)
assert ok("job.occupation", dict(code=None)) and not ok(
    "job.occupation", dict(code="11-1011.00", sure=0.9)
)
print(len(T), "tasks and the API are sound")
