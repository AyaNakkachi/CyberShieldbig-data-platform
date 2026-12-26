from pyspark.sql import SparkSession
from pyspark.sql import functions as F

spark = (
    SparkSession.builder
    .appName("CyberShield_Membre1_Clean")
    .master("local[*]")
    .getOrCreate()
)

# 1. Chargement log2.csv
df_raw = (
    spark.read
    .option("header", "true")
    .option("inferSchema", "true")
    .csv("Data/log2.csv")
)

# 2. Nettoyage des noms de colonnes
df_renamed = df_raw.toDF(*[c.strip().lower().replace(" ", "_") for c in df_raw.columns])

# 3. Valeurs manquantes + doublons
null_counts = df_renamed.select([
    F.count(F.when(F.col(c).isNull(), c)).alias(c)
    for c in df_renamed.columns
])
print("=== Null counts ===")
null_counts.show(truncate=False)

df_clean = df_renamed.dropna(how="all").dropDuplicates()
print(f"Raw rows: {df_raw.count()} | Clean rows: {df_clean.count()}")

# 4. Spark SQL + explain()
df_clean.createOrReplaceTempView("firewall_logs")

agg_df = spark.sql("""
    SELECT
        action,
        destination_port,
        COUNT(*) AS total_events,
        SUM(bytes) AS total_bytes
    FROM firewall_logs
    GROUP BY action, destination_port
    ORDER BY total_events DESC
""")

print("=== Physical Plan (explain) ===")
agg_df.explain(mode="simple")

# 5. Export Parquet via pandas/pyarrow (fallback Windows)
pdf_clean = df_clean.toPandas()
pdf_clean.to_parquet("Data/firewall_logs_clean.parquet", index=False)

pdf_agg = agg_df.limit(500).toPandas()
pdf_agg.to_parquet("Data/firewall_agg_top500.parquet", index=False)

print("Saved Data/firewall_logs_clean.parquet & Data/firewall_agg_top500.parquet")
spark.stop()