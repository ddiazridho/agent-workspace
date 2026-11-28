# agent-workspace

Profil agent pribadi yang portabel: cara saya bekerja dan berpikir (`AGENTS.md`), skill, dan MCP server.
Ditulis sekali di repo ini, lalu dipasang ke harness yang dipakai (Claude Code, Codex CLI, dan lainnya)
dengan perintah `aw`. Ganti harness atau ganti komputer tanpa menyusun ulang konfigurasi dari nol.

```
agent-workspace (sumber)  ──  aw  ──►  ~/.claude   (Claude Code)
                                  └─►  ~/.codex    (Codex CLI)
```

Repo ini berisi hal yang berlaku di **semua proyek**: profil, preferensi kerja, dan keahlian umum.
Perintah build, lint, dan test milik tiap proyek ditulis di instruksi repo proyek tersebut, bukan di sini.

## Konsep

- **Katalog.** Semua skill dan MCP disimpan di repo. Tidak ada yang aktif sampai dipilih.
- **Pilihan per harness.** Tiap harness memilih skill dan MCP sendiri. Pilihannya dicatat di `enabled.json`.
- **Instruksi yang berkembang.** `AGENTS.md` menjadi titik awal file instruksi tiap harness. Setelah terpasang, file di harness boleh berkembang sendiri: agent dapat mengusulkan penyesuaian, dan perubahan ditulis setelah pemilik menyetujui. Perubahan yang terbukti bagus dipindahkan pemilik ke `AGENTS.md` di repo secara manual.
- **Repo dijaga.** Isi repo hanya diubah atas permintaan eksplisit pemilik. Pengecualiannya `enabled.json`, karena isinya keadaan dinamis tiap harness dan diubah lewat `aw`.
- **Skill adalah salinan.** Skill di harness disalin ulang dari repo setiap sync. Ubah skill di repo, bukan di harness.

## Alur kerja

```
1. Pasang       aw init <harness>        AGENTS.md, skill, dan MCP terpilih dipasang ke harness
2. Pakai        sesi agent sehari-hari   agent mengusulkan penyesuaian instruksi, pemilik menyetujui
3. Promosikan   edit AGENTS.md di repo   pemilik memindahkan perubahan yang bagus ke repo
4. Sebarkan     aw                       harness lain ikut diperbarui; instruksi yang berbeda ditanya overwrite/skip
```

## Persyaratan

