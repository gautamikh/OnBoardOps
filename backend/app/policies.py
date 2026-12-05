import hashlib
import json

from fastapi import APIRouter, HTTPException, Query
from psycopg.rows import dict_row

from app.database import get_connection
from app.ollama_client import embed, embedding_model

router = APIRouter(prefix='/policies', tags=['Policies'])

# Short, independently retrievable passages; all are fictional demo policies.
POLICIES = [
    {'title': 'HR preparation', 'department': '*', 'location': '*',
     'content': 'HR must prepare the onboarding documents three calendar days before the start date. Use fictional employee data in this demo.'},
    {'title': 'Equipment preparation', 'department': '*', 'location': '*',
     'content': 'IT must prepare a laptop and standard equipment two calendar days before the start date. Never include passwords in tickets.'},
    {'title': 'Welcome meeting', 'department': '*', 'location': '*',
     'content': 'The Hiring Manager must schedule a welcome meeting on the start date and assign an onboarding buddy.'},
    {'title': 'Engineering access', 'department': 'Engineering', 'location': '*',
     'content': 'For Engineering employees, IT must prepare a request for repository access on the start date. Access needs separate authorization; creating a ticket does not grant access.'},
    {'title': 'Berlin office introduction', 'department': '*', 'location': 'Berlin',
     'content': 'For Berlin employees, the Hiring Manager must arrange an office introduction on the start date.'},
    {'title': 'People team introduction', 'department': 'People', 'location': '*',
     'content': 'For People team employees, HR must schedule an introduction to the fictional employee handbook on the start date.'},
]

# Business facts are enforced by code, not inferred from generated text.
CONSTRAINTS = {
    'HR preparation': ('HR', -3),
    'Equipment preparation': ('IT', -2),
    'Welcome meeting': ('Hiring Manager', 0),
    'Engineering access': ('IT', 0),
    'Berlin office introduction': ('Hiring Manager', 0),
    'People team introduction': ('HR', 0),
}


def vector_literal(vector):
    return '[' + ','.join(str(float(n)) for n in vector) + ']'


@router.post('/seed')
def seed_policies():
    vectors = embed(['search_document: ' + p['title'] + '\n' + p['content'] for p in POLICIES])
    model = embedding_model()
    with get_connection() as conn:
        for policy, vector in zip(POLICIES, vectors):
            key = hashlib.sha256((json.dumps(policy, sort_keys=True) + model).encode()).hexdigest()
            owner, offset = CONSTRAINTS[policy['title']]
            conn.execute('''INSERT INTO policy_chunks
                (id, title, content, department, location, embedding_model, embedding, owner_team, days_from_start)
                VALUES (%s,%s,%s,%s,%s,%s,%s::vector,%s,%s)
                ON CONFLICT (id) DO UPDATE SET owner_team=EXCLUDED.owner_team,
                    days_from_start=EXCLUDED.days_from_start''',
                (key, policy['title'], policy['content'], policy['department'], policy['location'], model, vector_literal(vector), owner, offset))
    return {'indexed': len(POLICIES), 'embedding_model': model}


@router.get('')
def list_policies():
    with get_connection() as conn:
        return conn.cursor(row_factory=dict_row).execute(
            'SELECT id,title,content,department,location,embedding_model,owner_team,days_from_start FROM policy_chunks ORDER BY title'
        ).fetchall()


def retrieve_policies(query, department, location):
    vector = vector_literal(embed(['search_query: ' + query])[0])
    with get_connection() as conn:
        rows = conn.cursor(row_factory=dict_row).execute('''
            SELECT id,title,content,department,location,owner_team,days_from_start,
                   1 - (embedding <=> %s::vector) AS similarity
            FROM policy_chunks WHERE embedding_model = %s
              AND owner_team IS NOT NULL AND days_from_start IS NOT NULL
              AND (department = '*' OR lower(department) = lower(%s))
              AND (location = '*' OR lower(location) = lower(%s))
            ORDER BY embedding <=> %s::vector LIMIT 5
        ''', (vector, embedding_model(), department, location, vector)).fetchall()
    if not rows:
        raise HTTPException(409, 'No applicable policies indexed. Index demo policies first.')
    return rows


@router.get('/search')
def search_policies(q: str = Query(min_length=1, max_length=500),
                    department: str = Query(min_length=1, max_length=80),
                    location: str = Query(min_length=1, max_length=80)):
    return retrieve_policies(q, department, location)
