"""Time /process-cv via live API. Run while server is up."""
import time
import urllib.parse
import urllib.request

CV = """PROFESSIONAL SUMMARY
Results-driven Senior Software Engineer with 5+ years delivering scalable 
fintech systems across East Africa. Led cross-functional teams at Safaricom 
PLC and Equity Bank Kenya.

WORK EXPERIENCE

Lead Software Engineer — Equity Bank Kenya (2022–Present)
- Led a team of 6 engineers to architect and deploy a real-time mobile banking 
  platform (React Native + Node.js) on AWS, serving 1M+ customers
- Built Python ETL pipelines processing 3M+ daily M-Pesa transactions
- Designed microservices architecture using Docker and Kubernetes, reducing 
  infrastructure costs by 35%
- Mentored 3 junior developers and established Agile/Scrum sprint culture
- Collaborated with product, design, and cybersecurity teams for CBK compliance

Software Engineer — Andela Kenya (2019–2022)
- Developed RESTful APIs with Django and PostgreSQL for 4 fintech clients
- Implemented CI/CD pipelines via GitHub Actions, reducing release cycle 
  from 2 weeks to 2 days
- Delivered Flutter cross-platform mobile app (50,000 Play Store installs)

INDUSTRIAL ATTACHMENT — JKUAT ICT Department (2018)
- Built internal staff management portal using PHP and MySQL

TECHNICAL SKILLS
Python, JavaScript, TypeScript, SQL, Go
React, React Native, Flutter, Django, FastAPI, Node.js
PostgreSQL, MongoDB, Redis, Firebase, Elasticsearch
Docker, Kubernetes, AWS, GCP, Terraform, CI/CD, Linux
Machine Learning, TensorFlow, Scikit-learn, NLP
REST API, GraphQL, Microservices, Git
"""

URL = "http://127.0.0.1:8000/process-cv"
data = urllib.parse.urlencode({"cv_text": CV}).encode("utf-8")
req = urllib.request.Request(URL, data=data, method="POST")

import json

print("Calling live API (server should be warmed up)...")
for i in range(1, 3):
    t0 = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=300) as resp:
            j = json.loads(resp.read().decode("utf-8"))
        wall = time.perf_counter() - t0
        srv = j.get("processing_time_ms", 0)
        exp = j.get("layer_2_extraction", {}).get("explicit_skills", [])
        imp = j.get("layer_2_extraction", {}).get("implicit_skills", [])
        print(f"Run {i}: wall clock {wall:.1f}s | server reports {srv}ms")
        print(f"       Skills: {len(exp)} explicit, {len(imp)} implicit")
        print(f"       PII items: {j.get('layer_1_pii', {}).get('pii_items_found')}")
    except Exception as e:
        print(f"Run {i} failed: {e}")
        break
