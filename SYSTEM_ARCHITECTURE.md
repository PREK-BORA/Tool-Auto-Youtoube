# SYSTEM_ARCHITECTURE — ស្ថាបត្យកម្មប្រព័ន្ធ BBK Studio

## គោលការណ៍រចនា (Design Principles)
1. **បំបែកកូដ និងទិន្នន័យធំៗ៖**
   * កូដគម្រោងស្ថិតនៅ `C:\Users\TUF\Desktop\Auto Youtoube` (ស្រាល, គ្រប់គ្រងដោយ Git)។
   * ទិន្នន័យធំៗ (SQLite DB, ម៉ូដែល AI, សំឡេង, រូបភាព, វីដេអូ Render, Backups) ស្ថិតនៅ `D:\BBK-Studio-Data` (ទំនេរ ~454 GB)។
2. **ដំណើរការម្តងមួយជំហាន (Sequential Low-RAM Pipeline)៖**
   * រចនាឡើងសម្រាប់កុំព្យូទ័រ RAM 16 GB និង RTX 2050 (4 GB VRAM) — មិនបើក AI ច្រើនក្នុងពេលតែមួយឡើយ។
3. **គំនូរជីវចល SVG ស្រាល + Microsoft Edge + FFmpeg Pipe៖**
   * ប្រើ HTML5/SVG + `Noto Sans Khmer` render តាម Microsoft Edge (Playwright) រួចបញ្ជូន PNG Frame ផ្ទាល់ចូល FFmpeg (`libx264`, `yuv420p`, 1920×1080, 30fps) ដើម្បីកុំឱ្យពេញថាសរឹង និងធានាអក្សរខ្មែរមិនបែកជើង។
4. **ការអនុម័តដោយមនុស្ស (Human-in-the-Loop)៖**
   * រាល់គម្រោងត្រូវឆ្លងកាត់តារាង `approvals` ក្នុង SQLite (ប្រធានបទ → អត្ថបទខ្មែរ → សំឡេង/រូបភាព → វីដេអូចុងក្រោយ → ការបង្ហោះ YouTube)។

## រចនាសម្ព័ន្ធ Module ទាំង ៩
* `src/core/` — Config Loader, SQLite Database & Migrations
* `Module A` — Topic Research Agent
* `Module B` — Khmer Script & Scene Planner Agent (Ollama Local)
* `Module C` — Voice Engine (`edge_tts` / Local Recording / Optional `VoxPocket-TTS-Khmer` ក្នុង `.venv_voice`)
* `Module D` — Stickman SVG & Motion Graphics Engine
* `Module E` — Khmer Subtitle Engine (`.srt` / `.ass` ពេលវេលាពិត)
* `Module F` — FFmpeg Video Assembly & Verification
* `Module G` — Thumbnail 16:9 & YouTube SEO Generator
* `Module H` — YouTube Data API v3 Upload (Private-first)
* `Module I` — YouTube Analytics & Khmer Report
