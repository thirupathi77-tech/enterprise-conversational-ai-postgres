# Enterprise Conversational AI — Pilot Proposal
## Problem
Business users wait for analysts for simple data questions.
## Solution
Ask in English -> local LLM SQL -> validator read-only/approved -> PostgreSQL -> answer, table, chart, SQL proof.
## POC results
- 100 unseen cases: 91/100, safety 15/15
- 10,000 synthetic accounts/payments, charts, feedback, audit log
- No paid cloud LLM; data stays on-prem; read-only only
## Pilot ask
5-10 users, 2-4 weeks, approved read-only views, SSO, VM 16-32GB.
Success = accuracy, time saved, satisfaction.
## Risks / controls
Wrong SQL -> validator, SQL shown, feedback regression.
Sensitive data -> approved views, blocked columns, audit metadata only.
