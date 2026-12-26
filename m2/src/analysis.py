
"""CyberShield - Membre 2: analyse Big Data avec PySpark et Spark SQL.

Input : Data/firewall_logs_clean.parquet (produit par Membre 1)
Outputs: CSV files in m2/results/ and a text execution plan.
Run from the project root: python m2/src/analysis.py
"""

from pathlib import Path
import re
import sys
from pyspark.sql import SparkSession


# Project paths
ROOT = Path(__file__).resolve().parents[2]
INPUT = ROOT / "Data" / "firewall_logs_clean.parquet"
OUTPUT = ROOT / "m2" / "results"


def safe_name(name: str) -> str:
    """Normalize a column name for reliable Spark SQL use."""
    return re.sub(r"[^a-zA-Z0-9_]", "_", name.strip().lower())


def export_csv(df, filename: str) -> None:
    """Export Spark results to CSV using Pandas."""
    target = OUTPUT / filename

    result_pd = df.toPandas()
    result_pd.to_csv(
        target,
        index=False,
        encoding="utf-8-sig"
    )

    print(f"Fichier exporté : {target}")


def main() -> int:

    if not INPUT.exists():
        print(f"Fichier introuvable: {INPUT}")
        print("Placez firewall_logs_clean.parquet dans le dossier Data/.")
        return 1

    OUTPUT.mkdir(parents=True, exist_ok=True)

    spark = (
        SparkSession.builder
        .appName("CyberShield_M2_Analysis")
        .master("local[*]")
        .getOrCreate()
    )

    spark.sparkContext.setLogLevel("WARN")

    try:
        # Read Parquet dataset
        df = spark.read.parquet(str(INPUT))

        # Normalize column names
        for old in df.columns:
            new = safe_name(old)
            if old != new:
                df = df.withColumnRenamed(old, new)

        print("=== Schéma des données nettoyées ===")
        df.printSchema()

        total = df.count()
        print(f"Nombre total d'enregistrements: {total}")

        df.createOrReplaceTempView("firewall_logs")

        # Check required columns
        available = set(df.columns)

        missing_core = {"action"} - available
        if missing_core:
            raise ValueError(
                f"Colonnes indispensables absentes: {sorted(missing_core)}"
            )

        # SQL analyses
        queries = {
            "events_by_action": """
                SELECT action,
                       COUNT(*) AS total_events,
                       ROUND(
                           COUNT(*) * 100.0 /
                           (SELECT COUNT(*) FROM firewall_logs),
                           2
                       ) AS percentage
                FROM firewall_logs
                GROUP BY action
                ORDER BY total_events DESC
            """,
        }

        if "destination_port" in available:
            queries["top_destination_ports"] = """
                SELECT destination_port,
                       COUNT(*) AS total_events
                FROM firewall_logs
                GROUP BY destination_port
                ORDER BY total_events DESC
                LIMIT 10
            """

        if {"action", "bytes"}.issubset(available):
            queries["traffic_by_action"] = """
                SELECT action,
                       SUM(bytes) AS total_bytes,
                       AVG(bytes) AS average_bytes
                FROM firewall_logs
                GROUP BY action
                ORDER BY total_bytes DESC
            """

        volume_cols = {
            "destination_port",
            "bytes_sent",
            "bytes_received"
        }

        if volume_cols.issubset(available):
            queries["traffic_volumes"] = """
                SELECT destination_port,
                       SUM(bytes_sent) AS total_bytes_sent,
                       SUM(bytes_received) AS total_bytes_received,
                       SUM(bytes_sent + bytes_received) AS total_traffic
                FROM firewall_logs
                GROUP BY destination_port
                ORDER BY total_traffic DESC
                LIMIT 10
            """

        if {"action", "packets"}.issubset(available):
            queries["packets_by_action"] = """
                SELECT action,
                       SUM(packets) AS total_packets,
                       AVG(packets) AS average_packets
                FROM firewall_logs
                GROUP BY action
                ORDER BY total_packets DESC
            """

        # Execute analyses and export results
        for name, sql in queries.items():

            print(f"\n=== Analyse: {name} ===")

            result = spark.sql(sql)

            result.show(20, truncate=False)

            export_csv(result, f"{name}.csv")

        # Execution plan
        explain_df = spark.sql("""
            SELECT action,
                   COUNT(*) AS total_events
            FROM firewall_logs
            GROUP BY action
        """)

        plan_path = OUTPUT / "execution_plan.txt"

        with plan_path.open("w", encoding="utf-8") as f:
            f.write("=== EXPLAIN FORMATTED ===\n")
            f.write(
                explain_df._jdf.queryExecution()
                .executedPlan()
                .toString()
            )

        print("\n=== Plan d'exécution ===")
        explain_df.explain(mode="formatted")

        print("\nAnalyses terminées.")
        print("Résultats enregistrés dans:", OUTPUT)

        print(
            "Remarque: Action décrit la décision du firewall; "
            "ce n'est pas un label d'attaque."
        )

        return 0

    finally:
        spark.stop()


if __name__ == "__main__":
    sys.exit(main())

