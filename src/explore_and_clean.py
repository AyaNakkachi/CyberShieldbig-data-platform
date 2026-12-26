from pyspark.sql import SparkSession

spark = SparkSession.builder \
    .appName("CyberShield_Membre1") \
    .master("local[*]") \
    .getOrCreate()

df = spark.read.option("header", "true").option("inferSchema", "true").csv("Data/log2.csv")

print("=== 1. Schema ===")
df.printSchema()

print("=== 2. أول 5 أسطر ===")
df.show(5, truncate=False)
print(f"Rows: {df.count()} | Columns: {len(df.columns)}")

spark.stop()