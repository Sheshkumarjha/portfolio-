from django.db import migrations

INITIAL = {'Project': [{'title': 'RegLake Crawling Engine',
              'summary': 'I built APIs to run and monitor parallel crawls of regulatory websites and standardize '
                         'dates across languages.',
              'illustration': 'crawling',
              'stack': 'Python, Flask, Ray, Selenium, Playwright, SQL Server',
              'challenge': 'Regulators publish notices in different layouts and languages. Even when the page '
                           'loads successfully, a small change in its structure can leave a field empty.',
              'solution': 'I wrote Flask endpoints to start and monitor crawl jobs, used Ray to process records '
                          'in parallel, and connected the results to SQL Server stored procedures. I also helped '
                          'move crawlers from Selenium to Playwright.\n'
                          '\n'
                          'I check the saved HTML against the logs, test the XPath on a single record, and '
                          'compare the extracted title, link, and date with the source before verifying the '
                          'change in staging.',
              'example': 'In “Circular 2/2019, de 29 de marzo”, the first 2 belongs to the circular number. The '
                         'publication date is March 29, 2019. I separate the date phrase before formatting it as '
                         '03/29/2019.',
              'position': 10,
              'published': True},
             {'title': 'Smart Résumé Search',
              'summary': 'I built a document pipeline and a search API that matches candidate profiles to job '
                         'descriptions.',
              'illustration': 'search',
              'stack': 'FastAPI, MinIO, Qdrant, ChromaDB',
              'challenge': 'Recruiters need to compare a job description with résumés that use different wording '
                           'and arrive as PDFs or Word documents.',
              'solution': 'I built a pipeline to parse PDF and DOCX files, save documents in MinIO, and make '
                          'candidate profiles searchable through a FastAPI service. I used vector search to match '
                          'profiles by meaning.',
              'example': 'For a role involving browser automation, a résumé that describes “collecting data from '
                         'JavaScript pages with Playwright” can be relevant even if it never uses the exact words '
                         'in the job description.',
              'position': 20,
              'published': True},
             {'title': 'Carbon Footprint Tracker',
              'summary': 'I automated the extraction of utility bills from email attachments and built features '
                         'for tracking user progress.',
              'illustration': 'carbon',
              'stack': 'FastAPI, Django REST Framework, PyMuPDF, IMAP, JWT',
              'challenge': 'Utility bills arrive as email attachments. Manually transferring the details from '
                           'each bill makes it hard to keep a consistent record.',
              'solution': 'I automated the retrieval of bill attachments through IMAP and extracted PDF content '
                          'using PyMuPDF. I implemented OTP verification and role-based access, then worked on '
                          'user streaks and leaderboard rankings.',
              'example': 'When a utility bill arrives, the service retrieves its attachment and reads the PDF for '
                         'the tracker. This saves the user from copying bill details by hand.',
              'position': 30,
              'published': True}],
 'Article': [{'title': 'Why a working XPath can still return the wrong link',
              'topic': 'Web scraping',
              'summary': 'A two-row example shows why the starting point of an XPath matters when extracting a '
                         'title and a URL.',
              'body': 'A list page can have all the right anchors and still produce mismatched records. The '
                      'symptom is often subtle. The first row looks right, but every row after it repeats the '
                      'first URL.\n'
                      '\n'
                      'In lxml, an XPath starting with // searches from the document root, even if you call it on '
                      'an individual row. Starting with .// keeps the search inside that row. I select the anchor '
                      'once and read both fields from the same element.\n'
                      '\n'
                      'To reproduce the issue, try two rows with distinct links. Then remove the link from the '
                      'first row and check that the second title still has the correct URL.',
              'snippet': 'from lxml import html\n'
                         '\n'
                         "page = html.fromstring('''\n"
                         '<ul>\n'
                         '  <li><a href="/one">First notice</a></li>\n'
                         '  <li><a href="/two">Second notice</a></li>\n'
                         "</ul>''')\n"
                         '\n'
                         'for row in page.xpath("//li"):\n'
                         '    links = row.xpath(".//a[@href]")\n'
                         '    if links:\n'
                         '        link = links[0]\n'
                         '        print(link.text_content().strip(), link.get("href"))\n'
                         '\n'
                         '# First notice /one\n'
                         '# Second notice /two',
              'takeaway': 'Check the title and URL as a pair. A correct count alone can hide a broken '
                          'association.',
              'position': 10,
              'published': True},
             {'title': 'Separating a circular number from its publication date',
              'topic': 'Python',
              'summary': 'How to keep a document identifier out of a date parser when a heading contains several '
                         'numbers.',
              'body': 'Consider “Circular 2/2019, de 29 de marzo”. The first number identifies the circular. The '
                      'day is 29. Feeding the whole line to a general date parser can produce a plausible result '
                      'with the wrong day.\n'
                      '\n'
                      'For a source with a stable heading, I first extract the day, month name, and year using '
                      'the structure of the text. Then I let Python validate the date. This small example handles '
                      'the March format only. Other months need a complete mapping.',
              'snippet': 'import re\n'
                         'from datetime import date\n'
                         '\n'
                         'text = "Circular 2/2019, de 29 de marzo"\n'
                         'pattern = r"Circular\\s+\\d+/(\\d{4}),\\s*de\\s+(\\d{1,2})\\s+de\\s+marzo"\n'
                         'match = re.fullmatch(pattern, text, re.I)\n'
                         'if not match:\n'
                         '    raise ValueError("Review this heading")\n'
                         'year, day = map(int, match.groups())\n'
                         'print(date(year, 3, day).strftime("%m/%d/%Y"))\n'
                         '# 03/29/2019',
              'takeaway': 'Keep an unmatched heading available for review. Test with a circular number that '
                          'differs from its publication day.',
              'position': 20,
              'published': True},
             {'title': 'What should a search API return for zero matches?',
              'topic': 'API design',
              'summary': 'A small response contract makes it easier to distinguish empty results, invalid input, '
                         'and service failures.',
              'body': 'A successful search can find no records. In that case, I keep the JSON shape stable and '
                      'return an empty list with a count of zero. That lets the page show a useful suggestion '
                      'without treating an empty result as a failed request.\n'
                      '\n'
                      'The portfolio search accepts up to 80 characters. A longer query returns a 400 response '
                      'with an explanation. A network failure has a separate message so a visitor knows to '
                      'retry.\n'
                      '\n'
                      'You can try this in the API demo. Start with FastAPI, then search for a skill missing from '
                      'all three projects.',
              'snippet': 'GET /api/projects/?q=NoMatchingSkill\nHTTP 200\n\n{\n  "count": 0,\n  "results": []\n}',
              'takeaway': 'Cover all three cases with tests. Empty results, invalid input, and service failures '
                          'require different actions from the caller.',
              'position': 30,
              'published': True}],
 'Certificate': [{'title': 'Free DevOps Course Certification',
                  'issuer': 'Intellipaat',
                  'issued': '2026-12-22',
                  'credential_url': 'https://intellipaat.com/academy/certificate-link/?Yz0xNjU1JnU9MzIxNTQ0JmV4dD0x',
                  'position': 10,
                  'published': True},
                 {'title': 'Python Programming',
                  'issuer': 'Cisco Technologies',
                  'position': 20,
                  'published': True},
                 {'title': 'Django Backend Development',
                  'issuer': 'LinkedIn Learning',
                  'position': 30,
                  'published': True}]}

def add_content(apps, schema_editor):
    for name, rows in INITIAL.items():
        model = apps.get_model("showcase", name)
        model.objects.using(schema_editor.connection.alias).bulk_create([model(**row) for row in rows])


class Migration(migrations.Migration):
    dependencies = [("showcase", "0001_initial")]
    operations = [migrations.RunPython(add_content, migrations.RunPython.noop)]
