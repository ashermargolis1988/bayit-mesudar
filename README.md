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
│   │   ├── users.py          # רשימת משתמשים פעילים למשתמשים מחוברים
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
│   ├── e2e/                  # תרחישי דפדפן ב־Playwright
│   ├── smoke_image.py        # בדיקת HTTP של image רצה
│   ├── test_api.py           # בדיקות API של משימות ובריאות
│   ├── test_api_contracts.py # חוזי HTTP, עוגיות ו־OpenAPI
│   ├── test_auth.py          # בדיקות API לאימות ול־Session
│   ├── test_security.py      # בדיקות גיבוב ואימות סיסמאות
│   └── test_users.py         # בדיקות שכבות המשתמשים
├── .github/workflows/ci.yml  # בדיקות ובניית image ב־GitHub Actions
├── Dockerfile
├── compose.yaml
├── README.md
├── pyproject.toml            # הגדרות וקטגוריות Pytest
├── requirements-runtime.txt # תלויות להרצת השרת
├── requirements.txt         # תלויות פיתוח ובדיקות API
└── requirements-e2e.txt     # תלויות אופציונליות לבדיקות דפדפן
```

## זרימת הפעולות

```mermaid
flowchart TD
    Client["דפדפן או לקוח API"] --> Main["FastAPI"]
    Main --> Access["אימות Session למרחב המשותף"]
    Access --> Tasks["API משימות"]
    Access --> Users["API רשימת משתמשים"]
    Users --> Repos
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

## הרצת בדיקות

אחרי התקנת `requirements.txt`, מריצים את אותן הפקודות ב־Windows וב־CI:

```text
python -m pytest -c pyproject.toml -m unit
python -m pytest -c pyproject.toml -m "unit or api"
```

הפקודות מריצות בדיקות יחידה ואת הסוויטה המהירה ללא דפדפן. לסינון בדיקות האינטגרציה בלבד משתמשים ב־`-m api`.

בדיקות אינטגרציה משתמשות ב־SQLite זמני ונפרד לכל בדיקה. ה־fixtures המשותפים מספקים אפליקציה חדשה, לקוח HTTP והרשמה שמנפיקה Session אמיתי.

### בדיקות דפדפן

```text
python -m pip install -r requirements-e2e.txt
python -m playwright install chromium
python -m pytest -c pyproject.toml -m e2e --tracing retain-on-failure --screenshot only-on-failure --video retain-on-failure
```

ברירת המחדל מריצה שרת על פורט פנוי עם מסד זמני. אפשר להגדיר `BAYIT_E2E_BASE_URL` או להעביר `--base-url` כדי להריץ מול שרת בדיקות. הבדיקות יוצרות בו חשבונות דמה, לכן יש להשתמש בסביבה זמנית שמיועדת לבדיקות. הקבצים מכשל נשמרים ב־`test-results/`.

### Docker ו־CI

```text
docker compose up --build -d
python tests/smoke_image.py http://127.0.0.1:8000
docker compose down
```

Compose מפרסם את השרת בממשק המקומי ושומר את SQLite ב־volume בשם `bayit-data`. אפשר לשנות את הפורט עם `BAYIT_PORT` ואת נתיב מסד SQLite בהרצה ישירה עם `BAYIT_DB_PATH`. הנתיב `/health/live` בודק שהשרת מגיב והנתיב `/health/ready` בודק גם גישה לטבלאות.

GitHub Actions מריץ בדיקות יחידה ו־API, בונה image ומריץ נגדה smoke ו־Chromium בכל PR ועדכון של `main`. הרצה שבועית בודקת גם Firefox ו־WebKit. אפשר להפעיל אותה גם ידנית על ידי בחירה ב־`compatibility` במסך Run workflow. בהרצה ירוקה על `main` ה־image שנבדקה נשמרת כ־artifact לפי SHA למשך שבעה ימים.

## מה מפתחים עכשיו

אפשר להירשם ולהתחבר ישירות בדף הבית, ואז לנהל משימות ולבחור אחראי. הרשמה וכניסה מנפיקות עוגיית `HttpOnly`. בפריסה עם HTTPS מאחורי פרוקסי אפשר להגדיר `BAYIT_SECURE_COOKIES=1` כדי לחייב עוגייה מאובטחת.

נתיבי `/api/tasks` ו־`GET /api/users` דורשים Session תקף ומחזירים `401` בלעדיו. כל משתמש מחובר יכול לראות ולנהל את כל המשימות. שדה האחראי מציין אחריות בלבד. רשימת המשתמשים כוללת מזהה ושם של משתמשים פעילים. הרשמה, כניסה ובדיקת בריאות זמינות לציבור. לפני פריסה ציבורית נדרשות הגנת CSRF והגבלת קצב.

לסדר העבודה המלא: [docs/ROADMAP.md](docs/ROADMAP.md)

לשיוך משימה דרך ה־API, מעבירים `assignee_id` מתוך `GET /api/users`. שליחת `null` מבטלת שיוך, והשמטת השדה בעדכון שומרת את השיוך הקיים. משימות ישנות נשארות זמינות ומתחילות ללא שיוך לחשבון.

אפשר לשנות את משך ההתחברות באמצעות `BAYIT_SESSION_SECONDS` (ברירת מחדל: 604800). ה־Session נשמר בשרת והדפדפן שומר את העוגייה. רשומות שפג תוקפן נדחות מיד וניקוי הרשומות יתווסף בהמשך. לפני פריסה ציבורית נדרשת הגנת CSRF לפעולות משנות מצב גם עם `SameSite=Lax`.

> חשוב: הנתונים מהאתר החי לא הועתקו לגרסה הזו. היא מתחילה עם נתוני דוגמה מקומיים כדי שתוכל ללמוד ולשנות בבטחה.
