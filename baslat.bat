@echo off
rem Windows: bu dosyaya cift tikla.
chcp 65001 >nul
setlocal
set PYTHONUTF8=1
cd /d "%~dp0"
for %%v in (3.13 3.12 3.11 3.10) do (
  py -%%v -c "1" >nul 2>nul
  if not errorlevel 1 (
    py -%%v kur.py %*
    goto son
  )
)
python -c "import sys; sys.exit(not (3,10) <= sys.version_info[:2] <= (3,13))" >nul 2>nul
if not errorlevel 1 (
  python kur.py %*
  goto son
)
echo Python 3.10 - 3.13 bulunamadi.
echo https://www.python.org/downloads/ adresinden 3.12 ya da 3.13 surumunu kur, sonra bu dosyayi yeniden ac.
:son
if errorlevel 1 pause
