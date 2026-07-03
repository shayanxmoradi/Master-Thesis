FastAPI bug 8 medium case. Model: gpt-5.1. C0-C3 use no temperature parameter with three repetitions per condition-temperature pair. C4 uses temperature 0.0 only, three repetitions, and at most ten tool/model steps per repetition. The selected test is run three times for validation.


Note: this package does not send temperature in any model call. C0-C3 run three repetitions per condition. C4 runs three repetitions with max 10 steps each.
