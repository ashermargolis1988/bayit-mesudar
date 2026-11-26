# הבית המסודר — גרסת Python ללמידה

זהו פרויקט מקומי ונפרד מהאתר החי. הוא כולל:

- שרת FastAPI עם תיעוד אוטומטי
- מסד נתונים SQLite מקומי
- יצירה, הצגה, עריכה, השלמה ומחיקה של משימות
- ממשק עברי פשוט שאפשר להרחיב
- הגדרת Debug מוכנה ל-VS Code

## הפעלה ראשונה ב-Windows

פתחו Terminal בתוך תיקיית הפרויקט והריצו:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```

פתחו בדפדפן:

- האפליקציה: http://127.0.0.1:8000
- תיעוד ה-API: http://127.0.0.1:8000/docs

אפשר גם ללחוץ F5 ב-VS Code לאחר התקנת החבילות.

## מבנה הפרויקט

```text
bayit-mesudar-python/
├── app/
│   ├── api/
│   │   ├── auth.py           # הרשמה, כניסה, יציאה וזהות נוכחית
│   │   └── tasks.py          # endpoints של משימות
│   ├── repositories/
│   │   ├── sessions.py       # שמירה וביטול של התחברויות
│   │   ├── tasks.py          # שאילתות משימות
│   │   └── users.py          # שאילתות משתמשים
│   ├── services/
│   │   ├── auth.py           # אימות סיסמאות וניהול התחברויות
│   │   ├── tasks.py          # כללים עסקיים של משימות
│   │   └── users.py          # כללים עסקיים של משתמשים
│   ├── database.py           # חיבור SQLite ויצירת הטבלאות
│   ├── main.py               # הרכבת אפליקציית FastAPI
│   ├── schemas.py            # מודלי קלט ופלט של Pydantic
│   └── security.py           # גיבוב ואימות סיסמאות
├── data/
│   └── .gitkeep              # מיקום מסד הנתונים המקומי
├── docs/
│   ├── DATA_MODEL.md         # מודל הנתונים והחלטות API
│   ├── ROADMAP.md            # מפת הפיתוח
│   └── THREAT_MODEL.md       # מדיניות סיסמאות ואיומים
├── static/
│   ├── app.js                # לוגיקת הממשק בדפדפן
│   ├── index.html            # עמוד האפליקציה
│   └── styles.css            # עיצוב ו־RTL
├── tests/
│   ├── conftest.py           # fixtures ומסד בדיקות מבודד
│   ├── test_api.py           # בדיקות API של משימות ובריאות
│   ├── test_auth.py          # בדיקות API לאימות ול־Session
│   ├── test_security.py      # בדיקות גיבוב ואימות סיסמאות
│   └── test_users.py         # בדיקות שכבות המשתמשים
├── README.md
└── requirements.txt
```

## זרימת הפעולות

```mermaid
flowchart TD
    Client["דפדפן או לקוח API"] --> Main["FastAPI"]
    Main --> Tasks["API משימות"]
    Tasks --> TaskService["שירות משימות"]
    TaskService --> TaskRepo["מאגר משימות"]
    TaskRepo --> DB[("SQLite")]
    Main --> Auth["API הרשמה, כניסה, יציאה וזהות"]
    Auth --> AuthService["שירות אימות"]
    AuthService --> Security["גיבוב ואימות סיסמאות"]
    AuthService --> Repos["מאגרי משתמשים והתחברויות"]
    Repos --> DB
    Auth -->|"תשובה ועוגיית Session לפי הפעולה"| Client
```

### כלל תחזוקת התרשימים

- בכל הוספה, הסרה או העברה של תיקייה או קובץ מרכזי, יש לעדכן את עץ הפרויקט באותו שינוי.
- בכל שינוי במסלול בקשה, באחריות שכבה או בזרימת הרשמה, כניסה ו־Session, יש לעדכן את תרשים הזרימה באותו שינוי.
- סקירת שני התרשימים היא חלק מהגדרת הסיום של כל משימה ו־Pull Request.

## מה מפתחים עכשיו

ב־`/docs` אפשר לבדוק את `POST /api/auth/register`, ‏`POST /api/auth/login`, ‏`GET /api/auth/me` ו־`POST /api/auth/logout`. הרשמה וכניסה מנפיקות עוגיית `HttpOnly` לשבעה ימים. בפריסה עם HTTPS מאחורי פרוקסי אפשר להגדיר `BAYIT_SECURE_COOKIES=1` כדי לחייב עוגייה מאובטחת. מסכי התחברות והגנה על פעולות המשימות מתוכננים להמשך.

לסדר העבודה המלא: [docs/ROADMAP.md](docs/ROADMAP.md)

אפשר לשנות את משך ההתחברות באמצעות `BAYIT_SESSION_SECONDS` (ברירת מחדל: 604800). ה־Session נשמר בשרת והדפדפן שומר את העוגייה. רשומות שפג תוקפן נדחות מיד וניקוי הרשומות יתווסף בהמשך. לפני פריסה ציבורית נדרשת הגנת CSRF לפעולות משנות מצב גם עם `SameSite=Lax`.

> חשוב: הנתונים מהאתר החי לא הועתקו לגרסה הזו. היא מתחילה עם נתוני דוגמה מקומיים כדי שתוכל ללמוד ולשנות בבטחה.
