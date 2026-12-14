# Run the full Data Science pipeline from scratch (PowerShell, one command).
# Prerequisite: FinancialDW restored in SQL Server, BIDM_SQL_SERVER set if needed.
$ErrorActionPreference = "Stop"
pip install -r requirements.txt
python src\extract_data.py customer
python src\extract_data.py fraud
python src\kmeans_segments.py
python src\fraud_model.py
python src\insights_analysis.py
python src\gap_fix_analysis.py
python src\behavioral_fraud_model.py
python src\final_fix_analysis.py
python src\enhancement_analysis.py
python tests\test_feature_logic.py
python src\predict_demo.py
python -m jupyter nbconvert --to notebook --execute ..\02_EDA_and_Feature_Engineering\EDA_and_Feature_Engineering.ipynb --output EDA_and_Feature_Engineering_executed.ipynb --output-dir ..\02_EDA_and_Feature_Engineering
Write-Host "All steps finished. Outputs in outputs\, executed notebook in ..\02_EDA_and_Feature_Engineering\"
