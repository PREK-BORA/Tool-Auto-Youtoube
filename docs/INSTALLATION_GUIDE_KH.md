# ការណែនាំដំឡើងកម្មវិធី BBK Studio (INSTALLATION_GUIDE_KH)

## ១. តម្រូវការប្រព័ន្ធ (បានផ្ទៀងផ្ទាត់លើម៉ាស៊ីនអ្នក)
* Windows 64-bit, RAM 16 GB, Drive `D:\` ទំនេរ (>50 GB ណែនាំ)
* Python `3.13.5` (មានស្រាប់) + Microsoft Edge (មានស្រាប់) + Font `Noto Sans Khmer` (មានស្រាប់)

## ២. បរិស្ថាន Python បច្ចុប្បន្ន (`.venv`)
បរិស្ថាន `.venv` ត្រូវបានដំឡើងរួចរាល់ក្នុង `C:\Users\TUF\Desktop\Auto Youtoube\.venv` ជាមួយ Library ៣៖
* `playwright==1.66.1`
* `imageio-ffmpeg==0.8.2`
* `edge-tts==7.4.2`

## ៣. ការត្រួតពិនិត្យស្ថានភាពគ្រឹះ (Read-Only Test)
```powershell
& "C:\Users\TUF\Desktop\Auto Youtoube\.venv\Scripts\python.exe" -m unittest tests\test_upgrade1_foundation.py -v
```
*(Command នេះតេស្តតែ Config និង SQLite ក្នុង RAM (`:memory:`) ប៉ុណ្ណោះ មិនបង្កើត ឬកែឯកសារ Database ពិតឡើយ។)*

## ៤. ការបង្កើតមូលដ្ឋានទិន្នន័យ SQLite (រត់តែក្រោយអ្នកអនុម័ត Substep B)
* **ពិនិត្យមុន (Dry-Run មិនកែអ្វីទេ)៖**
  ```powershell
  & "C:\Users\TUF\Desktop\Auto Youtoube\.venv\Scripts\python.exe" -m src.core.database
  ```
* **បង្កើត DB ពិត (ក្រោយអនុម័ត)៖**
  ```powershell
  & "C:\Users\TUF\Desktop\Auto Youtoube\.venv\Scripts\python.exe" -m src.core.database --apply
  ```
