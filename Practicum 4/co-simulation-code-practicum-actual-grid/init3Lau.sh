#!/bin/bash
# Creates ./venv and installs the packages from requirements.txt (Windows, run in Git Bash: bash init.sh).
# The pinned versions in requirements.txt don't exist for Python 3.14, so the newest versions are installed.
python -m venv venv
venv/Scripts/python.exe -m pip install $(sed 's/==.*//' requirements.txt | tr -d '\r')
echo "venv created. In VS Code, select venv\Scripts\python.exe as the interpreter."
