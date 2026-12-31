from app.catalog.selector import select_tables

def _cat(n=50):
    tables=[{"schema":"s","name":f"misc_{i}","columns":[{"name":"id"}]} for i in range(n)]
    tables.append({"schema":"collections","name":"accounts","columns":[{"name":"account_status"},{"name":"current_balance"}]})
    tables.append({"schema":"collections","name":"payments","columns":[{"name":"amount"},{"name":"channel"}]})
    return {"tables":tables}

def test_selector_caps_and_picks_relevant():
    out=select_tables("total current balance by account status", _cat(), max_tables=8)
    names=[t["name"] for t in out["tables"]]
    assert len(names)<=8 and "accounts" in names

def test_small_catalog_unchanged():
    cat=_cat(2); assert select_tables("anything", cat) is cat or len(select_tables("anything",cat)["tables"])==4
