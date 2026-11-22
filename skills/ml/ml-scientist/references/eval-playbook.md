# Eval Playbook

Pilih bagian sesuai jenis tugas. Untuk setiap tugas, tetapkan baseline, metrik utama, dan ukuran eval set.

## Klasifikasi
- Metrik: macro-F1 kalau kelas tidak seimbang. Accuracy hanya kalau kelas seimbang. Tambahkan confusion matrix dan per-class recall.
- Probabilistik: log loss, calibration (ECE, reliability diagram) kalau skor dipakai untuk keputusan.
- Baseline: majority class, TF-IDF + logistic regression.

## Regresi
- MAE (mudah ditafsirkan), RMSE (menghukum error besar). Bandingkan dengan baseline mean atau median.
- Plot residual terhadap prediksi untuk melihat bias sistematis.

## Retrieval dan RAG
Pisahkan evaluasi retrieval dan generation, supaya jelas komponen mana yang gagal.
- **Golden set**: 30–100 pertanyaan nyata beserta dokumen atau chunk yang relevan dan jawaban acuan.
- Retrieval: Recall@k (apakah chunk yang benar ada di top-k), MRR, nDCG.
- Generation: faithfulness (jawaban didukung konteks), answer correctness, dan perilaku menolak ketika konteks tidak cukup.
- Ablation umum: ukuran chunk dan overlap, model embedding, hybrid (BM25 + dense), reranker, nilai k.
- Baseline: BM25 saja, atau LLM tanpa retrieval.

## Generasi LLM (open-ended)
- Rubrik eksplisit dengan 3–5 kriteria dan skala yang jelas.
- LLM-as-judge: lebih andal dalam mode pairwise (A vs B) daripada skor absolut. Waspadai position bias (acak urutan atau tukar posisi), length bias, dan self-preference. Validasi judge terhadap 30–50 label manusia.
- Tambahkan cek deterministik bila memungkinkan: format JSON valid, field wajib, regex, unit test untuk kode.

## Fine-tuning
- Bandingkan dengan baseline prompting atau few-shot memakai model dasar yang sama. Fine-tune harus mengalahkan baseline ini.
- Held-out set yang tidak tumpang tindih dengan data training (dedup, termasuk near-duplicate).
- Cek catastrophic forgetting dengan eval kemampuan umum di luar tugas.
- Pantau train loss dan val loss. Val loss yang naik sementara train turun menandakan overfit. Kurangi epoch atau tambah data.

## Embedding atau representasi
- Uji pada tugas downstream nyata (retrieval atau klasifikasi), bukan hanya cosine similarity pada beberapa contoh.

## Statistik minimum
- Ukuran eval: dengan n=100, standard error akurasi sekitar ±5%. Selisih kecil butuh n lebih besar.
- Bootstrap CI 95% pada metrik utama.
- Perbandingan berpasangan pada set yang sama: paired bootstrap atau McNemar (untuk benar/salah).
- Training: jalankan minimal 3 seed sebelum mengklaim satu metode lebih baik.
