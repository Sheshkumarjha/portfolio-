# Shesh Kumar Jha · Python Backend Portfolio

## Windows par start kaise karein

1. ZIP ko extract karke **SheshPortfolio** folder kholein. Python 3.12 recommended hai. Pehli baar packages install karne ke liye internet chahiye.
2. **Start_Windows.bat** par double-click karein. Ya isi folder ke terminal mein `py -3 start.py` chalayein. Agar Python launcher available nahi hai toh `python start.py` use karein.
3. Pehli baar username, email aur password enter karein. Password type karte waqt characters dikhai nahi denge. Koi default admin password nahi hai.
4. Terminal khula rakhein. [Portfolio](http://127.0.0.1:8000/) aur [Django Admin](http://127.0.0.1:8000/admin/) apne browser mein open karein. Band karne ke liye Ctrl+C dabayein.
5. Agli baar bhi wahi launcher use karein. Aapka data local SQLite file mein rahega.

macOS ya Linux par project folder se `python3 start.py` chalayein. Launcher local virtual environment banata hai aur migrations apply karta hai. Public deployment ke liye neeche diye gaye alag steps dekhein.

## Bina code change kiye content update karein

Admin mein login karke neeche ka section choose karein. Changes dekhne ke liye website refresh karein.

| Admin section | Kya karein |
| --- | --- |
| Projects | **Add project** mein title, summary, comma-separated skills aur illustration choose karein. Challenge, solution, example, GitHub aur demo link optional hain. **Published** tick karke Save karein. |
| Blog posts | Topic, title, summary aur body likhein. Blank line se paragraphs alag karein. Code snippet optional hai. **Published** tick karein aur Save karein. |
| Certifications | Course, issuer, optional date, verification URL aur public certificate PDF ya image upload karein. Published tick karein. |
| Résumés | **Add résumé** mein ek label aur maximum 5 MB ki password-free PDF dein. Published tick karke save karein. Latest published PDF hero button se download hogi. |
| Contact messages | Visitor ka message padhein. Reply karne ke baad **Handled** tick karein. Email delivery status bhi yahin milega. |

**Position** mein chhota number pehle aata hai. Draft ke liye Published untick rakhein. Latest PDF ko unpublish karne se pichhli published copy wapas aa jayegi. Sabhi PDFs unpublish karne par website ka built-in printable résumé dikhega. Original application PDF is package mein include nahi ki gayi hai. Apni public PDF se personal details check karke hi upload karein.

## API demo kaise dikhayein

**API demo** section mein `FastAPI` search karke **Run request** dabayein. Shuruaati data mein 2 projects milenge. `Qdrant` par 1 aur `NoMatchingSkill` par 0 results milenge. **Show all projects** se poori published list dikhegi. **Open JSON** se browser mein raw response dekh sakte hain.

- [All published projects](http://127.0.0.1:8000/api/projects/)
- [Search for FastAPI](http://127.0.0.1:8000/api/projects/?q=FastAPI)

Search title, summary aur technologies ko check karta hai. Query maximum 80 characters ki hai. Draft projects, email addresses aur contact messages is API mein nahi aate.

## Contact form aur email

Default setup mein message **Contact messages** mein save hota hai. Actual notification ke liye apne SMTP provider ki details use karein.

1. Project folder mein `.env.example` ki copy banakar uska naam `.env` rakhein.
2. `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD` aur `DEFAULT_FROM_EMAIL` provider ke according fill karein. Provider se mile SMTP credentials use karein. Receiver `CONTACT_TO` mein hai. Sender provider par authorized hona chahiye.
3. STARTTLS ke liye aam taur par port 587, `EMAIL_USE_TLS=1` aur `EMAIL_USE_SSL=0` use hote hain. Agar provider implicit TLS maangta hai toh uske port ke saath TLS ko 0 aur SSL ko 1 karein.
4. Server restart karein. Apne address se ek test enquiry bhejein. Admin mein **Email accepted** ka matlab SMTP backend ne notification accept kiya. Inbox delivery alag se check karein.
5. Agar **Saved only** ya **Delivery failed** dikhe, settings verify karein. Message select karke **Retry unsent notifications** action chala sakte hain. Notification ka Reply-To visitor ka validated email hai.

Credentials, private PDFs, SQLite database aur development key ko GitHub par upload na karein. Form mein CSRF validation, ek hidden spam field aur har IP ke liye har 10 minute mein 5 accepted submissions ki local limit hai. Multiple workers ya proxy ke saath production mein gateway par bhi per-client limits configure karein. Local cache har process ka alag hota hai.

## Offline preview

`Portfolio_Preview.html` ko seedha Chrome mein open kar sakte hain. Theme, projects, articles, sample search aur printable résumé offline kaam karte hain. Contact button email draft kholta hai. Live API, admin login, uploaded PDF aur message storage Django app mein milte hain.

Offline preview ek snapshot hai. Admin mein edits ke baad naya snapshot banane ke liye project folder mein ye command chalayein. Ye existing preview ko replace karegi.

```powershell
.\.venv\Scripts\python.exe manage.py export_preview
```

Uploaded certificate PDFs aur images live site par `/media/` se serve hote hain. Offline preview banate waqt published certificate files HTML mein embed hote hain. Production hosting par `MEDIA_ROOT` ko persistent storage par rakhein aur `MEDIA_URL` ko serve karne ke liye web server ya storage configure karein; embedded PDFs ke liye media response par `X-Frame-Options: SAMEORIGIN` allow karein.

## Commands aur troubleshooting

Agar 8000 port busy hai toh launcher ko Ctrl+C se band karke ye command chalayein. Browser URL mein bhi 8001 use karein.

```powershell
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8001
```

Password reset ke liye apna actual username use karein.

```powershell
.\.venv\Scripts\python.exe manage.py changepassword YOUR_USERNAME
```

Agar aap manual setup prefer karte hain toh project folder se ye commands chala sakte hain.

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py createsuperuser
.\.venv\Scripts\python.exe manage.py runserver
```

Tests run karne ke liye `.\.venv\Scripts\python.exe manage.py test` use karein. Tests isolated database aur in-memory email backend use karte hain.

## Public hosting

Local address aapke computer par chalta hai. Full version ko Python WSGI hosting, persistent database aur HTTPS chahiye. Static hosting par offline HTML preview share kar sakte hain. Usmein Django Admin aur server-side features nahi chalenge.

Public karne se pehle apni profile photo, email, project descriptions, articles aur verification link review karein. Company ka private code, logs aur customer records public na karein. Is project mein local demo ke liye SQLite hai. Production mein PostgreSQL ke liye `production.txt` install karein, aur `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST`, `POSTGRES_PORT`, `POSTGRES_SSLMODE` configure karein. Naye database par migration se starter content aata hai. Local changes aur admin accounts apne aap transfer nahi hote.

Apne host ke environment mein `DEBUG=0`, unique long random `SECRET_KEY`, exact hostname wala `ALLOWED_HOSTS` aur zaroorat ho toh HTTPS origin wala `CSRF_TRUSTED_ORIGINS` set karein. `TRUST_HTTPS_PROXY=1` sirf tab use karein jab trusted proxy incoming forwarding header ko remove karke khud HTTPS value set karta ho. Static assets WhiteNoise serve karta hai. Database ka regular backup rakhein aur outdated contact messages delete karein.

Django ke deployment check mein subdomains aur preload ke liye HSTS warnings W005 aur W021 aa sakti hain. Ye options default mein band hain. Apne domain aur sabhi subdomains ki HTTPS support verify karke hi in settings par decision lein.

Linux host par build aur release ke liye ye commands chalayein.

```bash
python -m pip install -r production.txt
python manage.py collectstatic --noinput
python manage.py migrate --noinput
python manage.py check --deploy
```

Server console par ek baar `python manage.py createsuperuser` chalayein. App ko start karne ke liye Gunicorn use kar sakte hain.

```bash
gunicorn config.wsgi:application --bind "0.0.0.0:${PORT:-8000}"
```

[Django deployment guide](https://docs.djangoproject.com/en/5.2/howto/deployment/checklist/) aur [email configuration](https://docs.djangoproject.com/en/5.2/topics/email/) host setup ke waqt useful rahenge.

## Code map

- `config/settings.py` mein database, email aur environment settings hain.
- `showcase/models.py`, `admin.py` aur `forms.py` content management aur validation handle karte hain.
- `showcase/views.py` mein home page, API, PDF aur contact endpoints hain.
- `showcase/templates/showcase/` mein portfolio ka HTML aur built-in résumé hai.
- `showcase/static/showcase/` mein photo, CSS aur JavaScript hain.
- `showcase/migrations/0002_portfolio_content.py` mein starter projects, articles aur certificates hain. Data update karne ke liye admin use karein.
