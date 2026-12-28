import html
import re
from django.conf import settings
from django.db import migrations

LINKS = [
    ("Django Web Development", "GeeksforGeeks", "https://www.geeksforgeeks.org/certificate/1553366e3eff8c055eaa4eff837b2a99"),
    ("LinkedIn Learning Certificate 1", "LinkedIn Learning", "https://www.linkedin.com/learning/certificates/ff80a28244382c21e578c56e5e75593423b094a19fb452ca16b9d025dfe2100a"),
    ("LinkedIn Learning Certificate 2", "LinkedIn Learning", "https://www.linkedin.com/learning/certificates/ac1eab3c0173db5a0548b844df53ac7c7a56e21f783a0acbecc10f47a755646f"),
]

SKILLS = [
    ("Programming languages", "Python, SQL, Object-Oriented Programming (OOP)"),
    ("Backend development", "Django, Django REST Framework (DRF), FastAPI, Flask, REST APIs"),
    ("API development and security", "JWT, OTP verification, role-based access control, Postman, Swagger, OpenAPI"),
    ("Databases and ORM", "PostgreSQL, MySQL, SQL Server, MongoDB, Django ORM, indexing, stored procedures"),
    ("Web scraping and automation", "Playwright, Selenium, Scrapy, XPath, web crawling, ETL"),
    ("Background tasks", "Celery, Ray, asynchronous programming, parallel processing"),
    ("Search", "Qdrant, ChromaDB, LangChain, sentence embeddings, semantic search"),
    ("Document processing and storage", "PyMuPDF, PDF and DOCX extraction, MinIO, Parquet, IMAP"),
    ("Development and deployment", "Docker, Docker Compose, Git, GitHub, Linux, staging and production support"),
    ("Currently learning", "Machine learning, deep learning, natural language processing, generative AI, agentic AI"),
]

JOBS = [
    ("Python Backend Developer", "Ahom Technology Pvt. Ltd.", "Jul 2025 – Present",
     "I build and deploy Python APIs, work with SQL databases, and troubleshoot production crawlers. I also helped migrate crawlers from Selenium to Playwright and verified the records they extracted."),
    ("Python Developer Trainee", "Ahom Technology Pvt. Ltd.", "Sep 2024 – Jun 2025",
     "I developed Django REST Framework endpoints, integrated third-party APIs, and worked on database schemas and SQL queries."),
]


def text(value):
    return " ".join(html.unescape(re.sub(r"<[^>]+>", "", value)).split())


def populate(apps, schema_editor):
    db = schema_editor.connection.alias
    def rows(model):
        return apps.get_model("portfolio_editor",model).objects.using(db)
    folder=settings.BASE_DIR/"showcase"/"templates"/"showcase"
    file=folder/"experience.html"
    old=file.read_text(encoding="utf-8-sig") if file.is_file() else ""
    skills=[(text(a),text(b)) for a,b in re.findall(r"<dt[^>]*>(.*?)</dt>\s*<dd[^>]*>(.*?)</dd>",old,re.S|re.I)
            if text(a) and text(b) and "{{" not in a+b and len(text(a))<=130]
    if [a for a,b in skills] in (["Backend development","Data and search","Automation and deployment"],
                                  ["Backend development","Data and search","Automation and deployment","Currently learning"]):
        if skills[0][1]=="Python, Django, Django REST Framework, FastAPI, Flask, JWT, OpenAPI" and skills[1][1]=="SQL, PostgreSQL, MySQL, SQL Server, Qdrant, MinIO" and skills[2][1]=="Playwright, Selenium, Scrapy, XPath, Ray, Docker, Linux, Git" and (len(skills)==3 or skills[-1]==SKILLS[-1]):
            skills=SKILLS
    for i,(title,values) in enumerate(skills or SKILLS,1):
        rows("Skill").create(title=title,skills=values,position=i*10,published=True)
    work=[]
    for role,meta,body in re.findall(r'<div class="entry">\s*<h3>(.*?)</h3>\s*<div class="meta">(.*?)</div>\s*<p>(.*?)</p>',old,re.S):
        if "·" in meta and "{{" not in role+meta+body:
            org,dates=map(str.strip,text(meta).split("·",1))
            work.append((text(role),org,dates,text(body)))
    for i,(title,org,dates,body) in enumerate(work or JOBS,1):
        rows("Experience").create(title=title,organization=org,dates=dates,description=body,position=i*10,published=True)
    rows("Education").create(title="Master of Computer Applications (MCA)",institution="Galgotias University",
                             dates="Aug 2021 – Aug 2023",details="CGPA 8.51/10",published=True)
    profile=rows("Profile").create(pk=1)
    hero=folder/"index.html"
    if hero.is_file():
        original=hero.read_text(encoding="utf-8-sig")
        match=re.search(r'<h1[^>]*id="intro-title"[^>]*>(.*?)<span>(.*?)</span>\s*</h1>\s*<p>(.*?)</p>',original,re.S)
        if match and "{{" not in match[0]:
            title,accent,bio=map(text,match.groups())
            if len(title)<=80 and len(accent)<=70 and len(bio)<=700:
                profile.title=title
                profile.accent=accent.rstrip(".")
                profile.description=bio
                profile.save(using=db)
    certs=apps.get_model("showcase","Certificate").objects.using(db)
    for i,(title,issuer,url) in enumerate(LINKS,1):
        if certs.filter(credential_url__in=[url,url+"/"]).exists():
            continue
        match=certs.filter(title__iexact=title,issuer__iexact=issuer,credential_url="").first()
        if match:
            match.credential_url=url
            match.save(using=db,update_fields=["credential_url"])
        else:
            certs.create(title=title,issuer=issuer,credential_url=url,published=True,position=i)


class Migration(migrations.Migration):
    dependencies=[("portfolio_editor","0001_initial")]
    operations=[migrations.RunPython(populate,migrations.RunPython.noop)]