- Python 3.9+ atau [uv](https://docs.astral.sh/uv/)
- Git
- Windows, macOS, atau Linux

## Instalasi

Perintah yang sama untuk Windows, macOS, dan Linux:

```sh
git clone <url-repo> agent-workspace
cd agent-workspace
python scripts/sync.py setup --dry-run   # lihat rencana
python scripts/sync.py setup
```

Di macOS/Linux, gunakan `python3` bila `python` tidak tersedia. Tanpa Python, gunakan `uv run --no-project python scripts/sync.py setup`.

`setup` melakukan tiga hal, dan aman dijalankan berulang:

1. Membuat `.env` dari `.env.example` kalau belum ada.
2. Menambahkan `bin/` ke PATH:
   - Windows: PATH user di registry.
   - macOS/Linux: baris `export PATH` di `~/.zshrc` (zsh) atau `~/.bashrc`, dan `bin/aw` dibuat executable.
3. Menjalankan sync ke semua harness yang tercantum di `enabled.json`. Flag sync berlaku, misalnya `--target`, `--dry-run`, dan `--on-conflict`.

Buka terminal baru setelahnya agar perintah `aw` dikenali.

### Tanpa PATH

`aw` dapat dipanggil dengan path lengkap (`bin\aw.cmd`, `bin/aw`) atau langsung lewat Python:

```sh
python scripts/sync.py <perintah>
```

## Struktur repo

```
agent-workspace/
├── AGENTS.md            # working agreements: profil dan cara kerja (titik awal instruksi tiap harness)
├── enabled.json         # skill dan MCP yang dipakai tiap harness
├── targets.json         # lokasi file tiap harness
├── mcp/servers.json     # katalog MCP server
├── skills/
│   ├── <skill>/         # skill umum (tanpa kategori)
│   ├── <kategori>/<skill>/
│   ├── SOURCES.md       # asal skill pihak ketiga
│   └── LICENSE-ECC.txt
├── memory/              # catatan lintas harness (tidak di-sync)
├── bin/                 # perintah aw (aw.cmd, aw)
├── scripts/sync.py      # implementasi aw (termasuk setup)
└── .env.example         # template secret untuk MCP
```

## Konfigurasi

### `enabled.json`

Daftar skill dan MCP per harness. Hanya isi file ini yang dipasang. Harness yang tidak tercantum dilewati oleh sync.

```json
{
  "claude": { "skills": ["brainstorm-to-decision", "ml-scientist"], "mcp": ["playwright"] },
  "codex":  { "skills": ["brainstorm-to-decision", "ml-scientist"], "mcp": [] }
}
```

File ini boleh diedit manual. Perintah `init`, `enable`, dan `disable` hanya mengubah file ini lalu menjalankan sync.
Script menulis ulang seluruh file dalam format standar, jadi jangan simpan komentar di dalamnya.

### `targets.json`

Lokasi instruksi dan skill tiap harness, serta driver MCP yang dipakai (`claude`, `codex`, atau kosong).

```json
{
  "claude": { "cli": "claude", "instructions": "~/.claude/CLAUDE.md", "skills": "~/.claude/skills", "mcp": "claude" },
  "codex":  { "cli": "codex",  "instructions": "~/.codex/AGENTS.md",  "skills": "~/.codex/skills",  "mcp": "codex" }
}
```

### `mcp/servers.json` dan `.env`

Katalog MCP server. Nilai `${VAR}` diambil dari `.env` atau environment. Server yang variabelnya belum diisi dilewati.
Aturan pencatatan variabel ada di [Variabel environment](#variabel-environment).

```json
{
  "servers": {
    "playwright": { "command": "npx", "args": ["@playwright/mcp@latest"] },
    "github": {
      "command": "npx",
      "args": ["-y", "@modelcontextprotocol/server-github"],
      "env": { "GITHUB_PERSONAL_ACCESS_TOKEN": "${GITHUB_TOKEN}" }
    },
    "remote-example": { "url": "https://example.com/mcp" }
  }
}
```

## Perintah

| Perintah | Fungsi |
|---|---|
| `aw` | Sync semua harness yang tercantum di `enabled.json` |
| `aw list` | Matriks katalog × harness (`✓` aktif, `·` tidak aktif, `-` belum di-init) |
| `aw init <harness>` | Pilih skill dan MCP untuk harness, catat di `enabled.json`, lalu pasang |
| `aw enable <nama>...` | Aktifkan skill atau MCP, lalu sync |
| `aw disable <nama>...` | Nonaktifkan skill atau MCP, lalu sync |
| `aw setup` | Siapkan komputer baru: `.env`, `aw` ke PATH, lalu sync (lihat [Instalasi](#instalasi)) |

| Flag | Berlaku untuk | Fungsi |
|---|---|---|
| `--target <harness>` | semua | Batasi ke harness tertentu. Bisa diulang. Default: semua harness. |
| `--only instructions\|skills\|mcp` | sync, enable, disable | Batasi ke bagian tertentu. Bisa diulang. |
| `--dry-run` | semua | Tampilkan rencana tanpa mengubah apa pun |
| `--on-conflict overwrite\|skip` | sync, init, enable | Penanganan bentrok tanpa prompt (lihat [Bentrok](#bentrok)) |
| `--skills a,b` | init | Pilih skill tanpa prompt. `none` = tidak ada. |
| `--mcp a,b` | init | Pilih MCP tanpa prompt. `none` = tidak ada. |
| `--force` | init | Init ulang harness yang sudah tercantum |

Contoh:

```sh
aw list
aw init codex                              # interaktif
aw init codex --skills ml-scientist --mcp none
aw enable eval-harness --target codex
aw disable eval-harness                    # semua harness
aw --target claude --dry-run
```

Gunakan `--target` untuk membatasi perubahan ke satu harness. Tanpa `--target`, `aw`, `enable`, dan `disable`
berlaku untuk semua harness di `enabled.json`.

## Perilaku sync

- **Instruksi.** Kalau file instruksi harness belum ada, dibuat dari `AGENTS.md`. Kalau sudah ada dan isinya berbeda dari `AGENTS.md` di repo, sync **selalu** menanyakan overwrite atau skip, baik saat `init` maupun sync berikutnya. Kalau isinya sama, dilewati.
- **Skill.** Folder skill disalin ke folder skill harness dalam struktur datar (`<skill>/SKILL.md`). Setiap skill yang dipasang diberi penanda `.agent-workspace`.
- **Pencabutan.** Skill berpenanda yang tidak lagi ada di `enabled.json` dihapus dari harness. Tidak ada backup, karena sumbernya tetap ada di repo.
- **Skill di luar katalog.** Skill tanpa penanda, misalnya skill bawaan harness, tidak pernah disentuh.
- **MCP.** Server aktif dipasang lewat CLI harness (`claude mcp add-json -s user`, `codex mcp add`), kecuali OpenCode yang ditulis langsung ke `mcp.servers` di `~/.config/opencode/opencode.json(c)` karena CLI `opencode mcp add`-nya tidak punya sintaks yang stabil untuk discript. Server yang dinonaktifkan **tidak** dicopot otomatis. Hapus manual dengan `claude mcp remove -s user <nama>`, `codex mcp remove <nama>`, atau (OpenCode) menghapus entrinya dari file config tersebut.
- **Mengosongkan harness.** Ubah isinya menjadi `"skills": []`, jangan hapus entrinya. Entri yang dihapus membuat harness dilewati, sehingga skill yang sudah terpasang tetap tertinggal.

### Bentrok

Bentrok terjadi pada dua keadaan:

- File instruksi harness sudah ada dan isinya berbeda dari `AGENTS.md` di repo, termasuk file yang dulu dibuat oleh sync lalu diedit.
- Skill dengan nama sama sudah ada di harness tetapi bukan buatan sync (tanpa penanda `.agent-workspace`).

Pilihan yang tersedia:

| Pilihan | Hasil |
|---|---|
| `overwrite` | Diganti dengan versi dari repo. Isi lama hilang. |
| `skip` | Dibiarkan utuh. Hanya item itu yang tidak dipasang. |

Di terminal interaktif, `aw` menanyakan `[o]verwrite / [s]kip` untuk setiap bentrok.
Dengan `--on-conflict`, semua bentrok ditangani sesuai flag. Tanpa terminal dan tanpa flag, default-nya `skip`.
Memilih `skip` untuk file instruksi membuat file harness tetap utuh. Pilihan ini tidak disimpan, jadi pertanyaannya muncul lagi di sync berikutnya.

## Menambah skill

1. Buat `skills/<kategori>/<nama>/SKILL.md`, atau `skills/<nama>/SKILL.md` untuk skill umum.
2. Kalau skill memakai script, plugin, atau variabel environment, tulis kebutuhannya di bagian `## Requirements` pada `SKILL.md`, dan daftarkan variabelnya di `.env.example` (lihat [Variabel environment](#variabel-environment)).
3. Aktifkan: `aw enable <nama> --target <harness>`.

Kategori hanya untuk mengatur repo. Harness membaca satu level folder, jadi nama skill harus unik di semua
kategori. Sync berhenti kalau ada nama ganda.

| Kategori | Isi |
|---|---|
| `ml/` | Sains ML, eval, pipeline model |
| `dev/` | Kualitas kode, test, keamanan |
| `architecture/` | System design, ADR, API |
| `business/` | Validasi produk, riset pasar, biaya |
| `agent/` | Harness, MCP, evaluasi agent |

Skill pihak ketiga disalin tanpa modifikasi dan dicatat di `skills/SOURCES.md` (sumber, commit, lisensi).

## Menambah MCP server

1. Tambahkan server ke `mcp/servers.json`. Rujuk secret dengan `${VAR}`, jangan menulis nilainya langsung.
2. Daftarkan setiap `${VAR}` di `.env.example`, lalu isi nilainya di `.env`.
3. Aktifkan: `aw enable <nama> --target <harness>`.

## Variabel environment

Setiap variabel yang dibutuhkan MCP server atau skill **wajib** dicantumkan di `.env.example`.
File ini adalah satu-satunya daftar kebutuhan secret di repo, dan di komputer baru `aw setup` menyalinnya menjadi `.env`.

Format: nama variabel tanpa nilai, dengan komentar berisi pemakainya dan cara mendapatkannya.

```sh
# MCP github: personal access token, scope repo (https://github.com/settings/tokens)
GITHUB_TOKEN=

# skill <nama-skill>: API key untuk ...
EXAMPLE_API_KEY=
```

| File | Isi | Di-commit |
|---|---|---|
| `.env.example` | Nama variabel dan keterangan, tanpa nilai | Ya |
| `.env` | Nilai sebenarnya | Tidak (`.gitignore`) |

Cara variabel sampai ke pemakainya:

- **MCP server:** `aw` membaca `.env` dan mengisi `${VAR}` di `mcp/servers.json` saat memasang server ke harness.
- **Skill:** `aw` **tidak** meneruskan `.env` ke skill. Script di dalam skill membaca variabel dari environment tempat harness berjalan, jadi variabel tersebut harus diset di environment sistem atau di konfigurasi harness. `.env.example` tetap menjadi tempat pencatatannya.

## Harness yang didukung

Syarat: harness membaca skill berformat `SKILL.md` dari satu folder (`<folder>/<skill>/SKILL.md`)
dan membaca file instruksi global berformat Markdown.

| Harness | Status | Instruksi | Skill | MCP |
|---|---|---|---|---|
| Claude Code | Teruji | `~/.claude/CLAUDE.md` | `~/.claude/skills` | `claude mcp add-json -s user` |
| Codex CLI | Terpasang, belum diuji di sesi nyata | `~/.codex/AGENTS.md` | `~/.codex/skills` | `codex mcp add` |
| OpenCode | Terpasang, belum diuji di sesi nyata | `~/.config/opencode/AGENTS.md` | `~/.config/opencode/skills` | ditulis langsung ke `~/.config/opencode/opencode.json(c)` (bagian `mcp.servers`), bukan lewat CLI |

### Menambah harness

1. Pastikan harness memenuhi syarat di atas. Ambil path dari dokumentasi resmi harness.
2. Tambahkan entri di `targets.json`.
3. Kalau CLI MCP-nya berbeda dari `claude` atau `codex`, tambahkan driver di `MCP_DRIVERS` dan cabang baru di `sync_mcp()` pada `scripts/sync.py`. Kalau harness tidak mendukung MCP, kosongkan `mcp`.
4. Jalankan `aw init <harness> --dry-run`, lalu `aw init <harness>`.
5. Buka sesi baru di harness dan pastikan skill terbaca.

## Siapa boleh mengubah apa

Aturan ini tertulis di `AGENTS.md` bagian *Updating these instructions*, sehingga ikut terbaca oleh agent di setiap harness.

| Yang diubah | Oleh agent | Catatan |
|---|---|---|
| Folder harness (`~/.claude`, `~/.codex`): skill, MCP, settings | Boleh langsung, tanpa bertanya | Keadaan dinamis milik harness |
| File instruksi harness (`~/.claude/CLAUDE.md`, `~/.codex/AGENTS.md`) | Boleh, setelah usulannya disetujui pemilik | Agent merangkum usulan perubahan setelah menerima beberapa koreksi atau preferensi baru |
| Isi repo (`AGENTS.md`, skill, `mcp/`, `targets.json`, script) | Hanya atas permintaan eksplisit pemilik | Pemilik yang memutuskan perubahan mana yang masuk repo |
| `enabled.json` dan pemasangan ke harness (`aw`, `init`, `enable`, `disable`) | Boleh langsung, tanpa bertanya | `enabled.json` adalah keadaan dinamis tiap harness, bukan konfigurasi yang dikurasi |

Aturan ini adalah instruksi perilaku, bukan pengaman teknis.

## Lisensi pihak ketiga

Skill dari [affaan-m/ECC](https://github.com/affaan-m/ECC) dilisensikan MIT. Lihat `skills/LICENSE-ECC.txt` dan `skills/SOURCES.md`.
