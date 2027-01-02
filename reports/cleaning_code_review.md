# Review of the supplied cleaning notebook
The uploaded CSV matches the previously profiled raw dataset byte for byte. The supplied notebook has 32 cells, with the same overall cleaning approach. Its core sales and returns counts and KPIs were reproduced. The implementation in clean_data.py makes these improvements:
1. Source row IDs survive duplicate exclusion for traceability. Duplicate detection is performed before normalizing values and uses only the eight original fields; identical rows may be legitimate repeated invoice lines, so deduplication is an assumption.
2. Product labels are chosen from paid-sale descriptions rather than potentially misleading stock-adjustment descriptions. Original names and codes are preserved; aliases and possible extreme reversals are exported.
3. Country normalization happens once before the final views; the original notebook repeated the operation and initially used a case-sensitive Unspecified mapping.
4. Positive cancellation is flagged before financial classification. The original np.select order masked that exception under manual adjustment. No change to merchandise totals.
5. Missing dates/invalid required transaction fields are quarantined. No invalid dates in the supplied data.
6. Gift vouchers and samples are separate types, not asserted to have no monetary value.
7. Audit file includes all excluded rows with reasons and raw row identity. Cleaning log records value and counts, not just duplicate removal.
8. Parquet keeps typed analytical views compact. The audit is CSV. No automated removal of extreme values.
9. Costs and stock availability are unavailable; merchandise revenue is not profit or total accounting revenue.
The provided notebook is preserved in notebooks/00_partner_cleaning_original.ipynb for comparison; clean_data.py is the validated pipeline used in this package.
