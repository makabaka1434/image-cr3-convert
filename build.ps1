$ErrorActionPreference = "Stop"

python -m pip install -r requirements.txt
python -m PyInstaller --onefile --name cr3-convert cr3_convert.py

Write-Host "Built dist\cr3-convert.exe"
