# CyberShield – Membre 2 : Analyse Big Data & Spark SQL

Cette partie exploite le fichier Parquet nettoyé livré par Membre 1. Elle réalise des agrégations avec PySpark/Spark SQL, étudie le plan d'exécution et exporte les résultats pour le dashboard de Membre 3.

## Structure

- `Data/firewall_logs_clean.parquet` : données nettoyées fournies par Membre 1.
- `src/analysis.py` : chargement, analyses Spark SQL, `explain()` et export CSV.
- `sql/queries.sql` : requêtes SQL documentées.
- `results/` : fichiers générés après exécution.

## Prérequis

- Python 3.9 ou plus récent (Java compatible avec la version de PySpark installée doit être configuré).
- Java installé et accessible via `java -version`.

## Installation (Windows PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

## Exécution

Depuis le dossier racine `CyberShield_M2` :

```powershell
python src/analysis.py
```

Les résultats sont créés dans `results/` :
`events_by_action.csv`, `top_destination_ports.csv`, `traffic_by_action.csv`, `traffic_volumes.csv`, `packets_by_action.csv` et `execution_plan.txt` (certains CSV ne sont créés que si les colonnes nécessaires existent).

## Interprétation et limites

Les analyses décrivent les décisions du firewall (`action`), les ports et les volumes de trafic. Le dataset fourni ne contient pas, dans son schéma connu, d'adresse IP ni de colonne de catégorie d'attaque. Il ne faut donc pas présenter ces agrégations comme une détection confirmée d'attaques ou d'IP malveillantes.

Les résultats CSV sont destinés à être transmis à Membre 3 pour le dashboard Streamlit.
