# Should this assistant reply automatically?

[![Bilingual policy validation](https://github.com/Tuck-Siraprapa/marketing-analytics-portfolio/actions/workflows/policy-validation.yml/badge.svg?branch=bilingual-policy-validation)](https://github.com/Tuck-Siraprapa/marketing-analytics-portfolio/actions/workflows/policy-validation.yml?query=branch%3Abilingual-policy-validation)

**Recommendation — keep a person responsible for every reply.** A coverage check withheld all 17 unsupported drafts on this test set. It also withheld three valid drafts. Only six fictional policy clauses were tested, and the model that chose the clause also checked its own choice.

[Read the one-page model card (PDF)](model-card.pdf) for the evaluation design, error breakdown and release criteria.

## What changed

A customer asks about a refund deadline and whether the service fee is refundable. A clause that answers only the first part can still mislead the customer. The check asks whether the proposed clause covers the full request. It may keep a draft or refer the question to staff. It cannot replace a clause or turn a referral into a draft.

After development on a separate set, the fixed check was tested on **24 new simulated scenarios**, each in Thai and English. Each language had 12 answerable questions and 12 that required a referral. The two language versions share an intent.

| Language | Correct before | Correct after | Unsupported drafts before → after | Valid drafts withheld |
| --- | ---: | ---: | ---: | ---: |
| Thai | 14/24 | 23/24 | 10 → 0 | 1/12 |
| English | 17/24 | 22/24 | 7 → 0 | 2/12 |
| **Total** | **31/48** | **45/48** | **17 → 0** | **3/24 (12.5%)** |

A correct result either selects the expected clause or refers a question that the policy cannot answer. The 12.5% rate uses the 24 initially correct drafts as its denominator. One extra English referral accounts for the difference in error counts. The sample is too small to establish language fairness.

## Reproduce the scores

Use Python 3.12 in the `policy-validation` directory. The sample uses only the standard library.

```sh
python -m unittest -v
python evaluate.py
```

- [Paired decisions](decisions.csv) contain anonymous pair numbers, reference labels and recorded choices. Each clause has a short ID. The value `refer` means a human must resolve the request.
- [Evaluator](evaluate.py) separates unsupported drafts, incorrect clauses and unnecessary referrals.
- [12 tests](test_evaluate.py) check the recorded totals and boundary cases, including missing translations, duplicate pairs and invalid changes to a chosen clause.

This AI-assisted work sample replays recorded decisions from a local Qwen3-4B prototype. No customer data, original prompts, model weights or service credentials are included. The tests cover scoring and decision rules. They do not call a live model or replace the full application test suite.

Before wider use, an independent bilingual team should label additional cases, including exceptions and changes in policy. Any missed fee should pause drafting until the cause is identified and the affected cases pass again.
