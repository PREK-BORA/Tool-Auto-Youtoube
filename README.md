# BBK Studio — ប្រព័ន្ធផលិតវីដេអូអប់រំ YouTube ដោយ AI (ភាសាខ្មែរ)

ប្រព័ន្ធផលិតវីដេអូអប់រំបច្ចេកវិទ្យា (IT, AI, Cybersecurity, ជំនាញឌីជីថល) ជាភាសាខ្មែរ សម្រាប់ឆានែល **BBK Studio** ដោយផ្តោតលើកម្មវិធីឥតគិតថ្លៃ (Free-first), ដំណើរការលើម៉ាស៊ីនផ្ទាល់ (Local-first) និងមានការត្រួតពិនិត្យអនុម័តដោយមនុស្សគ្រប់ជំហានសំខាន់ៗ (Human-in-the-Loop)។

---

## ទីតាំងឯកសារសំខាន់ៗ
* **កូដគម្រោង៖** `C:\Users\TUF\Desktop\Auto Youtoube`
* **ទិន្នន័យធំៗ វីដេអូ ម៉ូដែល AI និង Backup៖** `D:\BBK-Studio-Data`
* **មូលដ្ឋានទិន្នន័យ SQLite (ក្រោយការអនុម័ត)៖** `D:\BBK-Studio-Data\database\bbk_studio.db`

## ស្ថានភាពបច្ចុប្បន្ន
* **រួចរាល់ និងបានតេស្តជោគជ័យ៖**
  * គំរូសំឡេងខ្មែរ 4 ឈុត + សំឡេងរួម + Subtitle `.srt` ពេលវេលាពិត (`sample_video_01/generate_audio.py`)
  * គំរូ Stickman Animation 5 វិនាទី 1920×1080 30 FPS ជាមួយ `Noto Sans Khmer` (`sample_video_01/render_test_5s.py`)
  * គ្រឹះ `config/`, `src/core/`, ឯកសារ Migration SQLite និងឯកសារណែនាំ (Upgrade 1 — Substep A)
* **កំពុងរង់ចាំការអនុម័ត៖** បង្កើតមូលដ្ឋានទិន្នន័យ SQLite ពិតប្រាកដ (Substep B) និងបន្តទៅ Upgrade 2 (Render វីដេអូពហុឈុតពេញលេញ)។

## ឯកសារណែនាំទាំងអស់
* [PROJECT_PLAN.md](PROJECT_PLAN.md) — ផែនការអភិវឌ្ឍតាមដំណាក់កាល
* [SYSTEM_ARCHITECTURE.md](SYSTEM_ARCHITECTURE.md) — ស្ថាបត្យកម្មប្រព័ន្ធ
* [SECURITY.md](SECURITY.md) — គោលការណ៍សុវត្ថិភាព និងការការពារសំឡេង/API Keys
* [COST_ESTIMATION.md](COST_ESTIMATION.md) — ការប៉ាន់ស្មានថ្លៃដើម (Free vs Paid)
* [TESTING_REPORT.md](TESTING_REPORT.md) — កំណត់ត្រាលទ្ធផលតេស្តពិតប្រាកដ
* [CHANGELOG.md](CHANGELOG.md) — កំណត់ត្រាការផ្លាស់ប្តូរ
* [docs/INSTALLATION_GUIDE_KH.md](docs/INSTALLATION_GUIDE_KH.md) — ការណែនាំដំឡើងជាភាសាខ្មែរ
* [docs/USER_GUIDE_KH.md](docs/USER_GUIDE_KH.md) — ការណែនាំប្រើប្រាស់ជាភាសាខ្មែរ
* [docs/API_SETUP_GUIDE_KH.md](docs/API_SETUP_GUIDE_KH.md) — ការណែនាំភ្ជាប់ YouTube API (ដំណាក់កាលក្រោយ)
