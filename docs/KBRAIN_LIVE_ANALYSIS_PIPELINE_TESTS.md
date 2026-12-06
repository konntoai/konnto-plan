# K-BRAIN live analysis pipeline contract tests

Static contract tests ensure the engine passes the authorised retrieved-source
packet into the understanding call and the returned model analysis is normalized
before downstream action processing.

These tests pin wiring by source inspection and are not behavioral integration
tests with the LLM provider, database or action executors. Provider-level evaluation
and tenant-aware staging tests are still required before production certification.
