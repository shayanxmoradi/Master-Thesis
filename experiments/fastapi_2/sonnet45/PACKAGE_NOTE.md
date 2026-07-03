# FastAPI 2 Claude Sonnet package

Case: fastapi bug 2
Model: claude-sonnet-4-5
Target: fastapi/routing.py

This package keeps the same validated FastAPI_2 setup and only changes the model.

Design:
- C0-C3: temperature 0.0 and 0.7
- C0-C3: 3 repetitions per condition-temperature pair
- C4: no temperature sweep
- C4: 3 repetitions
- C4: max 10 model/tool steps per repetition
- selected validation test: 3 repetitions per patch
