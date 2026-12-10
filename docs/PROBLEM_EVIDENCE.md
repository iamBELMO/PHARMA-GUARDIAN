# Problem evidence and scope

**Team:** BELMO · **Project:** PHARMA GUARDIAN · **Track:** Pharmacy & Medicine

## Operational problem

Pharmacy inventory decisions require stock, batch validity, demand and branch availability to be reviewed together. The prototype addresses the administrative gap between detecting a local inventory risk and documenting an approved response. Its intended users are pharmacists and pharmacy managers. Improved availability and less expiry waste are intended benefits to validate; they have not been demonstrated in a real pharmacy.

## Published evidence retained from the accepted Phase 1 proposal

1. **OECD (2024), Securing Medical Supply Chains in a Post-Pandemic World**, chapter “Vulnerabilities of medical supply chains,” section 1.2.1. Its discussion of notifications across 20 EEA countries during 2008–2020 reports that approximately one-third of medicines reported in shortage were on the WHO Model List of Essential Medicines. This is international evidence of the importance of availability, not a shortage rate for Jordan or the proposed two branches.
   https://www.oecd.org/en/publications/securing-medical-supply-chains-in-a-post-pandemic-world_119c59d9-en/full-report/component-4.html
2. **World Health Organization (21 February 2025), Safe management of pharmaceutical waste from health care facilities: global best practices**, ISBN 9789240106710. The document addresses pharmaceutical waste, including unused and damaged products. It supports the relevance of safe waste management; it is not evidence that this prototype reduces waste.
   https://www.who.int/publications/i/item/9789240106710

Source pages checked December 4, 2026. No interviews, surveys, Jordan-specific loss estimates or real customer deployments are claimed.

## What this solution can address

Combining branch evidence can expose local shortage/expiry risks and prepare reviewable actions. The system cannot remedy manufacturing failures, national shortages or supplier capacity. OECD also cautions that evidence on distribution-chain contributions to shortages is limited. The proposed local workflow is therefore a bounded hypothesis, supported by a working synthetic demonstration, not a universal shortage solution.

## Why this is more than a stock threshold

The working system accounts for time to expiry, observed demand, FEFO consumption, counterpart evidence, donor constraints, restricted stock, stale data and a separate human authorization. An administrative action has a stable identifier and an independent audit trail. See `JUDGE_EVIDENCE.md` for actual experiments and `VERIFICATION_REPORT.md` for evaluation limits.
