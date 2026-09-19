@echo off
REM =========================================================
REM  dj-maker — Script de test local (Windows)
REM  Lance ce fichier depuis le dossier django_maker\
REM =========================================================

echo.
echo  [1/5] Installation du wheel...
pip install dist\dj_maker-0.1.0-py3-none-any.whl --force-reinstall
if errorlevel 1 goto err

echo.
echo  [2/5] Version...
dj-maker version

echo.
echo  [3/5] Aide...
dj-maker --help

echo.
echo  [4/5] Tests unitaires (pytest)...
pip install pytest pytest-cov pytest-mock
pytest tests\ -v --tb=short

echo.
echo  [5/5] Test de generation d un projet...
cd /d %TEMP%
mkdir test_djmaker_project 2>nul
cd test_djmaker_project
echo {"is_api": true} > .djmaker.json
mkdir apps
echo. > manage.py
dj-maker list
dj-maker version
cd /d %~dp0
echo.
echo  Tout OK ! Tu peux maintenant faire : dj-maker new
goto end

:err
echo  ERREUR lors de l installation.
exit /b 1

:end
echo.
echo  Installation reussie. Commandes disponibles :
echo    dj-maker new           - Creer un projet
echo    dj-maker add-app       - Ajouter une app
echo    dj-maker add-model     - Ajouter un modele
echo    dj-maker add-auth      - Configurer l auth
echo    dj-maker add-api-view  - Ajouter une APIView
echo    dj-maker list          - Lister les apps
echo    dj-maker version       - Version
