"""
Phase 0 NLP stub: maps resume text to ESCO skill URIs via keyword matching.
Replace with a production NLP pipeline when available.
"""
import re

from .models import EscoSkill

# Common resume keywords mapped to search terms for ESCO label lookup.
KEYWORD_HINTS = {
    'python': 'python',
    'django': 'django',
    'flask': 'flask',
    'javascript': 'javascript',
    'typescript': 'typescript',
    'react': 'react',
    'angular': 'angular',
    'vue': 'vue',
    'node': 'node.js',
    'java': 'java',
    'spring': 'spring',
    'sql': 'sql',
    'postgresql': 'postgresql',
    'mysql': 'mysql',
    'mongodb': 'mongodb',
    'docker': 'docker',
    'kubernetes': 'kubernetes',
    'aws': 'amazon web services',
    'azure': 'microsoft azure',
    'git': 'git',
    'linux': 'linux',
    'agile': 'agile',
    'scrum': 'scrum',
    'machine learning': 'machine learning',
    'data analysis': 'data analysis',
    'html': 'html',
    'css': 'css',
    'rest': 'rest api',
    'api': 'api',
    'testing': 'software testing',
    'devops': 'devops',
    'ci/cd': 'continuous integration',
    'cloud': 'cloud computing',
    'network': 'computer network',
    'security': 'cybersecurity',
    'database': 'database',
    'design': 'software design',
    'architecture': 'software architecture',
}


def extract_text_from_upload(uploaded_file):
    """Read plain-text content from an uploaded resume file."""
    name = uploaded_file.name.lower()
    raw = uploaded_file.read()

    if name.endswith('.txt'):
        for encoding in ('utf-8', 'latin-1'):
            try:
                return raw.decode(encoding)
            except UnicodeDecodeError:
                continue
        return raw.decode('utf-8', errors='replace')

    if name.endswith(('.pdf', '.doc', '.docx')):
        return None

    try:
        return raw.decode('utf-8')
    except UnicodeDecodeError:
        return raw.decode('latin-1', errors='replace')


def extract_skills_from_text(cv_text, max_skills=15):
    """
    Return a list of ESCO skill URIs extracted from CV text.
    Uses keyword hints plus direct label substring matching.
    """
    if not cv_text or not cv_text.strip():
        return []

    normalized = cv_text.lower()
    tokens = set(re.findall(r'[a-z][a-z0-9+#./-]{1,}', normalized))
    search_terms = set()

    for keyword, hint in KEYWORD_HINTS.items():
        if keyword in normalized:
            search_terms.add(hint)

    for token in tokens:
        if len(token) >= 3:
            search_terms.add(token)

    matched_uris = []
    seen = set()

    for term in search_terms:
        skills = EscoSkill.objects.filter(preferred_label__icontains=term)[:3]
        for skill in skills:
            if skill.skill_uri not in seen:
                seen.add(skill.skill_uri)
                matched_uris.append(skill.skill_uri)
            if len(matched_uris) >= max_skills:
                return matched_uris

    return matched_uris
