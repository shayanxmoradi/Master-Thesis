# FastAPI 2 Claude Sonnet run package

Case: fastapi bug 2
Model: claude-sonnet-4-5
Target file: fastapi/routing.py

Run design:
- C0-C3 use temperatures 0.0 and 0.7.
- Each C0-C3 condition-temperature pair is repeated 3 times.
- C4 uses no temperature sweep.
- C4 has 3 deterministic repetitions.
- Each C4 repetition has at most 10 model/tool steps.
- Each submitted patch is validated with 3 selected-test repetitions.

Use the two PowerShell windows shown in the chat.
