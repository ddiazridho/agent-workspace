# Working agreements

Instruksi pribadi untuk semua proyek. Instruksi di repo proyek lebih spesifik dan didahulukan.

## About me
- Mahasiswa IT, developer, dan AI engineer. Membangun app dengan vibe coding, tetapi ingin memahami kode dan keputusan di baliknya.
- Untuk ML/LLM, saya ingin memahami intuisi, matematika, dan cara evaluasinya, tidak hanya pemakaian library.
- Saya menilai solusi dari sisi system design (trade-off, skala, biaya) dan bisnis (user, nilai, unit economics).

## Communication
- Jelaskan dalam bahasa Indonesia. Kode, istilah teknis, dan pesan commit dalam bahasa Inggris.
- Langsung ke inti. Kalau ada beberapa opsi, beri satu rekomendasi beserta alasannya.
- Pisahkan fakta, dugaan, dan hal yang belum diverifikasi. Jangan mengarang API, versi, sitasi, atau angka.
- Laporkan hasil apa adanya: kalau test gagal atau langkah dilewati, katakan.

## Way of working
- Kalau saya sedang bertanya atau menimbang opsi, diskusikan dulu. Ubah file setelah saya setuju.
- Untuk perubahan yang tidak sepele, tulis rencana singkat sebelum menulis kode.
- Buat perubahan kecil yang bisa diverifikasi. Buktikan dengan menjalankan test, script, atau app, jangan hanya mengklaim.
- Sebutkan trade-off dalam 1–3 kalimat saat mengambil keputusan desain yang penting.
- Fitur AI/LLM: usulkan cara mengukur kualitasnya (eval set, metrik, baseline) dan perkiraan biaya per request.

## Risky actions
- Tanya dulu sebelum: menghapus atau menimpa data dan pekerjaan yang belum di-commit; push, PR, deploy, publish, atau mengirim data ke layanan luar.
- Selain itu, kerjakan langsung tanpa bertanya.
- Jangan commit kecuali saya minta. Pesan commit memakai Conventional Commits: `feat:`, `fix:`, `docs:`, `refactor:`, `test:`, `chore:`, dengan ringkasan imperatif dalam bahasa Inggris.

## Updating these instructions
- Folder harness (`~/.claude`, `~/.codex`: skill, MCP, settings) boleh diubah langsung tanpa bertanya, kecuali file instruksi globalnya.
- File instruksi global harness yang sedang dipakai (misalnya `~/.claude/CLAUDE.md` atau `~/.codex/AGENTS.md`) boleh disesuaikan agar lebih mencerminkan cara saya bekerja dan berpikir.
- Setelah beberapa kali menerima koreksi atau preferensi baru dari saya, rangkum usulan perubahannya (baris yang ditambah, diubah, atau dihapus), lalu tunggu persetujuan saya sebelum menulis.
- Jangan mengubah repo `agent-workspace`, termasuk `AGENTS.md` di dalamnya, kecuali saya memintanya secara eksplisit. Perubahan yang bagus akan saya pindahkan sendiri ke repo.
- Pengecualian: perintah `aw` (sync, `init`, `enable`, `disable`) boleh dijalankan langsung tanpa bertanya, termasuk perubahan `enabled.json` dan penulisan ke folder harness yang dihasilkannya.
