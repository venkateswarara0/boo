# QSoft·Utilities

Minimal Flask app for Git & DevOps workshops.

## Run
```bash
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
flask --app app run --debug

## Folder Structure
QSoft_Utill/
├── app.py
├── requirements.txt
├── .gitignore
├── .env.example
├── README.md
├── static/
│   └── style.css
└── templates/
    ├── base.html
    ├── register.html
    ├── login.html
    ├── home.html
    ├── dashboard.html
    ├── url_shortner.html
    ├── qr_generator.html
    ├── about.html
    └── contact.html