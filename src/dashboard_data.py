"""Agrégats du dashboard avec Spark SQL, à partir du Parquet nettoyé."""
from pathlib import Path
from pyspark.sql import SparkSession

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "dashboard"
spark = SparkSession.builder.appName("CyberShield_Dashboard").master("local[*]").getOrCreate()
df = spark.read.parquet(str(ROOT / "Data" / "firewall_logs_clean.parquet"))
df = df.toDF(*[c.strip().lower().replace(" ", "_").replace("(", "").replace(")", "") for c in df.columns])
df.createOrReplaceTempView("logs")

SERVICE = """CASE destination_port WHEN 445 THEN 'SMB' WHEN 5900 THEN 'VNC' WHEN 23 THEN 'Telnet'
  WHEN 3389 THEN 'RDP' WHEN 22 THEN 'SSH' WHEN 1433 THEN 'MSSQL' WHEN 6881 THEN 'BitTorrent'
  ELSE CASE WHEN destination_port < 1024 THEN 'Autre port connu'
            WHEN destination_port < 49152 THEN 'Port enregistré' ELSE 'Port dynamique' END END"""
requetes = {
    "actions": "SELECT action, COUNT(*) AS total FROM logs GROUP BY action ORDER BY total DESC",
    "trafic": "SELECT action, SUM(bytes) AS total_bytes, SUM(packets) AS total_packets FROM logs GROUP BY action",
    "ports": "SELECT destination_port AS port, COUNT(*) AS total FROM logs WHERE action <> 'allow' "
             "GROUP BY destination_port ORDER BY total DESC, port LIMIT 10",
    "services": f"SELECT {SERVICE} AS service, action, COUNT(*) AS total FROM logs WHERE action <> 'allow' GROUP BY 1, 2",
}
OUT.mkdir(parents=True, exist_ok=True)
for nom, sql in requetes.items():
    spark.sql(sql).toPandas().to_csv(OUT / f"{nom}.csv", index=False)
    print("Fichier créé :", nom)
spark.stop()

# Tranches de 2 500 lignes : sans doublons, dans l'ordre de première apparition du CSV (pas une durée)
from pyspark.sql import SparkSession, functions as F

spark = SparkSession.builder.appName("CyberShield_Tranches").master("local[*]").getOrCreate()
brut = spark.read.csv(str(ROOT / "Data" / "log2.csv"), header=True, inferSchema=True)
(brut.withColumn("pos", F.monotonically_increasing_id()).groupBy(brut.columns).agg(F.min("pos").alias("pos"))
     .createOrReplaceTempView("uniques"))
spark.sql("""
  SELECT tranche, Action AS action, COUNT(*) AS total FROM (
    SELECT Action, CAST(FLOOR((ROW_NUMBER() OVER (ORDER BY pos) - 1) / 2500) + 1 AS INT) AS tranche FROM uniques)
  GROUP BY tranche, Action ORDER BY tranche, Action
""").toPandas().to_csv(OUT / "tranches.csv", index=False)
print("Fichier créé : tranches")
spark.stop()
