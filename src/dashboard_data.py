"""Agrégats du dashboard, calculés avec Spark SQL sur Data/log2.csv (sans dédoublonnage)."""
from pathlib import Path
from pyspark.sql import SparkSession

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "dashboard"
TAILLE = 2500   # lignes par tranche (ordre du fichier, PAS une durée)

spark = SparkSession.builder.appName("CyberShield_Dashboard").master("local[*]").getOrCreate()
df = spark.read.csv(str(ROOT / "Data" / "log2.csv"), header=True, inferSchema=True)
df = df.toDF(*[c.strip().lower().replace(" ", "_") for c in df.columns])
df.selectExpr("*", "monotonically_increasing_id() AS pos").createOrReplaceTempView("brut")

spark.sql(f"""
  SELECT action, destination_port AS port,
         CAST(FLOOR((ROW_NUMBER() OVER (ORDER BY pos) - 1) / {TAILLE}) + 1 AS INT) AS tranche,
         CASE destination_port WHEN 445 THEN 'SMB' WHEN 5900 THEN 'VNC' WHEN 23 THEN 'Telnet'
              WHEN 3389 THEN 'RDP' WHEN 22 THEN 'SSH' WHEN 1433 THEN 'MSSQL' WHEN 6881 THEN 'BitTorrent'
              ELSE CASE WHEN destination_port < 1024 THEN 'Autre port connu'
                        WHEN destination_port < 49152 THEN 'Port enregistré'
                        ELSE 'Port dynamique' END END AS service
  FROM brut""").createOrReplaceTempView("logs")

requetes = {
    "tranches": "SELECT tranche, action, COUNT(*) AS total FROM logs GROUP BY tranche, action ORDER BY tranche, action",
    "ports": "SELECT port, service, COUNT(*) AS total FROM logs WHERE action <> 'allow' GROUP BY port, service ORDER BY total DESC, port LIMIT 10",
    "services": "SELECT service, action, COUNT(*) AS total FROM logs WHERE action <> 'allow' GROUP BY service, action",
}
OUT.mkdir(parents=True, exist_ok=True)
for nom, sql in requetes.items():
    spark.sql(sql).toPandas().to_csv(OUT / f"{nom}.csv", index=False)
spark.stop()
print("Résultats écrits dans", OUT)
