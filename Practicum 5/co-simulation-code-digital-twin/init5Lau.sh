#!/bin/bash
python -m venv venv
venv/Scripts/python.exe -m pip install $(sed 's/==.*//' requirements.txt | tr -d '\r')
echo "venv created. In VS Code, select venv\Scripts\python.exe as the interpreter."
