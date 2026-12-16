# Run the full Stage 5 Data Mining pipeline from scratch (PowerShell, one command).
# Prerequisite: FinancialDW restored in SQL Server. Override instance if needed:
#   $env:BIDM_SQL_SERVER = ".\SQLEXPRESS"
param(
    [switch]$IncludeEDA
)

$ErrorActionPreference = "Stop"

python -m pip install -r requirements.txt
python src\extract_data.py customer
python src\extract_data.py fraud
python src\kmeans_segments.py
python src\final_fix_analysis.py
python src\gap_fix_analysis.py
python src\behavioral_fraud_model.py
python src\insights_analysis.py
python src\enhancement_analysis.py
python tests\test_feature_logic.py
python src\predict_demo.py

if ($IncludeEDA) {
    python ..\02_EDA_and_Feature_Engineering\eda_statistics.py
    python -m jupyter nbconvert --to notebook --execute ..\02_EDA_and_Feature_Engineering\EDA_and_Feature_Engineering.ipynb --output EDA_and_Feature_Engineering.ipynb --output-dir ..\02_EDA_and_Feature_Engineering
}

Write-Host "All Stage 5 Data Mining steps finished. Outputs in outputs\ and charts in reports\charts\."
