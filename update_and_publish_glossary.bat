@echo off
setlocal
cd /d "%~dp0"

REM Eseguire nella cartella originale del repository, con Excel chiuso.
if not exist ".git" goto not_repository
git --version >nul 2>&1
if errorlevel 1 goto failed
for /f "delims=" %%B in ('git branch --show-current') do set "SONOVERSE_BRANCH=%%B"
if not "%SONOVERSE_BRANCH%"=="main" goto wrong_branch

REM Evita di includere in questo commit file gia' preparati per altri lavori.
git diff --cached --quiet
if errorlevel 2 goto failed
if errorlevel 1 goto already_staged

REM Genera e verifica i collegamenti prima di aggiornare Git.
python generate_glossary_html.py
if errorlevel 1 goto failed

REM Include anche script e nuove pagine didattiche.
git add -- SonoVerse.xlsx glossary.html generate_glossary_html.py update_and_publish_glossary.bat style.css learning
if errorlevel 1 goto failed

REM Salva le modifiche locali prima di sincronizzare con GitHub.
git diff --cached --quiet
if errorlevel 2 goto failed
if not errorlevel 1 goto synchronise
git commit -m "Update SonoVerse glossary and learning pages"
if errorlevel 1 goto failed

:synchronise
git pull --rebase origin main
if errorlevel 1 goto failed
git push origin main
if errorlevel 1 goto failed

echo.
echo Invio a GitHub completato. Attendere il completamento di GitHub Pages.
start "" "glossary.html"
pause
exit /b 0

:not_repository
echo Questa non e' la cartella originale del repository: manca .git.
echo Copiare i file nella cartella sonoverse-vug gia' usata per pubblicare.
pause
exit /b 1

:wrong_branch
echo Il repository non e' sul branch main. Pubblicazione interrotta.
pause
exit /b 1

:already_staged
echo Ci sono gia' file nell'area di staging di Git.
echo Controllarli prima di eseguire questo aggiornamento.
pause
exit /b 1

:failed
echo.
echo Aggiornamento interrotto per un errore. Leggere il messaggio qui sopra.
echo Se Git segnala conflitti, risolverli prima di riprovare.
pause
exit /b 1
