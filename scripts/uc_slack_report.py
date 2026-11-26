"""Which user constraints a run violates: use of the UC slack IMPDUCZ, by UC and period, from a Veda result file.

    python scripts/uc_slack_report.py <result folder with the .vd file>
"""
import sys
from pathlib import Path

import duckdb

vd = next(Path(sys.argv[1]).glob("*.vd"))
con = duckdb.connect()
con.execute("SET threads=1")
con.execute(f"""CREATE VIEW r AS SELECT * FROM read_csv('{vd}', skip=13, header=false, quote='"',
    columns={{'att':'VARCHAR','com':'VARCHAR','prc':'VARCHAR','per':'VARCHAR','reg':'VARCHAR','vin':'VARCHAR','ts':'VARCHAR','uc':'VARCHAR','v':'DOUBLE'}})""")
print(con.sql("""SELECT regexp_replace(com, '[-_]$', '') AS uc, CASE WHEN com LIKE '%-' THEN 'over UP' ELSE 'under LO' END AS side,
                 count(DISTINCT reg) AS regions, string_agg(DISTINCT per, ',' ORDER BY per) AS periods, round(sum(v), 1) AS slack
                 FROM r WHERE att = 'VAR_FOut' AND prc = 'IMPDUCZ' GROUP BY ALL HAVING sum(v) > 0.01 ORDER BY slack DESC LIMIT 30""").df().to_string(index=False))
print(con.sql("""SELECT round(sum(v)) AS penalty_npv FROM r WHERE att = 'Cost_NPV' AND prc = 'IMPDUCZ'""").df())
print(con.sql("""SELECT round(sum(v)) AS objective FROM r WHERE att = 'ObjZ'""").df())
