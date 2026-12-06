# Live analysis normalization

The understanding step normalizes legacy model-proposed known_facts into
hypotheses because they do not carry source evidence. Structured fact claims are
retained only with source labels matching the authorised retrieval packet.
Engine passes retrieved source labels into the analysis normalizer.

This is a narrow claim-labeling guard, not semantic fact verification. Model
output may omit refs or misstate evidence; final responses must still ground claims
in the evidence packet. Server permissions and action validation remain authoritative.
