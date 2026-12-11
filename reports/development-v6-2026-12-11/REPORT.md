# Source-context development replay

Two exposed v3 SymPy issues were used to develop deeper context retrieval. They are development cases, not fresh performance evidence. Reference-control logs had been inspected after v3 predictions were sealed; these cases must not be presented as reference-blind development or a private holdout. No reference patch or test patch was passed to the model.

Both attempts emitted candidate patches. During inspection, the source-only review reached its token cap without a final response. This development policy incorrectly retained the candidate when review parsing failed. The subsequent frozen v4 policy withholds incomplete reviews, has a regression test for this boundary, and uses a short non-thinking review. The development candidates were not accepted as verified repairs and were not used as fresh successes.

The exact intermediate agent source is retained in policy-source.txt, matching this development manifest’s hash. Review logic and sampling changed before the disjoint v4 manifest was frozen. Generation records and final model outputs remain beside this report.
