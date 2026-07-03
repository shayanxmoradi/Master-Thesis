Sanic bug 5 full C0-C4 package for gpt-4.1-mini.

This package runs C0, C1, C2, C3, and C4 at temperatures 0.0 and 0.7. C4 uses two rounds with ten model-call steps per temperature and stops early when a patch passes validation. The package includes parser self-tests, local official patch data, both-temperature model preflight, and a pause between successful API calls to reduce provider saturation.
