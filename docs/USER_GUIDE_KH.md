# ការណែនាំប្រើប្រាស់ប្រចាំថ្ងៃ BBK Studio (USER_GUIDE_KH)

## ១. របៀបរត់គំរូ Sample Video 01 ដែលមានស្រាប់
* **បង្កើតសំឡេងខ្មែរ និង Subtitle `.srt` ឡើងវិញ៖**
  ```powershell
  & "C:\Users\TUF\Desktop\Auto Youtoube\.venv\Scripts\python.exe" "C:\Users\TUF\Desktop\Auto Youtoube\sample_video_01\generate_audio.py"
  ```
* **Render វីដេអូតេស្ត 5 វិនាទី 1080p 30fps៖**
  ```powershell
  & "C:\Users\TUF\Desktop\Auto Youtoube\.venv\Scripts\python.exe" "C:\Users\TUF\Desktop\Auto Youtoube\sample_video_01\render_test_5s.py"
  ```

## ២. ទីតាំងស្វែងរកឯកសារដែលបានផលិត
* ឯកសារសំឡេង និង Subtitle៖ `D:\BBK-Studio-Data\projects\sample_01_what_is_ai\`
* វីដេអូ MP4 ចុងក្រោយ៖ `D:\BBK-Studio-Data\Video_Exports\`
* ឯកសារ Backup៖ `D:\BBK-Studio-Data\backups\`

## ៣. ការណែនាំបន្ថែម
ឯកសារនេះនឹងត្រូវបានធ្វើបច្ចុប្បន្នភាពបន្ថែមរាល់ពេលបញ្ចប់ Upgrade នីមួយៗ (Multi-Scene Render, Ollama Script, Voice Engine, Dashboard)។
