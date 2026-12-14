# Implementation decisions

The initial loader generated unseeded synthetic symbols and potentially invalid bars. Its features used observation offsets, implicit gap filling and a signal-close label. Keep the original files accessible by snapshot. The production path needs calendar shifts, valid quotes, delayed fills and explicitly separated labels.

Trung's raw CafeF parser preserves both close conventions but its annual requests miss several year ends. The processing stack handles separate financial templates and cumulative cash flow, yet assign_available_date uses a reporting delay. Quarterly restatements and effective shares cannot be identified. Synthetic stock examples in the same tree must stay outside the panel.

hien's scripts use drive-letter paths, a seeded flow generator, imputed term structure, manually assigned macro releases and same-date merges. Keep symbol diagnostics, independently audit observed series. qc's synchronization writes into the source package, and fixed-file diagnostics alone cannot validate the universe. Preserve its evidence, reconstruct membership separately. None of the branches supplied a complete walk-forward, portfolio or explainability pipeline.
