# 13E. Available equities beyond dated membership

The owner identified the actual A–V collection as the target. The 49 original identifiers all appear in the historical VN30 union. We relax dated membership while retaining the selection implicit in the acquired names. This experiment tests a larger daily opportunity set within a selected sample. It cannot establish market-wide performance.

The 252-session screen requires at least 95% observed activity, 60 consecutive traded sessions, valid current marks and a 20-session median traded value of at least VND 5 billion. We exclude the 252-session window following an adjusted move above 10% in magnitude. Alpha establishes availability. The existing vendor-adjusted prices and market controls preserve a common measurement basis. All 49 names enter training and receive predictions. The three principal portfolios together select 47 distinct names.

@available

![The shaded count is the subset outside dated membership. Higher floor requires VND 20 billion. Performance uses the same 978 sessions and 20 bp cost.](figures/universe.pdf){width=98%}

Over 998 test-year sessions the mean eligible count is 43.45, including 14.50 outside the dated roster. Adding the original mixture changes IC by −0.0013 and Sharpe by −0.421 [−0.983, 0.045]. With the higher floor the Sharpe gap is +0.036 [−0.285, 0.345]. Momentum leads both comparisons. Signals, labels and selection are recomputed within each universe. Comparisons across universes pair dates, while comparisons within a universe also match securities.

\newpage

# 13F. Which financial information was available?

We indexed all 54 accounting names and recovered 200 distinct PDFs, including capital notices, after deduplicating copies. The usable subset consists of 26 FPT issuer disclosures (A) and 37 Hòa Phát balances with conservative issuer archive dates (B). These cover 46 fiscal periods. Each version enters after its own public date and expires 185 days after period end. We require matching totals on both sides and an exact accounting identity. The issuer documents supply log assets and liabilities over assets. Original snapshots remain separate from later reviewed or audited values.

@accounting

![Gaps indicate no admissible balance. A two-column constant control preserves feature count under random column sampling.](figures/fiscal.pdf){width=98%}

Only 47 of 1,431 monthly stock scores have A inputs and 45 have B inputs. Fold medians preserve the full comparison set. The A mixture results exceed Core by 0.0126 IC and 0.023 Sharpe, yet replacing the two inputs with constants reproduces all 6,882 weekly and monthly scores. Both fiscal SHAP magnitudes are zero for this model. Global IC changes by +0.0104 versus constants with an interval containing zero. Sparse coverage also identifies issuers. We find no reliable accounting advantage.

Nine external series were reconstructed. Adding lagged Nasdaq futures and Occidental returns to the 50-input global model yields IC 0.0495 and Sharpe 0.216. Daily valuation remains excluded because effective share intervals are incomplete. See the recovery audit for provenance and exclusions.

\newpage
