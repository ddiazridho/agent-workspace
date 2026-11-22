# Debug dan Review Checklist

Urutkan dari pengecekan yang paling murah.

## Sanity check pertama
- [ ] Bisa overfit 1 batch kecil (loss mendekati 0)? Kalau tidak, ada bug di model, loss, atau optimizer, bukan masalah data.
- [ ] Loss awal masuk akal? Untuk klasifikasi C kelas, nilainya sekitar ln(C).
- [ ] Lihat 20 contoh input dan label setelah preprocessing. Apakah masih benar?

## Data
- [ ] **Leakage**: duplikat atau near-duplicate antara train dan test, fitur yang berasal dari label, normalisasi atau scaler di-fit pada seluruh data, split time series yang diacak.
- [ ] Distribusi label di setiap split sama (stratify)?
- [ ] Label noise: cek manual sampel acak.
- [ ] Tokenizer atau preprocessing saat training sama dengan saat inference.

## Training
- [ ] `model.train()` dan `model.eval()` dipanggil di tempat yang benar (dropout, batchnorm).
- [ ] `optimizer.zero_grad()` ada, dan gradient accumulation dihitung dengan benar.
- [ ] Tidak memakai softmax ganda: `CrossEntropyLoss` menerima logits, bukan probabilitas.
- [ ] Learning rate: loss diverge atau NaN berarti LR terlalu besar. Loss turun sangat lambat berarti terlalu kecil. Cek warmup dan scheduler.
- [ ] Padding atau attention mask benar. Label padding diisi -100 (HF) supaya tidak dihitung.
- [ ] LLM fine-tune: chat template sama dengan yang dipakai saat inference, dan loss hanya dihitung pada token jawaban (bila memang dimaksudkan).
- [ ] Mixed precision: cek overflow, pertimbangkan bf16 dibanding fp16.

## Evaluasi
- [ ] Metrik dihitung pada split yang benar (bukan train).
- [ ] Tidak ada tuning hyperparameter terhadap test set.
- [ ] Seed dan nondeterminism dicatat. Hasil satu run bisa saja keberuntungan.
- [ ] RAG: cek dulu apakah retrieval menemukan chunk yang benar sebelum menyalahkan LLM.

## Inference dan produksi
- [ ] Parameter decoding (temperature, top_p, max_tokens) konsisten dengan saat eval.
- [ ] Input produksi mirip dengan distribusi eval (distribution shift).
- [ ] Latency dan biaya per request terukur.
