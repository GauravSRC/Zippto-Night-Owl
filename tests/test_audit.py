import json

import pandas as pd
import pytest

from zippto_night_owl.audit import RATE_KEYS, read_costs


def test_hourly_coverage(tmp_path):
    (tmp_path / "cost_sheet.json").write_text(json.dumps(dict.fromkeys(RATE_KEYS, 0.5)))
    rates = pd.DataFrame({"hour": list(map(str, range(24))), "rider_cost_per_order": "34.0"})
    assert len(read_costs(tmp_path, rates)) == 3
    rates.loc[0, "hour"] = "1"
    with pytest.raises(ValueError, match="exactly once"):
        read_costs(tmp_path, rates)
