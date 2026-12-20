# PROJECT_PLAN — ផែនការអភិវឌ្ឍ BBK Studio

## គោលដៅចម្បង
កសាងប្រព័ន្ធផលិតវីដេអូអប់រំ Stickman ភាសាខ្មែរកម្រិត Full HD 1080p ដោយប្រើ Python + SQLite + SVG Motion Graphics + FFmpeg សម្រាប់កុំព្យូទ័រ RAM 16 GB និង RTX 2050 (4 GB VRAM) ដោយមានការអនុម័តពីម្ចាស់ឆានែលគ្រប់ដំណាក់កាលសំខាន់ៗ។

## ផែនការតាមដំណាក់កាល (Upgrade Roadmap)
1. **Sample Prototype (បានបញ្ចប់ជំហាន 1–3)៖**
   * បង្កើត `.venv`, ដំឡើង `playwright`, `imageio-ffmpeg`, `edge-tts`
   * តេស្តសំឡេងខ្មែរ 4 ឈុត + `.srt` ពេលវេលាពិត (`43.96s`)
   * តេស្ត Stickman Animation 5 វិនាទី `1920x1080 30fps` និងផ្ទៀងផ្ទាត់ `Noto Sans Khmer`
2. **Upgrade 1 — Foundation & SQLite (កំពុងដំណើរការ)៖**
   * **Substep A (រួចរាល់)៖** Backup ទៅ Drive `D:\`, `git init`, `.gitignore`, `.env.example`, `config/`, `src/core/`, SQLite Schema + Migration Script, និង Documentation។
   * **Substep B (រង់ចាំអនុម័ត)៖** បង្កើត `D:\BBK-Studio-Data\database\bbk_studio.db` និងរត់ Migration `001_initial_schema.sql`។
3. **Upgrade 2 — Multi-Scene Stickman Video Engine (Modules D, E, F)៖**
   * ពង្រីកម៉ាស៊ីន SVG ទៅជាពហុឈុត (Intro, Digital Brain, Examples, Conclusion) + Render វីដេអូ **Sample Video 01 ពេញលេញ**។
4. **Upgrade 3 — Local AI Research & Khmer Script (Modules A, B)៖**
   * តេស្តម៉ូដែល Ollama តូចៗ (វាស់ RAM/GPU) + បង្កើត Module ស្រាវជ្រាវ និងសរសេរ Script ខ្មែរ + ចំណុច Approve។
5. **Upgrade 4 — Personal Voice Engine (Module C)៖**
   * បន្ថែមជម្រើសសំឡេង (`edge_tts` / សំឡេងថតផ្ទាល់ `.wav` / ឬ `VoxPocket-TTS-Khmer` ក្នុង Python 3.12 `.venv_voice` ដាច់ដោយឡែក)។
6. **Upgrade 5 — Thumbnail, YouTube SEO & Local Dashboard (Module G + UI)៖**
   * បង្កើត Thumbnail 16:9 ស្វ័យប្រវត្តិ, Metadata SEO, និង Web Dashboard សម្រាប់តាមដាន និងចុច Approve។
7. **Upgrade 6 — YouTube OAuth Upload & Analytics (Modules H, I)៖**
   * ភ្ជាប់ YouTube Data API v3 (Upload ជា **Private** ជាមុនជានិច្ច) + របាយការណ៍ Analytics ជាភាសាខ្មែរ។
