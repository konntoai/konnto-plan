# CI integration for K-BRAIN analysis evaluation

The quality workflow now executes the synthetic K-BRAIN analysis fixture validator
and asserts the expected outcomes: one accepted report and two deliberately rejected
reports (unsupported fact / missing high-impact approval).

This is a structural-policy regression gate. It is not an LLM provider benchmark,
semantic accuracy metric, privacy penetration test, or production deployment test.
