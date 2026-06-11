"""Seed lists and regex patterns for Layer 1 PII redaction (regex fallback)."""
from __future__ import annotations

import re

KENYAN_NAMES = [
    "James", "John", "Mary", "Peter", "Grace", "Faith", "Joseph", "David",
    "Daniel", "Sarah", "Ruth", "Paul", "Michael", "Agnes", "Esther", "Samuel",
    "Kevin", "Lucy", "Alice", "Robert", "Emmanuel", "Brian", "Caroline",
    "Geoffrey", "Miriam", "Moses", "Christine", "Patrick", "Catherine",
    "Philip", "Lilian", "Anthony", "Florence", "Nelson", "Winnie", "Victor",
    "Mercy", "George", "Joyce", "Francis", "Susan", "Dennis", "Ann", "Eric",
    "Elizabeth", "Alex", "Betty", "Mark", "Naomi", "Stephen", "Pauline",
    "Jane", "Wanjiku", "Otieno", "Kamau", "Odhiambo", "Mwangi", "Njoroge",
    "Kimani", "Kipchoge", "Mutua", "Njenga", "Kariuki", "Gitau", "Wambua",
    "Ngugi", "Omondi", "Achieng", "Owino", "Ogola", "Adhiambo", "Atieno",
    "Auma", "Nyambura", "Wairimu", "Wanjiru", "Ngigi", "Karanja", "Kiprotich",
    "Chebet", "Koech", "Rono", "Sang", "Kipkemoi", "Langat", "Komen",
    "Mohammed", "Hassan", "Omar", "Fatuma", "Amina", "Ali", "Ahmed",
    "Rashid", "Zainab", "Halima", "Ibrahim", "Abdi", "Wekesa", "Simiyu",
    "Namukasa", "Masinde", "Barasa", "Makokha", "Wafula", "Nekesa",
    "Kitheka", "Mutunga", "Nzomo", "Musyoka", "Muthiani", "Ndile",
    "Charity", "Diana", "Edwin", "Felix", "Gideon", "Hannah", "Irene",
    "Jackson", "Janet", "Kelvin", "Leah", "Martin", "Nancy", "Oscar",
    "Priscilla", "Quincy", "Rebecca", "Simon", "Teresa", "Vincent",
    "Walter", "Yvonne", "Zachary", "Abigail", "Benjamin", "Cynthia",
]

KENYAN_ORGS = [
    "Equity Bank Kenya", "Equity Bank", "Safaricom PLC", "Safaricom",
    "Andela Kenya", "Andela", "KCB Bank", "Co-operative Bank", "NCBA Bank",
    "Absa Bank Kenya", "Standard Chartered Kenya", "I&M Bank", "DTB Bank",
    "Kenya Commercial Bank", "Nation Media Group", "East African Breweries",
    "Bamburi Cement", "Kenya Airways", "Kenya Power", "KenGen", "Telkom Kenya",
    "Airtel Kenya", "Cellulant", "M-KOPA", "Twiga Foods", "Sendy", "Copia",
    "Branch International", "Tala", "iHub", "Nailab", "Craft Silicon",
    "JKUAT", "University of Nairobi", "Strathmore University", "USIU",
    "Mount Kenya University", "KCA University", "Multimedia University",
]

KENYAN_COUNTIES = [
    "Mombasa", "Kwale", "Kilifi", "Tana River", "Lamu", "Taita-Taveta",
    "Garissa", "Wajir", "Mandera", "Marsabit", "Isiolo", "Meru",
    "Tharaka-Nithi", "Embu", "Kitui", "Machakos", "Makueni", "Nyandarua",
    "Nyeri", "Kirinyaga", "Murang'a", "Kiambu", "Turkana", "West Pokot",
    "Samburu", "Trans Nzoia", "Uasin Gishu", "Elgeyo-Marakwet", "Nandi",
    "Baringo", "Laikipia", "Nakuru", "Narok", "Kajiado", "Kericho", "Bomet",
    "Kakamega", "Vihiga", "Bungoma", "Busia", "Siaya", "Kisumu", "Homa Bay",
    "Migori", "Kisii", "Nyamira", "Nairobi",
]

KENYAN_LOCATIONS = [
    "Nairobi", "Mombasa", "Kisumu", "Nakuru", "Eldoret", "Westlands",
    "Upperhill", "Kilimani", "Karen", "Gigiri", "Runda", "Muthaiga",
    "Ruiru", "Kikuyu", "Ngong", "Lavington", "Parklands", "CBD",
    "Juja", "Thika", "Malindi", "Kitale",
] + KENYAN_COUNTIES

LOCATION_PATTERN = re.compile(
    r"\b(?:" + "|".join(re.escape(loc) for loc in KENYAN_LOCATIONS) + r")\b",
    re.IGNORECASE,
)
KENYAN_PHONE_PATTERN = re.compile(
    r"\b(?:\+254|254|0)[\s\-]?(?:7\d{2}|1\d{2})[\s\-]?\d{3}[\s\-]?\d{3}\b"
)
US_PHONE_PATTERN = re.compile(
    r"(?<!\d)(?:\+?1[\s\-.]?)?(?:\(\d{3}\)|\d{3})[\s\-.]?\d{3}[\s\-.]?\d{4}(?!\d)"
)
EMAIL_PATTERN = re.compile(r"\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b")
KRA_PIN_PATTERN = re.compile(r"\b[A-Z]\d{9}[A-Z]\b")
PASSPORT_PATTERN = re.compile(r"\b[A-Z]{1,2}\d{6,8}\b")
LINKEDIN_PATTERN = re.compile(r"linkedin\.com/in/[\w\-]+", re.IGNORECASE)
GITHUB_PATTERN = re.compile(r"github\.com/[\w\-]+", re.IGNORECASE)
WEBSITE_PATTERN = re.compile(r"https?://[\w\.\-/]+", re.IGNORECASE)
DOB_PATTERN = re.compile(
    r"\b(?:DOB|Date of Birth|Born)[:\s]+\d{1,2}[/\-]\d{1,2}[/\-]\d{2,4}\b",
    re.IGNORECASE,
)
