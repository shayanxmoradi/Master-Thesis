FastAPI bug 2 package

Case: fastapi bug 2
Target file: fastapi/routing.py
Model: gpt-4.1-nano

Run design:
- C0-C3 use temperatures 0.0 and 0.7.
- Each C0-C3 condition-temperature pair runs three times.
- C4 has no temperature sweep.
- C4 runs three deterministic repetitions.
- Each C4 repetition has at most 10 model/tool steps.
- Each submitted patch is validated by running the selected test three times.

No manual patch editing is used.
