# Sanic 5 gpt-4.1-nano package

This package is prepared for the weaker and cheaper OpenAI gpt-4.1-nano comparison run.

Case: sanic bug 5
Target file: sanic/log.py
Model: gpt-4.1-nano
Conditions: C0, C1, C2, C3, C4
Direct temperatures: 0.0 and 0.7
C4 temperatures: 0.0 and 0.7
C4 design: 2 rounds x 10 tool steps per temperature
Maximum planned repair calls: 48

Run prepare_session.ps1 at the start of every PowerShell window before model or pipeline calls.
